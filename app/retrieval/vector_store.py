"""Persistent FAISS FlatIP with checked, fixed-shape float32 reconstruction."""
import argparse
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

import numpy as np

from app.config import Settings
from app.retrieval.corpus import checked_file, digest, load_corpus
from app.retrieval.embeddings import Embedder, plan_embeddings

INDEX_FORMAT = "flat-ip-f32-v1"
LOG = logging.getLogger(__name__)


def _write(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        try:
            temporary.write(value)
            temporary.close()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def select_backend(preference: str):
    if preference == "numpy":
        return None
    try:
        import faiss
    except (ImportError, OSError) as exc:
        if preference == "faiss":
            raise RuntimeError("FAISS is unavailable in this environment.") from exc
        LOG.warning("FAISS import unavailable. Using the NumPy exact-search backend.")
        return None
    return faiss


class NumpyFlatIP:
    def __init__(self, vectors: np.ndarray):
        self.vectors = vectors
        self.ntotal, self.d = vectors.shape

    def search(self, query, limit):
        if limit != self.ntotal:
            raise ValueError("Exact NumPy search requires the complete ranking.")
        return query @ self.vectors.T, np.arange(self.ntotal).reshape(1, -1)


def _flat_index(vectors: np.ndarray, backend):
    if backend is None:
        return NumpyFlatIP(vectors)
    index = backend.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return index


class VectorStore:
    def __init__(self, index, entries, manifest):
        self.index = index
        self.entries = entries
        self.manifest = manifest

    def search_scored(self, query: np.ndarray, limit: int) -> list[tuple[str, float]]:
        scores, positions = self.index.search(query, self.index.ntotal)
        ranked = sorted(zip(scores[0], positions[0]), key=lambda pair: (
            -float(pair[0]), self.entries[pair[1]].vector_id,
        ))
        seen: set[str] = set()
        results: list[tuple[str, float]] = []
        for score, idx in ranked:
            cid = self.entries[idx].chunk_id
            if cid not in seen:
                seen.add(cid)
                results.append((cid, float(score)))
                if len(results) == limit:
                    break
        return results

    def search(self, query: np.ndarray, limit: int) -> list[str]:
        return [cid for cid, _ in self.search_scored(query, limit)]


def load_index(path: Path, corpus, fingerprint: str, embedder: Embedder, backend) -> VectorStore:
    manifest = json.loads((path / "manifest.json").read_bytes())
    if (manifest.get("format") != INDEX_FORMAT or manifest.get("corpus_sha256") != fingerprint
            or manifest.get("embedding") != embedder.signature
            or manifest.get("backend") != ("faiss" if backend else "numpy")):
        raise ValueError("Index is stale or incompatible. Run the index build.")
    entries, audit = plan_embeddings(corpus, embedder)
    if (manifest.get("mapping") != [entry.mapping() for entry in entries]
            or manifest.get("count") != len(entries)
            or manifest.get("token_audit") != _json_value(audit)):
        raise ValueError("Index mapping or token audit does not match the verified corpus.")

    vector_sha = manifest["vector_sha256"]
    raw = checked_file(path, f"{vector_sha}.f32", vector_sha)
    if len(raw) != len(entries) * embedder.dimension * 4:
        raise ValueError("Unexpected float32 index length.")
    vectors = np.frombuffer(raw, dtype="<f4").reshape(len(entries), embedder.dimension)
    if not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5):
        raise ValueError("Invalid normalized vectors in index.")
    # Avoid the native FAISS deserializer. Reconstruct from checked numeric
    # bytes and compare the persistent FAISS representation byte for byte.
    index = _flat_index(vectors.astype(np.float32, copy=False), backend)
    if backend:
        native_sha = manifest["faiss_sha256"]
        native = checked_file(path, f"{native_sha}.faiss", native_sha)
        if backend.serialize_index(index).tobytes() != native:
            raise ValueError("FAISS artifact does not match the checked float32 data.")
    elif manifest.get("faiss_sha256") is not None:
        raise ValueError("Unexpected native artifact in a NumPy index manifest.")
    return VectorStore(index, entries, manifest)


def _json_value(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def build_index(path: Path, corpus, fingerprint: str, embedder: Embedder, backend, *, rebuild: bool = False) -> dict:
    if not rebuild:
        try:
            store = load_index(path, corpus, fingerprint, embedder, backend)
            return {"cached": True, "vectors": store.index.ntotal}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    started = perf_counter()
    entries, audit = plan_embeddings(corpus, embedder)
    embedding_started = perf_counter()
    vectors = embedder.encode([entry.text for entry in entries])
    embedding_ms = (perf_counter() - embedding_started) * 1000
    index = _flat_index(vectors, backend)
    raw = vectors.astype("<f4", copy=False).tobytes()
    vector_sha = digest(raw)
    native_sha = None
    if backend:
        native = backend.serialize_index(index).tobytes()
        native_sha = digest(native)
        _write(path / f"{native_sha}.faiss", native)
    manifest = {
        "format": INDEX_FORMAT, "corpus_sha256": fingerprint, "embedding": embedder.signature,
        "backend": "faiss" if backend else "numpy",
        "count": len(entries), "vector_sha256": vector_sha, "faiss_sha256": native_sha,
        "mapping": [entry.mapping() for entry in entries], "token_audit": audit,
    }
    _write(path / f"{vector_sha}.f32", raw)
    _write(path / "manifest.json", (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode())
    return {
        "cached": False, "vectors": index.ntotal, "embedding_ms": round(embedding_ms, 2),
        "build_ms": round((perf_counter() - started) * 1000, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "verify", "rebuild"])
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    settings = Settings()
    if args.manifest:
        settings.corpus_manifest = args.manifest
    if args.output:
        settings.vector_index_path = args.output
    try:
        corpus, fingerprint = load_corpus(settings.corpus_manifest, settings.data_root)
        backend = select_backend(settings.vector_backend)
        start = perf_counter()
        embedder = Embedder(settings, local_only=args.action == "verify")
        info = {"model_init_ms": round((perf_counter() - start) * 1000, 2)}
        if args.action != "verify":
            info.update(build_index(settings.vector_index_path, corpus, fingerprint, embedder, backend,
                                    rebuild=args.action == "rebuild"))
        start = perf_counter()
        store = load_index(settings.vector_index_path, corpus, fingerprint, embedder, backend)
        info.update(
            index_load_ms=round((perf_counter() - start) * 1000, 2),
            vector_count=store.index.ntotal, dimension=store.index.d,
            backend=store.manifest["backend"],
            max_embedded_tokens=store.manifest["token_audit"]["max_embedded_tokens"],
            manifest=str(settings.vector_index_path / "manifest.json"),
        )
        print(json.dumps(info))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        print(json.dumps({"event": "index_error", "message": str(exc)}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
