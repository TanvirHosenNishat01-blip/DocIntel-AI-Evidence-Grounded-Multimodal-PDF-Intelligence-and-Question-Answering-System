# Live Gemini verification

Gemini `gemini-3.5-flash-lite` responded through the real FastAPI application on 9 December 2026. The final benchmark sent 11 requests to Gemini and received 11 structured drafts over 12 SDK attempts. All 11 produced a grounded HTTP 200 response, including two correct out-of-book abstentions. Both frozen synthesis probes passed answer and citation scoring. [Final raw results](../evaluation/results/phase05_2_release.json) · [Source audit](PHASE_05_2_REPORT.md)

- **Structured probe.** The CLI probe succeeded in 1,665.3 ms after the first prompt revision and 2,017.81 ms on the release prompt. The applicant separately reported an earlier 20,818.3 ms probe.
- **Cross-section synthesis.** The model used §5.1 and §5.2 to explain validation folds and a final untouched test set.
- **Table and figure synthesis.** The model combined Table 7.2.1 with Figure 5.5.1 to explain boosting, early stopping and the widening loss gap.
- **Grounding and errors.** The first full run rejected two drafts. The final run retried one SDK timeout and recovered. The separate short-timeout check exhausted two attempts and returned HTTP 504. Unsupported answers returned the canonical refusal with empty sources.
- **False premise.** The live application corrected the Ridge/Lasso premise using Table 3.5.1 on the deterministic table route.
- **Timing.** Provider median was 2,193.20 ms over 11 calls. The 65 local requests had a 66.73 ms median. [Performance report](PERFORMANCE_REPORT.md)

## Reproduce with PowerShell

Put your authorised Gemini key and `GEMINI_MODEL=gemini-3.5-flash-lite` in the ignored local `.env`. Use an account that already has access to that model. Run the probe, then start the existing application.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8768 --no-access-log
```

In a second PowerShell window, run the 76 questions with the previously blocked cases first. Choose a new output file for each repeat.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8768 --prioritize-ids NL-11 NL-12 NL-15 NL-22 NL-23 DEV-TXT-05 DEV-TXT-06 HO-TXT-04 HO-TBL-03 P05-SYN-01 P05-SYN-02 --output evaluation/results/release_repeat.json
```

`/ready` and `/api/status` report whether Gemini is configured. The probe and actual synthesis responses establish live service access. The historical Phase 05.1 run had no configured provider and recorded 11 blocked requests. [Phase 05.1 report](PHASE_05_1_REPORT.md)
