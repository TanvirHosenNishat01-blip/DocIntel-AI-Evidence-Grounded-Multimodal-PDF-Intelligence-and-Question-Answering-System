# Phase 00 test report

Verified on Windows 11 x64 with Python 3.13.15 in the local `.venv` on 8 December 2026.

| Check | Result |
| --- | --- |
| `python -m pip check` | Passed. No broken requirements found. |
| `python -m pytest -v` | 1 passed in 0.72 seconds. |
| Uvicorn on `127.0.0.1:8000` | Started successfully. |
| Live `GET /health` | HTTP 200 with `{"status":"ok","project":"DocIntel AI"}`. |
| Git Bash startup | Blocked by Windows error `0xC0000022` before either script could run. Tests used the virtual environment's interpreter from PowerShell. |

The automated smoke test verifies the status code and exact JSON using HTTPX's in-process ASGI transport. The live check sent an independent HTTP request to the running Uvicorn process.

## Phase 03 retrieval, reasoning and API

The clean Phase 02 baseline passed 23 tests. Phase 03 finished with **73 passed and 1 skipped in 34.82 s**. The skipped case is the native FAISS persistence round trip because Windows Application Control blocked the DLL. Real CPU BGE embeddings, NumPy exact vector persistence, BM25, RRF, complete parent expansion, and the delivered API were exercised. Provider timeout, rate limit, structured response, forged evidence, prompt injection and other API checks used injected responses. Live Gemini synthesis was blocked by absent runtime Gemini configuration.

### Live loopback diagnostic results

The Uvicorn service was warmed through `GET /ready`, then the diagnostic CLI sent real HTTP requests sequentially. PASS required the expected answer content and physical-page source, or the exact abstention and an empty source list. These cases are development checks. Held-out scoring remains Phase 04 work.

| Case | Actual answer or observed behavior | Source | HTTP / ms | Result |
| --- | --- | --- | --- | --- |
| Official scaling | Scales to big data: k-nearest neighbours, Kernel SVM (slow). | Table A.1.1, PDF 47, A.1 Algorithm Selection Guide | 200 / 108.23 | PASS |
| Official loan | Reject. Income above 40k? Yes (income stated as above 40k). Debt ratio above 0.45? Yes (debt ratio 0.5). | Figure 7.1.1, PDF 33, 7.1 Decision Trees | 200 / 58.90 | PASS |
| Official house price | Price = 40 + 2.1 × 70 − 1.5 × 5 = 179.5 thousand dollars, or $179,500.00. | Formula, PDF 16, 3.2 Fitting by Least Squares | 200 / 49.73 | PASS |
| Official ridge premise | Ridge — sets weights exactly to zero: no. The same row lists Lasso as yes. | Table 3.5.1, PDF 18, 3.5 Regularisation | 200 / 45.57 | PASS |
| Text definition | Returned the book definition of data leakage and its train/evaluation example. | Text, PDF 24, 5.1 Splitting the Data | 200 / 41.09 | PASS |
| Text synthesis | This question requires a configured Gemini provider. | None | 503 / 42.75 | BLOCKED |
| Table lookup | Penalty on weights — Lasso: sum of absolute values. | Table 3.5.1, PDF 18, 3.5 Regularisation | 200 / 42.06 | PASS |
| Figure ambiguity | The exact value is not established by the figure. It described the overlap and the absence of numeric complexity ticks. | Figure 3.4.1, PDF 18, 3.4 The Bias–Variance Trade-off | 200 / 41.48 | PASS |
| Distance | Euclidean distance: sqrt(sum((x_i - y_i) ** 2 for each i)). Using x_i = [1, 2], y_i = [4, 6], result = 5 (coordinate units on a common scale). | Formula, PDF 30, 6.1 k-Nearest Neighbours | 200 / 50.55 | PASS |
| Changed loan input | Reject. Income above 40k? No (income 40k). Has guarantor? No (no guarantor). | Figure 7.1.1, PDF 33, 7.1 Decision Trees | 200 / 50.40 | PASS |
| Unsupported | I don't know. The answer is not available in the provided book. | Empty list | 200 / 42.67 | PASS |

Saved local results in `data/indexes/phase03/diagnostics.json`. See [Phase 03 report](docs/PHASE_03_REPORT.md) for timings, measured limitations, and implementation failures. The held-out benchmark will track real answer errors once live Gemini is configured.
