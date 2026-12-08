"""Read trusted Phase 02 artifacts without evaluating serialized objects."""
from hashlib import sha256
from pathlib import Path

from app.ingestion.book_layout import BOOK_SHA256
from app.ingestion.phase02_schemas import KnowledgeCorpus, Phase02Manifest

VERIFIED_FILES = {"figure_descriptions.json", "decision_trees.json", "audit_corrections.json"}


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def checked_file(root: Path, relative: str, expected: str) -> bytes:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Artifact path escapes its configured root.")
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Checksum mismatch for {path.name}.")
    return data


def load_corpus(manifest_path: Path, data_root: Path) -> tuple[KnowledgeCorpus, str]:
    manifest = Phase02Manifest.model_validate_json(manifest_path.read_bytes())
    if manifest.source_pdf_sha256 != BOOK_SHA256:
        raise ValueError("The corpus must be derived from the verified reference book.")
    if set(manifest.verified_inputs) != VERIFIED_FILES:
        raise ValueError("Expected the three audited Phase 02 input assets.")
    phase01_path = Path(manifest.phase01_manifest_path)
    if phase01_path.parts[0] == "data":
        relative = Path(*phase01_path.parts[1:])
    else:
        relative = phase01_path.resolve().relative_to(data_root.resolve())
    checked_file(data_root, str(relative), manifest.phase01_manifest_sha256)
    for name, expected in manifest.verified_inputs.items():
        checked_file(data_root / "verified", name, expected)
    artifacts = {name: checked_file(data_root, name, expected)
                 for name, expected in manifest.files.items()}
    if manifest.corpus_path not in artifacts:
        raise ValueError("The manifest must list the corpus checksum.")
    corpus = KnowledgeCorpus.model_validate_json(artifacts[manifest.corpus_path])
    chunks = {chunk.chunk_id: chunk for chunk in corpus.chunks}
    if (corpus.source_pdf_sha256 != BOOK_SHA256
            or corpus.phase02_run_id != manifest.phase02_run_id
            or len(chunks) != len(corpus.chunks)
            or len({c.content_fingerprint for c in corpus.chunks}) != len(chunks)
            or manifest.counts.get("chunks") != len(chunks)
            or manifest.counts.get("relationships") != len(corpus.relationships)
            or manifest.counts.get("labels_indexed") != len(corpus.label_index)):
        raise ValueError("Corpus provenance, uniqueness or count mismatch.")
    for chunk in corpus.chunks:
        if digest(chunk.searchable_text.encode("utf-8")) != chunk.content_fingerprint:
            raise ValueError("A chunk's text fingerprint does not match.")
        if chunk.parent_chunk_id:
            parent = chunks.get(chunk.parent_chunk_id)
            if (parent is None or not parent.atomic or parent.parent_chunk_id
                    or chunk.parent_record_id != parent.parent_record_id
                    or chunk.all_citations() != parent.all_citations()):
                raise ValueError("Invalid parent evidence reference.")
    if any(cid not in chunks for ids in corpus.label_index.values() for cid in ids):
        raise ValueError("An exact label references an unknown chunk.")
    return corpus, manifest.files[manifest.corpus_path]
