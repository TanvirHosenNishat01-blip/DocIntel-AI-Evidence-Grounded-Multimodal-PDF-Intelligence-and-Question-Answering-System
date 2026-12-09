# Phase 05.3 · Independent reliability audit

Verified 9 December 2026 on Windows with the existing CPython 3.13.15 environment, local BGE, the NumPy exact index and `gemini-3.5-flash-lite`. The prior work did not include a qualifying document-wide holdout. The primary benchmark added 60 prompts, and the fixed application was checked on another 20 frozen prompts. [Method and exact commands](UNSEEN_QUESTION_STRESS_TEST.md)

## Results and interpretation

| Run | HTTP 200 | Strict answers | Correct citations |
| --- | ---: | ---: | ---: |
| Original independent 60, `df42eb3` | 18/60 | 9/60 | 15/60 |
| Same 60 after fixes, `63066d4` | 50/60 | 36/60 | 44/60 |
| Untouched confirmation 20, `63066d4` | 18/20 | 14/20 | 16/20 |
| Historical release regression, `63066d4` | 76/76 | 74/76 | 74/76 |

The first baseline observed 27 rate-limit failures, one provider availability failure, and 14 rejected drafts. The paced rerun of the 60 had ten grounded-draft rejections and zero terminal rate-limit errors. The confirmation observed zero rate-limit failures and two rejected drafts. All frozen questions were attempted. The rerun combined application fixes with pacing, so the aggregate change does not isolate the code's contribution. [Per-chapter, per-category and retrieval results](GENERALISATION_REPORT.md)

Provider use was 54 logical calls, 84 SDK attempts and 30 retries in the first run, compared with 16 logical calls, 16 attempts and no retries in the 20-case confirmation. The original run's 54 provider samples had p50 **1.099 s** and p95 **2.332 s**, and its six local responses had p50 **85.96 ms** and p95 **151.96 ms**. The confirmation's 16 provider samples had p50 **1.511 s** and p95 **2.259 s**, and its four local responses had p50 **81.93 ms** and p95 **113.67 ms**. Baseline end-to-end p50/p95 were **877.02/2,409.87 ms** (60), and confirmation p50/p95 were **1,545.36/2,300.04 ms** (20). The original provider sample includes failed calls and rate-limit responses.

Gemini reported usage on 26 baseline drafts (median **2,440.5 input** and **204 output** tokens) and on 16 confirmation drafts (median **2,202.5 input** and **180.5 output** tokens). Thought-token telemetry was unavailable in both runs. [Raw baseline](../evaluation/results/phase05_3_unseen_raw.json) · [Raw confirmation](../evaluation/results/phase05_3_confirmation_raw.json)

The same-60 regression made **56 Gemini calls and 57 attempts**. One availability error recovered on retry. Provider p50/p95 were **1,452.65/2,374.26 ms** for 56 calls, local HTTP was **127.97/138.01 ms** for four completed requests, and end-to-end HTTP was **1,546.47/2,373.97 ms** across 60. All 56 returned SDK drafts reported input and output token counts, with medians of **2,415** and **176.5**, respectively. [Raw same-60 regression](../evaluation/results/phase05_3_unseen_regression_raw.json)

## Targeted application changes

- Normalise qualified cross-validation abbreviations, preserving bare `CV` ambiguity.
- Defer explicit follow-up clauses to synthesis when a one-cell lookup would omit part of the request.
- Reuse verified formula handlers for a signed score expressed in words, a residual derived from the fitted house model and sale price, and weighted information gain from child counts and impurities.
- Classify verified table and figure labels as source metadata during the numeric check. Reject unsupported factual numbers, unknown labels and altered quotes as before.

The original raw responses and reference-based grades were retained. Implementation checkpoint `63066d475a250dff8737f6178d1253268e7ae37b` precedes confirmation. Five new automated checks cover failure modes without hard-coding any of the unseen questions in runtime code. [Failure analysis](FAILURE_ANALYSIS.md)

The signed residual, spoken negative sigmoid and weighted information gain were correct on the rerun. The compound training/validation-error table request returned both diagnoses and remedies. The qualified nested CV case answered after the fix but omitted the explicit inner/outer distinction. The stratified CV case reached Gemini and failed grounding. [Semantic rerun results](../evaluation/results/phase05_3_unseen_regression_scored.json)

## Integrity and verification

Both original PDF hashes matched and the PDFs still contain 48 and 4 physical pages. The corpus fingerprint remained `6e27de78dd220b4f236ad0c720e0cc96cc91afe9d01a4742e35330756baab325` with 176 chunks. Index verification confirmed 157 normalized 384-dimensional vectors and a maximum embedded length of 473 tokens. No evaluation question text or task content entered the searched corpus. Both question-file hashes and all freeze inputs were checked against the staged bytes.

The real `/health`, `/ready`, `/openapi.json` and invalid-input `/ask` checks passed. Both scored runs and the same-60 regression preserved the `answer` and `sources` JSON contract on all HTTP 200 responses. Chrome smoke tests passed at 360, 768, 1024, and 1440 pixels. `pip check` passed. Automated verification reported 157 passed and one optional native FAISS skip. The Git credential and restricted-path audit passed. The existing untracked launcher remains in place.

## Readiness

The mandatory FastAPI contract, table/figure workflows, original-PDF grounding and deterministic formula handlers remain implemented. The 20-case results miss the internal unseen accuracy and citation targets. The confirmation still found implicit numerical reasoning failures, incomplete comparisons, and false abstentions. This limits claims about reliability on untested questions. No fixes followed observation of the confirmation cases.

The engineering audit is a local checkpoint. The applicant's own AI disclosure, the private reviewer access and the demo video remain submission tasks. [NidusLab verification matrix](FINAL_VERIFICATION_REPORT.md) · [Submission checklist](SUBMISSION_CHECKLIST.md)
