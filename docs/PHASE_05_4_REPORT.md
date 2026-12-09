# Phase 05.4 · Targeted reliability and final confirmation

The evaluation started from `7811413`. The tested implementation was frozen at `6f1212b51326b017a030c20212c62af7e1adefe9` before any final confirmation requests. It ran through the actual FastAPI application at `127.0.0.1:8772` with `gemini-3.5-flash-lite`. Twenty new questions cover six calculations, five cross-chapter cases, two tables, two figures, two conceptual questions, one mixed-scope question and two unsupported questions. The overlap audit included the Phase 05.3 datasets and historical tests. It found zero exact or normalized duplicates. The six math cases are explicitly marked as changed-input generalisation. [Source-verified questions](../evaluation/phase05_4_confirmation_questions.json) · [Freeze manifest](../evaluation/phase05_4_freeze.json) · [Overlap audit](../evaluation/results/phase05_4_overlap.json)

## Untouched confirmation

| Metric | Observed |
| --- | ---: |
| Strict answers | 12/20 |
| Citation correctness | 12/20 |
| HTTP 200 | 14/20 |
| Calculations | 4/6 |
| Cross-chapter reasoning | 3/5 |
| Unsupported abstention | 2/2 |
| False abstention on answerable cases | 1/18 |

Five grounding failures and one provider availability failure accounted for the six failed requests. There were 14 logical provider calls, 15 SDK attempts and one retry. Provider p50/p95 was 1,663.08/2,664.64 ms from 14 samples. Local p50/p95 was 75.40/140.25 ms from six samples. One correct answer did not cite the source establishing that hyperparameters are chosen before training. Remaining weaknesses included alternate numeric input phrasings, reporting a missing Gaussian-mixture membership cutoff while explaining responsibilities, detailed figure and table interpretation, and incomplete cross-chapter support. No implementation change followed the untouched confirmation. [Scored confirmation](../evaluation/results/phase05_4_confirmation_scored.json)

## Scope and safeguards

The 60-case regression improved from 36/60 to **43/60 strict answers**, 44/60 to **52/60 citations**, and 50/60 to **55/60 HTTP 200**. Calculation accuracy improved from 3/8 to **8/8**. Cross-chapter accuracy improved from 1/4 to **2/4**. Figure scores moved from 8/9 to **7/9**. Eight of the ten cases previously rejected by grounding completed. The full run had four grounding rejections and one terminal provider availability error. No license or billing changes were used to obtain these results. [Scored 60-case regression](../evaluation/results/phase05_4_60_regression_scored.json)

The 60-case run made 51 logical provider calls, 59 SDK attempts and eight retries. Provider p50/p95 was 1,420.00/3,018.89 ms. The nine local responses had p50/p95 of 89.06/155.10 ms. Median input/output tokens were 2,449.5/186.5 (50 samples), compared with 2,666/208 (13 samples) on the untouched confirmation. The SDK did not report thought tokens for either set.

The reused Phase 05.3 confirmation improved from 14/20 to **16/20** strict answers, 16/20 to **18/20** citations, and 18/20 to **19/20** HTTP 200. The reused calculation subset improved from 3/6 to **6/6**. Gemini handled 14 logical calls and 18 SDK attempts, with p50/p95 of 1,621.54/3,402.21 ms. This set is now regression evidence. [Reused 20-case results](../evaluation/results/phase05_4_20_regression_scored.json)

The historical release regression fell from 74/76 to **71/76 answers** and **71/76 citations**, with **73/76 HTTP 200**. The 50-case split scored 49 answers and 50 citations, the 24-case split scored 21 and 20, and the two synthesis probes scored 1 and 1. `NL-15`, `NL-22` and `P05-SYN-02` returned grounding errors. Gemini handled 11 logical calls and 12 attempts. Provider p50/p95 was 1,764.27/2,508.39 ms and warm local p50/p95 was 56.83/97.46 ms (65 responses). The three extra failures mean the historical performance target was missed. [Historical 76-case regression](../evaluation/results/phase05_4_76_regression.json)

The all-essential-source Recall@6 remained 52/56 on the 60-case regression, versus 54/56 for at least one source. The untouched 20 reached 15/18 all-source and 17/18 any-source. The gap helps explain some missing citations. It does not account for every synthesis or grounding failure.

Targeted changes were implemented for rule-based mathematical deductions, compact multi-source evidence coverage, supported chapter identifiers and metric clarification. They keep the same public API and use the same book, BGE-small embeddings, BM25, reciprocal-rank fusion, and persistent NumPy index. The Gemini transport retains bounded SDK retry and timeout settings. Benchmarks use one request at a time, a 4.5-second provider interval, and a 48-second cooldown after an observed rate-limit error. Historical Phase 05.3 and current regressions use the same pacing. Provider variability still affects outcomes. [Reasoning changes](REASONING_IMPROVEMENT_REPORT.md) · [Ten grounding cases](GROUNDING_REJECTION_ANALYSIS.md)

## Reproduce on Windows

From the repository root, stop the previous application after confirming its identity. Start the canonical foreground application on its default port or use the dedicated verification port shown here. Restart after changing code or `.env`.

```powershell
.\scripts\run.ps1 -Port 8772
```

In a second window use a new output filename for each repeat. The archived AI semantic reviews are bound to their raw response hashes. A new capture needs its own review.

```powershell
$revision = git rev-parse 6f1212b
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 capture --freeze evaluation/phase05_4_freeze.json --output evaluation/results/phase05_4_repeat_raw.json --base-url http://127.0.0.1:8772 --revision $revision --provider-interval 4.5 --quota-cooldown 48
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 score --raw evaluation/results/phase05_4_confirmation_raw.json --review evaluation/results/phase05_4_confirmation_review.json --output evaluation/results/phase05_4_confirmation_rescored.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8772 --provider-interval 4.5 --quota-cooldown 48 --output evaluation/results/phase05_4_release_repeat.json
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
```

The 60 and 20 historical sets use the same capture command with `evaluation/phase05_3_freeze.json` and `evaluation/phase05_3_confirmation_freeze.json`, respectively. For regular use run `.\scripts\run.ps1` on port 8000 and check `/ready` and `/api/status`.

## Verification and readiness

The automated suite passed **167 tests** with one optional native FAISS skip. Chrome smoke testing covered table and figure previews, calculations, abstention and responsive layouts. Both original PDFs matched their SHA-256 fingerprints. The 176-chunk corpus and the 157 × 384 NumPy index verified with no evaluation questions indexed. The public `/ask` and citation schemas matched the official task. The application kept the 20-second SDK timeout and at most one configured application transport retry. Evaluation used one concurrent request. The audit did not introduce a global request throttle for other clients.

The canonical startup guard refused an occupied port and left the evaluation listener intact. The old normal application listener was replaced with the current checkout after confirming it had no active connections. The applicant’s launcher and local credential file stayed in place.

The package remains usable for the local demo and the frozen historical and independent results are ready for review. It did not meet the internal unseen-answer, citation, mathematical and cross-chapter targets, or preserve the prior aggregate historical score. The applicant's disclosure, private reviewer access and demo video still need completion before submission.
