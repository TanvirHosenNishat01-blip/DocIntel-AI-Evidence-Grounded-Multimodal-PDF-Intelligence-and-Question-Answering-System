# Phase 04 Handoff — For Phase 05 (Final Polish, Live Gemini Verification & UI/Packaging)

**Prepared after:** Phase 04 Independent AI Quality Audit, Accuracy Evaluation & Optimization  
**Target Next Agent / Phase:** OpenAI Codex Desktop (Phase 05)  
**Branch:** `main`  
**Local Checkpoint Commit Message:** `test: independently evaluate and optimize DocIntel AI reliability` (local commit only; not pushed remotely).

---

## 1. Critical Blocker to Resolve First in Phase 05

- **Live Gemini Synthesis is `BLOCKED (provider_unconfigured)`:** Neither `GEMINI_API_KEY` nor `GEMINI_MODEL` was present on the Phase 04 machine.
- As soon as authorized credentials are supplied in the environment or ignored `.env`:
  1. Run `.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini` (or `evaluation.phase03_diagnostics --probe-gemini`) and verify a real HTTP 200 structured response.
  2. Start the FastAPI server and re-run `evaluation/evaluate.py --mode api` on both `--split dev` and `--split heldout` to measure live Gemini accuracy, citation fidelity, hallucination rate, and latency on the prose-synthesis questions (`DEV-TXT-05`, `DEV-TXT-06`, `HO-TXT-04`, `HO-TBL-03`).
  3. Update `TEST_REPORT.md` and `docs/PERFORMANCE_REPORT.md` with the verified live Gemini results (never overwriting the archived Phase 04 baseline/improved artifacts).

---

## 2. Verified State Entering Phase 05

- **Tests:** `139 passed, 1 skipped` (`tests/test_phase03_rag.py:121` native FAISS test skipped due to Windows Application Control).
- **Source PDFs unchanged:**
  - `data/raw/Machine_Learning_Essentials.pdf`: `0AD5B52FA4B2788CE6E1D288882EAB3B000BA5B307BE7E7D0881DE3834AB954E`
  - `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf`: `B43A38FB182BB211354C0FB972DE816E494524550DD426D6C74CEB325505DD04`
- **Frozen Evaluation Artifacts:**
  - `evaluation/dev_questions.json` (30 Qs), `evaluation/heldout_questions.json` (20 Qs, **keep frozen**), `evaluation/questions.json` (50 Qs), `evaluation/scoring_spec.json`, `evaluation/evaluate.py`.
  - Archived Phase 04 results under `evaluation/results/`: `baseline_phase03_diagnostics.json`, `retrieval_ablation_dev.json`, `retrieval_tuning_dev.json`, `baseline_dev_api.json`, `baseline_dev_failures.json`, `improved_dev_api.json`, `improved_dev_failures.json`, `dev_comparison.json`, `heldout_retrieval.json`, `heldout_api.json`, `heldout_failures.json`, `performance_profile.json`.
- **Frozen Held-Out Performance (Deterministic Local Routes + Live HTTP):**
  - `18/20` (90.0%) overall, `18/18` (100.0%) on completed HTTP 200, `18/18` (100.0%) citation accuracy, `0/16` (0.0%) false abstentions, `1.000` Recall@3 & Recall@6 (`MRR = 0.9375`).
- **Known Minor Improvement Deferred to Respect Frozen Held-Out:**
  - `HO-TBL-03` (`"settings are tuned"` vs header `"Settings to tune"`) missed deterministic table lookup due to `"tuned" -> "tune"` morphology and deferred cleanly to Gemini (`503`). If live Gemini handles it accurately, no local rule change is even needed.
- **Native FAISS Note:** Keep `VECTOR_BACKEND=numpy` verified on Windows hosts blocked by Application Control; document `VECTOR_BACKEND=faiss` as optional for Docker/Linux/permitted hosts.

---

## 3. Recommended Phase 05 Priorities

1. Verify live Gemini synthesis with authorized credentials and record real LLM accuracy + latency.
2. Add any required user-facing UI / final polish strictly within task scope without breaking the `POST /ask` JSON contract (`{"answer": str, "sources": [...]}`) or `/health` / `/ready` endpoints.
3. Run final end-to-end `pytest -v -ra`, `pip check`, secret scan, and submission packaging review.
