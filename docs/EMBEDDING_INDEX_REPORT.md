# Embedding and index verification

The build uses BAAI/bge-small-en-v1.5 at revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`, local CPU inference, float32 output, and L2 normalization. The query prefix is `Represent this sentence for searching relevant passages: `. Passages have no prefix. The model card documents these conventions. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

| Check | Observed |
| --- | ---: |
| Model dimension | 384 |
| Tokenizer / Sentence Transformer maximum | 512 / 512 |
| BERT special-token overhead | 2 |
| Source chunks measured | 176 |
| Source length range including special tokens | 47–991 |
| Phase 02 initial candidates | 157 |
| Initial candidates over the effective limit | 0 |
| Oversized atomic parents represented by linked children | 19 |
| Additional tokenizer-split retrieval windows | 0 |
| Embedded vectors | 157 |
| Embedded minimum / median / maximum | 47 / 223 / 473 |

| Inclusive upper token bound | All measured chunks | Embedded chunks |
| ---: | ---: | ---: |
| 100 | 20 | 20 |
| 200 | 43 | 43 |
| 300 | 58 | 58 |
| 400 | 31 | 31 |
| 500 | 6 | 5 |
| 600 | 6 | 0 |
| 700 | 2 | 0 |
| 800 | 3 | 0 |
| 900 | 3 | 0 |
| 1000 | 4 | 0 |

Both excluded parents and candidate lengths are recorded in the local index manifest. One excluded parent fit the actual limit but retained its Phase 02 parent-child policy. The remaining excluded parents exceeded the actual limit. Fallback token windows were exercised on enlarged test input and preserved every character. Every model call checks actual input length with truncation disabled before Sentence Transformers encodes it.

The manifest binds the corpus hash, exact embedding revision, effective limits, formatting, CPU configuration, dependency versions, per-vector chunk ID, input hash, length, and artifact hashes. Repeat builds reuse a valid cache. An explicit rebuild replaces the manifest after writing immutable content-hash-named payloads. Different configurations or corpora invalidate previous mappings. Index validation recomputes the expected map and checks vector shape, finiteness, norms, and checksums.

**Native FAISS runtime is blocked on this host.** Windows Application Control denied the native `_swigfaiss` DLL for both installed Windows CPython 3.13 wheels, 1.16.1 and 1.14.2. The FAISS implementation persists `IndexFlatIP` on a permitted host and reconstructs it from checked float32 bytes for validation, avoiding native file deserialization. The local run persisted and validated the same normalized vectors with the NumPy exact backend. No native FAISS artifact was created here.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store build
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store rebuild
```

Use `VECTOR_BACKEND=faiss` on a host that permits the DLL and rebuild before verifying. `auto` logs a NumPy fallback when native import fails, and `numpy` selects it explicitly. Build and runtime use the same backend and index directory. For another corpus path, set `CORPUS_MANIFEST` (or pass `--manifest` to the index CLI) and adjust `DATA_ROOT` if necessary.
