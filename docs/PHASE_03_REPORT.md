# Phase 03 execution report

Verified on 8 December 2026 on Windows 11 with CPython 3.13.15 AMD64, starting from clean `main` at `666aa4ae70603323bb08c712b5c9cfda1995ad4c`.

## Baseline

Both originals matched the Phase 00.1 SHA-256 fingerprints. The reference had 48 readable pages and the task had four. Phase 02's five payload hashes, linked Phase 01 manifest hash, and three audited asset hashes matched. Pydantic validated the corpus and quality report. The corpus contained 176 unique chunks, 163 relationships, 129 exact labels and 23 cross-page chunks, with zero duplicate fingerprints, uncovered records or missing metadata. It preserved 405 of 416 source records and accounted for the other 11 as contents navigation. The four Phase 02 diagnostic evidence checks passed. Initial `pip check` was clean and the baseline suite passed 23 tests in 25.57 seconds.

Phase 03 reused 15 tables with 71 rows, 18 saved figure descriptions (17 visually verified and one verified with source ambiguity), 29 audited formulas and 10 complete worked examples. The extraction and chunking implementations and verified data were preserved.

## Acceptance

| Deliverable | Result |
| --- | --- |
| Python and dependencies | PASS. CPU PyTorch, Sentence Transformers, Transformers, NumPy, BM25, SymPy and Gemini SDK executed import or minimal runtime checks. Final `pip check` passed. |
| BGE token safety | PASS. 512 actual limit, 2 special tokens, 157 vectors at 384 dimensions, maximum embedded length 473. The 19 excluded parents retain complete evidence and linked children. |
| Native FAISS build and runtime | BLOCKED. Windows Application Control denied both CPython-compatible wheels tested. Native persistence and validation are implemented. |
| Persistent dense fallback and BM25 | PASS. The NumPy exact index verified with checksum, mapping and normalization. BM25 indexed all 176 corpus chunks. Both retrieval paths found the appendix diagnostic. |
| Hybrid assembly and citations | PASS. RRF, exact table / figure / section / equation lookup, parent expansion, related evidence, cross-page citations, budget handling and deduplication were verified. |
| Deterministic reasoning | PASS. All 29 formula IDs have explicit handlers. Tests cover the fitted model with three input sets, core mathematical operations, invalid inputs, and all four tree paths with boundary cases. |
| API | PASS. Live loopback `/health`, `/ready` and `/ask` answered local diagnostics. Automated tests cover the exact success schema, input limits, malformed JSON and provider failures. |
| Live Gemini synthesis | BLOCKED. Runtime Gemini key and model were unset. The SDK adapter, structured drafting, validation and timeout / rate-limit behavior were exercised with injected responses. |
| Diagnostics | PASS for all four official cases via the actual API's local deterministic routes. Ten local cases passed, and one text-synthesis case was blocked by missing Gemini configuration. |
| Automated suite | 73 passed, 1 skipped in 34.82 seconds. The native FAISS round-trip is the skipped test. |

Installed direct pins are torch 2.15.0+cpu, sentence-transformers 5.2.2, transformers 4.57.6, huggingface-hub 0.36.2, tokenizers 0.22.2, safetensors 0.8.0, faiss-cpu 1.14.2, rank-bm25 0.2.2, NumPy 2.5.5, SymPy 1.14.0, and google-genai 3.8.0. Existing Pydantic 2.14.4, FastAPI 0.165.2 and Uvicorn 0.56.0 were reused.

## Observed failures and decisions

- Transformers 5.27.0 and Sentence Transformers 6.3.0 installed, but Windows blocked the newer stack's native kernel dependency during import. Pinning 4.57.6 and 5.2.2 allowed actual BGE inference. The superseded kernel package was removed and dependency consistency rechecked.
- Both FAISS 1.16.1 and 1.14.2 failed at native import. Exact NumPy search runs against the same normalized vectors and records its backend in readiness and the manifest. The native acceptance item remains blocked.
- The first baseline diagnostic script used the wrong result property and stopped after the corpus checks. The corrected baseline run used `all_passed` and verified the four evidence checks.
- The figure crop with overlapping typography remains approximate. Grounding validation checks source IDs, literal quotes, relevance and numbers, and general semantic entailment remains a limitation. Local input parsing prefers explicit variables and supported units. The full held-out benchmark remains Phase 04 work.

## Performance

Single process on Intel Core i5-8365U, four embedding CPU threads, batch size 16. A local-cache rebuild initialized the model in 17.27 s, embedded in 29.39 s, and constructed and wrote the index in 29.49 s including embedding. A fresh verification process initialized the model in 11.91 s and verified and loaded the index in 64.14 ms. The first download-inclusive attempt initialized in 39.48 s. These are observed runs, and disk and CPU load affect them.

| Operation | Samples | Median ms | Max ms |
| --- | ---: | ---: | ---: |
| Query embedding | 30 | 32.945 | 42.775 |
| Dense exact search | 30 | 0.299 | 0.478 |
| BM25 | 30 | 0.893 | 1.697 |
| Hybrid retrieval including query embedding | 30 | 35.266 | 45.024 |
| Local calculation including parsing and rendering | 6 | 0.278 | 2.347 |
| Loopback /ask end to end, after /ready | 11 | 45.57 | 108.23 |

Query profiles were three passes over ten local diagnostic inputs after one warm-up. HTTP requests included the provider-unconfigured response. There is no live Gemini latency sample.

## Reproduction and security

Use [README](../README.md) for exact PowerShell dependency, regeneration, index and startup commands. [The test report](../TEST_REPORT.md) records actual HTTP diagnostic answers and sources. Generated index, latency, and diagnostic JSON are kept locally under `data/indexes/phase03/`. The original PDFs, model cache, local environments, and credentials are excluded from the checkpoint. No remote push was performed.
