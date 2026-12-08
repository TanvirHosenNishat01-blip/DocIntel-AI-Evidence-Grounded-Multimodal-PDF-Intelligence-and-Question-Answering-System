"""CPU sentence embeddings with explicit tokenizer bounds."""
from collections import Counter
from dataclasses import dataclass
from importlib.metadata import version
import re
from threading import Lock

import numpy as np

from app.config import Settings
from app.ingestion.phase02_schemas import KnowledgeCorpus
from app.retrieval.corpus import digest


class InputTooLong(ValueError):
    pass


class Embedder:
    def __init__(self, settings: Settings, *, local_only: bool):
        import torch
        from sentence_transformers import SentenceTransformer

        revision = settings.model_revision
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("Embedding model revision must be an immutable 40-digit commit.")
        torch.set_num_threads(settings.embedding_cpu_threads)
        try:
            self.model = SentenceTransformer(
                settings.embedding_model, revision=revision, device="cpu",
                cache_folder=str(settings.embedding_cache), local_files_only=local_only,
                trust_remote_code=False, model_kwargs={"use_safetensors": True},
            )
        except Exception as exc:
            raise RuntimeError("Could not load the embedding model. Verify its revision and run the index build.") from exc
        self.tokenizer = self.model.tokenizer
        self.limit = min(self.model.max_seq_length, self.tokenizer.model_max_length)
        self.dimension = self.model.get_sentence_embedding_dimension()
        self.query_prefix = settings.query_prefix
        self.batch_size = settings.embedding_batch_size
        self.lock = Lock()
        self.signature = {
            "model": settings.embedding_model, "revision": revision,
            "query_prefix": self.query_prefix, "document_prefix": "",
            "normalization": "l2", "dimension": self.dimension,
            "cpu_threads": settings.embedding_cpu_threads, "batch_size": self.batch_size,
            "effective_max_tokens": self.limit,
            "model_max_seq_length": self.model.max_seq_length,
            "tokenizer_model_max_length": self.tokenizer.model_max_length,
            "special_tokens": self.tokenizer.num_special_tokens_to_add(pair=False),
            "versions": {name: version(name) for name in (
                "torch", "transformers", "sentence-transformers", "tokenizers",
                "huggingface-hub", "safetensors", "numpy", "faiss-cpu",
            )},
        }

    def token_lengths(self, texts: list[str]) -> list[int]:
        # verbose=False suppresses the library warning during the audit of
        # deliberately oversized inputs. Truncation is disabled.
        tokens = self.tokenizer(texts, add_special_tokens=True, truncation=False, verbose=False)
        return [len(ids) for ids in tokens["input_ids"]]

    def encode(self, texts: list[str]) -> np.ndarray:
        with self.lock:
            if not texts or max(self.token_lengths(texts)) > self.limit:
                raise InputTooLong(f"Encoded input must fit within {self.limit} tokens.")
            vectors = self.model.encode(
                texts, prompt="", batch_size=self.batch_size, convert_to_numpy=True,
                normalize_embeddings=True, show_progress_bar=False,
            )
        vectors = np.ascontiguousarray(vectors, dtype=np.float32)
        if (vectors.shape != (len(texts), self.dimension)
                or not np.isfinite(vectors).all()
                or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)):
            raise ValueError("The embedding model returned invalid vectors.")
        return vectors

    def query(self, question: str) -> np.ndarray:
        return self.encode([self.query_prefix + question])


@dataclass(frozen=True)
class EmbeddingInput:
    vector_id: str
    chunk_id: str
    text: str
    tokens: int

    def mapping(self) -> dict:
        return {
            "vector_id": self.vector_id, "chunk_id": self.chunk_id,
            "text_sha256": digest(self.text.encode("utf-8")), "tokens": self.tokens,
        }


def _split_long_text(embedder: Embedder, text: str) -> list[tuple[str, int]]:
    """Cover every character with deterministic, independently measured windows."""
    spans = embedder.tokenizer(
        text, add_special_tokens=False, truncation=False, return_offsets_mapping=True, verbose=False,
    )["offset_mapping"]
    width = embedder.limit - embedder.signature["special_tokens"]
    if width < 1 or not spans:
        raise ValueError("Tokenizer cannot produce safe retrieval windows.")
    start_token = start_char = 0
    parts = []
    while start_token < len(spans):
        end_token = min(start_token + width, len(spans))
        while end_token > start_token:
            end_char = len(text) if end_token == len(spans) else spans[end_token][0]
            part = text[start_char:end_char]
            length = embedder.token_lengths([part])[0]
            if part.strip() and length <= embedder.limit:
                break
            end_token -= 1
        else:
            raise ValueError("Could not fit a tokenizer window without truncation.")
        parts.append((part, length))
        start_token, start_char = end_token, end_char
    if "".join(part for part, _ in parts) != text:
        raise ValueError("Token windows must preserve complete input coverage.")
    return parts


def plan_embeddings(corpus: KnowledgeCorpus, embedder: Embedder) -> tuple[list[EmbeddingInput], dict]:
    ordered = sorted(corpus.chunks, key=lambda chunk: chunk.chunk_id)
    texts = [chunk.searchable_text for chunk in ordered]
    lengths = embedder.token_lengths(texts)
    parent_ids = {chunk.parent_chunk_id for chunk in ordered if chunk.parent_chunk_id}
    entries = []
    excluded = []
    split_ids = []
    initial_overflow = []
    for chunk, text, length in zip(ordered, texts, lengths, strict=True):
        if not chunk.embedding_truncation_risk and length > embedder.limit:
            initial_overflow.append(chunk.chunk_id)
        if chunk.atomic and chunk.chunk_id in parent_ids and (
            chunk.embedding_truncation_risk or length > embedder.limit
        ):
            excluded.append(chunk.chunk_id)
            continue
        if length <= embedder.limit:
            entries.append(EmbeddingInput(chunk.chunk_id, chunk.chunk_id, text, length))
        else:
            split_ids.append(chunk.chunk_id)
            for index, (part, measured) in enumerate(_split_long_text(embedder, text), 1):
                entries.append(EmbeddingInput(f"{chunk.chunk_id}:tokens:{index}", chunk.chunk_id, part, measured))

    def distribution(values):
        return dict(Counter((count - 1) // 100 * 100 + 100 for count in values))

    return entries, {
        "source_chunk_lengths": dict(zip((chunk.chunk_id for chunk in ordered), lengths, strict=True)),
        "initial_candidate_count": sum(not chunk.embedding_truncation_risk for chunk in ordered),
        "length_buckets_up_to": distribution(lengths),
        "initial_candidates_over_limit": initial_overflow,
        "excluded_atomic_parents": excluded,
        "split_chunks": split_ids,
        "embedded_length_buckets_up_to": distribution([entry.tokens for entry in entries]),
        "max_embedded_tokens": max(entry.tokens for entry in entries),
    }
