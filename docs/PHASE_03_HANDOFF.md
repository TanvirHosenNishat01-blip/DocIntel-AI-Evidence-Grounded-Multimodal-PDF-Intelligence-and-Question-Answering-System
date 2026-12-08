# Phase 03 handoff for Google Antigravity

Use the local Phase 03 checkpoint on `main` as the starting point for Claude Opus 5.5 Medium if that development model is available in Google Antigravity. Development model selection is independent of the runtime Gemini API configuration. Keep the Phase 01 extraction, Phase 02 corpus, and committed verified multimodal assets as the evidence boundary.

1. From the project root, run the commands in [README](../README.md). Confirm the reference book's fixed fingerprint, the Phase 02 manifest, the active vector backend, and the test suite.
2. On this Windows host the native FAISS DLL was blocked by Application Control. Continue with the validated NumPy exact backend, or reproduce on a host where native FAISS is permitted. On a compatible host, set `VECTOR_BACKEND=faiss`, rebuild and verify the index, and run the native round-trip test. Record the active backend with evaluation results.
3. Configure an authorized `GEMINI_API_KEY` and supported `GEMINI_MODEL` through the local environment or ignored `.env`. Run the minimal provider probe before sending book evidence. Record actual provider model, quota or rate limit failures, and live latency. Re-run the short HTTP diagnostics. Compare live synthesis behavior separately from deterministic routes and mocked tests.
4. Build the separate Phase 04 held-out evaluation covering text, table, figure, formula, and unsupported questions. Keep questions and expected answers outside the ingestion inputs. Score answers and citations independently. Review retrieval candidates, parent selection, abstention, numerical inputs, semantic entailment, and provider failures as distinct error sources.
5. Investigate Figure 3.4.1's overlap and variable phrasing in user inputs. Inspect real misses before tuning retrieval defaults. Keep the complete tables, figures, formulas, and worked examples in the evidence path. Preserve the public `/ask` contract.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase03_diagnostics --probe-gemini
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase03_diagnostics --output data/indexes/phase03/diagnostics.json
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
```

See [the Phase 03 report](PHASE_03_REPORT.md) for the verification boundary and [TEST_REPORT](../TEST_REPORT.md) for observed failures and diagnostic results.
