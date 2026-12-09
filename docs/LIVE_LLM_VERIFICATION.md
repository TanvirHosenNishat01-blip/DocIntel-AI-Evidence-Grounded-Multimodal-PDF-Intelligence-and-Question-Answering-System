# Live LLM Verification Status (Phase 05.1)

**Current Status:** **BLOCKED (`provider_unconfigured`)**  
**Verification Timestamp:** 2026-12-09 (Windows 11, CPython `3.13.15`)

---

## 1. Environment & Credential Inspection (Zero Secret Exposure)

Checked both inside the sandbox and across Windows User, Machine, and Process environment scopes, plus repository `.env`:
- Local `.env` file present: **`False`**
- `GEMINI_API_KEY` configured (User / Machine / Process): **`False`**
- `GEMINI_MODEL` configured (User / Machine / Process): **`False`**
- Executed official probe:
  ```powershell
  .\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
  ```
- Observed output (exit code `1`):
  ```json
  {"provider_probe": "provider_unconfigured"}
  ```

---

## 2. Honest Impact & Separation of Metrics

- **Live Gemini invocation count across all Phase 04–05.1 runs:** `0`
- **Live Gemini latency (p50 / p95):** `null` (unavailable)
- **Live Gemini prose-synthesis accuracy and live hallucination rate:** **Unverified (BLOCKED)**
- **Runtime status honesty:** `/ready` and `/api/status` explicitly report `"provider": "unconfigured"` and `"capabilities": {"local_reasoning": true, "llm_synthesis": false, "llm_model": null}`. The frontend displays **`Local ready · LLM off`** (amber indicator) instead of a misleading generic healthy label.
- **Zero fabrication:** No mocked responses are counted as live LLM accuracy, and HTTP `503` provider failures remain in all overall benchmark denominators.

---

## 3. Exact Manual Steps Required from the Applicant to Unblock Live Gemini

1. Create a local ignored `.env` file in the repository root (copied from `.env.example`) containing an authorized key and supported model:
   ```ini
   GEMINI_API_KEY=<your-authorized-gemini-api-key>
   GEMINI_MODEL=gemini-2.5-flash
   ```
   *(Never commit `.env` to Git; `.gitignore` already excludes it.)*
2. Verify live provider connectivity and structured JSON response parsing:
   ```powershell
   .\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
   ```
3. Start the server (`.\scripts\run.ps1`) and verify the header status pill switches to green **`Gemini ready`**.
4. Re-run the blocked questions and synthesis prompts against the live server:
   ```powershell
   .\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split all --question-ids DEV-TXT-05 DEV-TXT-06 HO-TXT-04 HO-TBL-03 --base-url http://127.0.0.1:8000 --output evaluation/results/live_blocked_cases.json
   .\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split synthesis --base-url http://127.0.0.1:8000 --output evaluation/results/live_synthesis.json
   .\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split nl_challenge --base-url http://127.0.0.1:8000 --output evaluation/results/live_nl_challenge.json
   ```
