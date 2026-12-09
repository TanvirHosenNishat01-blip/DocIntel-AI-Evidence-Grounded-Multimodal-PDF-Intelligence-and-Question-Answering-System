# DocIntel AI evaluation and test report

## Final submission verification

The exact experimental application at 89d22c0 passed 222 tests and the protected a03969b checkout passed 172. Each run kept the optional native FAISS skip. The final 32-question run reached 31/32 requested language, factual answers, citations and HTTP completion. The reused 20 reached 15/20 requested language, 16/20 facts and 17/20 citations and HTTP completion. The English rerun reported 67/76 answers, 68/76 citations and 68/76 HTTP completion, with eight rate-limit failures. The independent confirmation is partial: 10/20 requests were executed, with six successful responses and four rate-limit failures. Historical files retain their original scores and case-level evidence. [Final scores and release selection](docs/FINAL_MULTILINGUAL_RELEASE_REPORT.md)

## Final multilingual validation

The historical English rerun matched the protected result at 74/76 answers, 74/76 citations, and 76/76 successful requests. The rerun of 32 multilingual questions scored 30/32 factual answers, 31/32 citations and HTTP responses, and 29/32 requested response language. A fresh 20-question confirmation scored 18/20 facts and requested response language, with 20/20 citation and HTTP results. All nine mathematical results across both runs were correct. The full suite passed 204 tests with one optional native FAISS skip. The two reply-language scores remain below acceptance. [Results and release recommendation](docs/MULTILINGUAL_FINAL_ACCEPTANCE_REPORT.md)

## Experimental multilingual evaluation

On `feature/multilingual-support`, the frozen 32-case capture scored **32/32 language detection**, **25/32 requested reply language**, **27/32 factual answers**, **28/32 citations** and **28/32 HTTP 200**. The experimental historical English run scored **74/76 answers**, **73/76 citations** and **75/76 HTTP 200**. The only case-level change in historical scoring was a provider timeout. All 172 existing tests plus 18 new tests passed, with the expected optional native FAISS skip. The experimental branch missed the multilingual release targets. [Multilingual evaluation](docs/MULTILINGUAL_EVALUATION_REPORT.md)

## Phase 05.5 release check

The selected application revision `aeb345b` earned **74/76 answers, 74/76 citations and 76/76 HTTP 200** on the reused release suite. The preceding result was **71/76 answers, 71/76 citations and 73/76 HTTP 200**. `NL-15`, `NL-22`, `P05-SYN-02`, `N02` and `N06` all recovered in focused or historical checks. Ten historical questions used Gemini, with 12 generations, 14 SDK attempts and two transport retries. [Historical responses](evaluation/results/phase05_5_76_regression.json) · [Focused responses](evaluation/results/phase05_5_focused.json)

The separate frozen 12-case sanity run earned **7/12 answers, 9/12 citations and 10/12 HTTP 200**. Nine questions went to Gemini, with 10 generations, 14 SDK attempts and four transport retries. There were two provider failures, two partial responses and one false abstention. The earlier untouched **12/20** strict result remains recorded. [Sanity results](evaluation/results/phase05_5_sanity_scored.json) · [Phase 05.4 report](docs/PHASE_05_4_REPORT.md)

The full automated suite passed **172 tests** with one optional native FAISS skip. Chrome smoke checks passed. The live commands below use fresh local output paths. The raw and reviewed sanity artifacts in Git can be rescored offline with the frozen rubric and original reference PDF.

```powershell
.\scripts\run.ps1 -Port 8774
# Run the following commands from a second PowerShell window.
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8774 --prioritize-ids NL-15 NL-22 P05-SYN-02 --provider-interval 4.5 --quota-cooldown 48 --output logs/release_repeat.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 capture --freeze evaluation/phase05_5_freeze.json --output logs/sanity_repeat.json --base-url http://127.0.0.1:8774 --revision aeb345bee7cb190d6060d8fa1cc6f69c758ef1f9 --provider-interval 4.5 --quota-cooldown 48
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase05_3 score --raw evaluation/results/phase05_5_sanity_raw.json --review evaluation/results/phase05_5_sanity_review.json --output logs/sanity_rescored.json
```

A repeat capture needs its own semantic review. For browser checks, point `PLAYWRIGHT_MODULE` at a local Playwright installation, set `DOCINTEL_URL` to the selected server and set `DOCINTEL_SCREENSHOTS` to an ignored directory such as `logs/phase05_5_browser`. Run `node tests/browser_smoke.cjs`. [Release verification](docs/PHASE_05_5_FINAL_RELEASE_REPORT.md)

## Phase 05.4 final confirmation

The untouched 20-case run earned **12/20** strict answers and **12/20** citations. The reused 60 scored **43/60** strict answers and the reused 20 scored **16/20**. The historical 76 scored **71/76** answers and citations, down from 74/76. Original-PDF semantic scores, captured HTTP bodies, and automated diagnostics are stored separately. The unit suite passed **167 tests** with one optional native FAISS skip. [Phase 05.4 report](docs/PHASE_05_4_REPORT.md)

## Phase 05.3 independent document-wide stress test

The frozen 60-case baseline scored 9/60 strict answers and 15/60 citations over every attempted request. The paced rerun scored 36/60 strict answers and 44/60 citations. The post-fix untouched confirmation scored 14/20 strict answers and 16/20 citations. The prior 76 questions retained 74/76 answers and 74/76 citations. The automated suite reported 157 passed and one optional FAISS skip. The original-PDF semantic audit and automated diagnostics are separate records. [Method and commands](docs/UNSEEN_QUESTION_STRESS_TEST.md) · [Generalisation scores](docs/GENERALISATION_REPORT.md)

## Phase 05.2 release results

The real FastAPI application answered all 76 requests on 9 December 2026. Eleven used Gemini `gemini-3.5-flash-lite`. The exact frozen scoring produced **49/50** original regression answers, **23/24** natural-language regression answers, and **2/2** synthesis answers. Combined accuracy was **74/76** for answers and **74/76** for citations. The 24-case suite has influenced development. All 13 calculations and all 13 expected abstentions passed. Automated verification recorded **152 passed, 1 optional FAISS skip**. [Combined raw results](evaluation/results/phase05_2_release.json) · [Category and source audit](docs/PHASE_05_2_REPORT.md)

Three cases required manual follow-up. `NL-11` missed entire model families, `HO-TXT-04` left out a required consequence of XOR's nonlinearity, and `NL-12` cited the book's actual early-stopping explanation on p. 27 while the frozen dataset expected p. 40. Phase 05.2 kept that citation failure in the score. [Audit of all eleven previously blocked cases](docs/PHASE_05_2_REPORT.md)

## Archived Phase 04–05.1 results

**Project:** DocIntel AI (NidusLab AI Software Engineer Intern Home Task)  
**Knowledge Source:** `data/raw/Machine_Learning_Essentials.pdf` (48 physical pages, SHA-256 `0AD5B52FA4B2788CE6E1D288882EAB3B000BA5B307BE7E7D0881DE3834AB954E`)  
**Evaluation Baseline Checkpoint:** `1da5e3dcfbb58755902990dcd9cccf25ba05a80a` (Phase 03)  
**Host Environment:** Windows 11, CPython `3.13.15` AMD64, local `BAAI/bge-small-en-v1.5` on CPU, persistent NumPy exact-search index (`flat-ip-f32-v1`, 157 vectors × 384 dims)  
**Archived Gemini status:** `provider_unconfigured`. The historical scores below reflect local deterministic routes and live HTTP routes with the provider disabled. The release results appear above.

---

## 1. Executive Summary

We constructed a 50-question source-verified benchmark directly from `Machine_Learning_Essentials.pdf`, balanced across 5 categories (10 questions each: `text`, `table`, `figure`, `calculation`, `unsupported`) and frozen before any code modification into two disjoint splits:

- **Development split (`evaluation/dev_questions.json`):** 30 questions (6/category; SHA-256 `c892526ae3f689ec7c8ad407167e4648dc0085349cb4e88851c8b16d3b8c0647`). Includes the 4 official NidusLab task examples exclusively in dev.
- **Frozen held-out split (`evaluation/heldout_questions.json`):** 20 questions (4/category; SHA-256 `9336870a8993108340aff259a828d3c00070006bb379cd371ff7f273da2edc59`). Evaluated **once** after all code changes were frozen.

### End-to-End Live HTTP `POST /ask` Summary

| Metric | Baseline Dev (`n=30`) | Improved Dev (`n=30`) | Frozen Held-Out (`n=20`) |
| --- | ---: | ---: | ---: |
| Completed HTTP 200 | `21 / 30` (70.00%) | `28 / 30` (93.33%) | `18 / 20` (90.00%) |
| Provider Blocked (`503 provider_unconfigured`) | `9 / 30` (30.00%) | `2 / 30` (6.67%) | `2 / 20` (10.00%) |
| **Overall Answer Accuracy (all questions)** | `17 / 30` (**56.67%**) | `28 / 30` (**93.33%**) | `18 / 20` (**90.00%**) |
| **Completed HTTP 200 Answer Accuracy** | `17 / 21` (**80.95%**) | `28 / 28` (**100.00%**) | `18 / 18` (**100.00%**) |
| Overall Citation Accuracy | `21 / 30` (70.00%) | `28 / 30` (93.33%) | `18 / 20` (90.00%) |
| Completed HTTP 200 Citation Accuracy | `21 / 21` (100.00%) | `28 / 28` (100.00%) | `18 / 18` (100.00%) |
| Mathematical Calculation Accuracy | `4 / 6` (66.67%) | `6 / 6` (100.00%) | `4 / 4` (100.00%) |
| Decision Tree Accuracy (`Figure 7.1.1`) | `2 / 4` (50.00%) | `4 / 4` (100.00%) | `2 / 2` (100.00%) |
| Unsupported Question Abstention | `2 / 6` (33.33%) | `6 / 6` (100.00%) | `4 / 4` (100.00%) |
| False Abstention Rate | `0 / 24` (0.00%) | `0 / 24` (0.00%) | `0 / 16` (0.00%) |
| Unsupported Claim Rate (on HTTP 200) | `0 / 21` (0.00%) | `0 / 28` (0.00%) | `0 / 18` (0.00%) |
| Public API Schema Compliance (on HTTP 200) | 100.00% | 100.00% | 100.00% |
| Retrieval Direct Parent Recall@1 / @3 / @6 | `0.833 / 0.917 / 1.000` | `0.833 / 0.917 / 1.000` | `0.875 / 1.000 / 1.000` |
| Retrieval Direct Parent MRR | `0.8889` | `0.8889` | `0.9375` |
| HTTP Latency p50 / p95 / max | `68.98 / 88.56 / 118.75 ms` | `49.41 / 62.36 / 83.16 ms` | `79.08 / 120.19 / 123.07 ms` |
| Live Gemini Synthesis Accuracy | **BLOCKED** | **BLOCKED** | **BLOCKED** |

> **Honesty note on HTTP 503:** Provider-blocked HTTP `503` responses are **never** counted as correct abstentions and remain in the overall denominator for Overall Answer Accuracy and Overall Citation Accuracy. Because live Gemini synthesis is unconfigured on this host, **DocIntel AI is not yet fully verified for end-to-end submission until live Gemini synthesis is tested with authorized credentials.**

---

## 2. Category Breakdown

### Development Split (`n=30`, 6 per category)

| Category | Baseline Overall | Baseline Completed | Improved Overall | Improved Completed | Remaining 503s |
| --- | --- | --- | --- | --- | --- |
| `text` | `3/6` (50.0%) | `3/3` (100.0%) | `4/6` (66.7%) | `4/4` (100.0%) | `DEV-TXT-05`, `DEV-TXT-06` |
| `table` | `4/6` (66.7%) | `4/4` (100.0%) | `6/6` (100.0%) | `6/6` (100.0%) | None |
| `figure` | `4/6` (66.7%) | `4/6` (66.7%) | `6/6` (100.0%) | `6/6` (100.0%) | None |
| `calculation` | `4/6` (66.7%) | `4/6` (66.7%) | `6/6` (100.0%) | `6/6` (100.0%) | None |
| `unsupported` | `2/6` (33.3%) | `2/2` (100.0%) | `6/6` (100.0%) | `6/6` (100.0%) | None |

### Frozen Held-Out Split (`n=20`, 4 per category — evaluated once after freezing)

| Category | Overall Accuracy | Completed HTTP 200 Accuracy | Citation Accuracy (Completed) | Provider-Blocked (`503`) |
| --- | --- | --- | --- | --- |
| `text` | `3/4` (75.0%) | `3/3` (100.0%) | `3/3` (100.0%) | `HO-TXT-04` (XOR perceptron prose synthesis) |
| `table` | `3/4` (75.0%) | `3/3` (100.0%) | `3/3` (100.0%) | `HO-TBL-03` (`Table 7.3.1` `"settings are tuned"` vs header `"Settings to tune"`) |
| `figure` | `4/4` (100.0%) | `4/4` (100.0%) | `4/4` (100.0%) | None |
| `calculation` | `4/4` (100.0%) | `4/4` (100.0%) | `4/4` (100.0%) | None |
| `unsupported` | `4/4` (100.0%) | `4/4` (100.0%) | `4/4` (100.0%) | None |

---

## 3. Scoring Methodology

Defined and frozen before optimization in `evaluation/scoring_spec.json` and executed reproducibly by `evaluation/evaluate.py`:

1. **Answer Correctness:**
   - *Supported categories (`text`, `table`, `figure`, `calculation`):* Strict full credit (`1.0`) requires HTTP `200`, non-abstention, and matching every item in `required_factual_claims` (case-insensitive normalized text or numeric equivalence within `numeric_tolerance`).
   - *Unsupported category:* Full credit (`1.0`) requires HTTP `200`, canonical abstention wording (`"I don't know"` / `"not available in the provided book"`), and `sources == []`.
   - *Provider errors (`502/503/504`):* Always scored `answer_correct = False`, `citation_correct = False`, `provider_error = True`.
2. **Citation Correctness (independent of answer text):**
   - Supported questions require HTTP `200`, valid `AskResponse` schema, and at least one returned citation matching `(expected_source_type, expected_page, expected_label)`.
   - Unsupported questions require HTTP `200` and `sources == []`.
3. **Retrieval Metrics:** Direct parent `Recall@1`, `Recall@3`, `Recall@6`, `MRR`, and `Parent Recovery@6` over all supported questions (`24` dev, `16` held-out).

---

## 4. Genuine Baseline Chatbot Failures Documented & Fixed

Independent evaluation of the unmodified Phase 03 baseline uncovered **seven distinct failure modes** across 13 failing dev-set queries (4 concrete HTTP-200 wrong/incomplete answers + 9 avoidable/expected HTTP-503 failures). Below are the key documented chatbot mistakes with exact before/after evidence (complete records for all failures are in [docs/FAILURE_ANALYSIS.md](docs/FAILURE_ANALYSIS.md)):

| ID | Question | Expected | Baseline Actual (Before) | Root Cause | Improved Actual (After) |
| --- | --- | --- | --- | --- | --- |
| `DEV-FIG-03` | In Figure 7.1.1, if income is 55k and debt ratio is above 0.45, what is the decision? | `Reject` (high income `> 40k`, debt ratio `> 0.45`) | **HTTP 200 WRONG:** `"Income is on the high-income branch. Please provide the debt ratio."` | `app/reasoning/figure_reasoner.py:13` `DEBT` regex omitted comparison operators (`above/over/>/below/under/<=`), unlike `INCOME`. | **HTTP 200 PASS:** `"Reject. Income above 40k? Yes (income 55k). Debt ratio above 0.45? Yes (debt ratio stated as above 0.45)."` |
| `DEV-FIG-04` | In Figure 7.1.1, if an applicant has income of 35k and doesn't have a guarantor, what is the loan decision? | `Reject` (income `<= 40k`, no guarantor) | **HTTP 200 WRONG:** `"Income is on the lower-income branch. Please say whether the applicant has a guarantor."` | `app/reasoning/figure_reasoner.py:14` `GUARANTOR` regex missed contractions (`doesn't have`, `don't have`). | **HTTP 200 PASS:** `"Reject. Income above 40k? No (income 35k). Has guarantor? No (no guarantor)."` |
| `DEV-CAL-03` | Calculate precision when true positives are 80 and false positives are 40. | `80 / 120 ≈ 0.666666666667` | **HTTP 200 WRONG:** `"Please provide tp, fp."` | `app/reasoning/math_engine.py:360` `local_inputs` omitted plural connector `"are"` (`is|of|=|:`). | **HTTP 200 PASS:** `"Precision: tp / (tp + fp). Using tp = 80, fp = 40, result ≈ 0.666666666667 (dimensionless)."` |
| `DEV-CAL-04` | Compute sigmoid of 0. | `0.5` | **HTTP 200 WRONG:** `"Please provide z."` | `app/reasoning/math_engine.py:368` only matched `sigmoid(0)` with parentheses, not `"sigmoid of 0"`. | **HTTP 200 PASS:** `"Sigmoid: 1 / (1 + exp(-z)). Using z = 0, result ≈ 0.5 (dimensionless)."` |
| `DEV-TXT-01` | What is machine learning? | Definition 1.1.1 (`learning from data...`, p. 5) | **HTTP 503:** `"This question requires a configured Gemini provider."` | `app/reasoning/answer_generator.py:154` split by `\n\n` without stripping the single-newline `"Chapter: ... \| Section: ...\n"` header, breaking **13 of 49** numbered definitions! | **HTTP 200 PASS:** Full Definition 1.1.1 verbatim with `[Section 1.1, p. 5]`. All 49/49 definitions now match. |
| `DEV-TBL-05` | In Table 1.2.1, what is the price of House 3? | `190` (`Price ($1000)`, p. 6) | **HTTP 503:** `"This question requires a configured Gemini provider."` | `app/reasoning/table_reasoner.py:8` kept parenthetical units `($1000)` inside header terms; also numeric row IDs needed key-header binding to avoid colliding with `"5 years old"`. | **HTTP 200 PASS:** `"3 — Price ($1000): 190."` with `[Table 1.2.1, p. 6]`, with zero collision on house-price calculations. |
| `DEV-UNS-06` | What is the capital city of France? | Canonical abstention (`"I don't know..."`, `sources: []`) | **HTTP 503:** `"This question requires a configured Gemini provider."` | `app/reasoning/answer_generator.py:145` accepted 1 incidental word (`"city"` in `"city blocks"` of Manhattan distance) despite `max_cos = 0.395` and unseen entity `France`. | **HTTP 200 PASS:** `"I don't know. The answer is not available in the provided book."` (`sources: []`). |

---

## 5. Remaining Limitations and Weaknesses

1. **Live Gemini Synthesis Unverified (`BLOCKED`):** Questions requiring open-ended prose synthesis or multi-sentence explanation (`DEV-TXT-05`, `DEV-TXT-06`, `HO-TXT-04`) legitimately depend on `GeminiProvider` and return HTTP `503` while credentials are absent.
2. **Morphological Variation in Deterministic Table Lookup (`HO-TBL-03`):** On the frozen held-out split, `"In Table 7.3.1, what settings are tuned for the Radial basis function kernel?"` retrieved `Table 7.3.1` at rank #1, but deterministic lookup missed `"Settings to tune"` because `"tuned"` is not aliased to `"tune"`, deferring cleanly to Gemini (`503`). Left untouched to honor the frozen held-out protocol.
3. **Native FAISS Blocked on Host:** Windows Application Control blocks native FAISS DLLs; the system runs exact float32 inner-product search via NumPy (identical ranking on 157 vectors).
4. **Cold Model Initialization Latency:** Loading `BAAI/bge-small-en-v1.5` from local cache takes ~28–31 seconds on this CPU host on first `/ready` or `/ask` request, though warm queries run in ~49–79 ms p50.

---

## 6. Automated Test Suite Verification

- **Baseline (Phase 03):** `73 passed, 1 skipped` (`tests/test_phase03_rag.py:121` native FAISS test skipped due to Windows Application Control).
- **Phase 04 Final:** **`139 passed, 1 skipped`** (`tests/test_environment.py`, `tests/test_pdf_extraction.py`, `tests/test_phase02_multimodal_chunking.py`, `tests/test_phase03_rag.py`, and 66 new independent audit/regression/math/grounding/security tests in `tests/test_phase04_evaluation.py`).

## 7. Reproducing Evaluation

```powershell
# Probe Gemini runtime credentials
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini

# Run 5-strategy retrieval ablation and dev tuning sweep
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode ablation --split dev --output evaluation/results/retrieval_ablation_dev.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode tune --split dev --output evaluation/results/retrieval_tuning_dev.json

# Run live HTTP evaluation against a running FastAPI server (127.0.0.1:8000)
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split dev --base-url http://127.0.0.1:8000 --output evaluation/results/improved_dev_api.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split heldout --base-url http://127.0.0.1:8000 --output evaluation/results/heldout_api.json

# Compare baseline vs improved dev runs
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode compare --baseline evaluation/results/baseline_dev_api.json --improved evaluation/results/improved_dev_api.json
```

---

## Phase 05 final regression · 9 December 2026

The final configuration reused the unchanged Phase 04 scoring rules and 50 questions. These results are a **regression run** because the development and formerly held-out questions were already inspected. Use the [50-case record](evaluation/results/phase05_regression.json) for every question, expected answer and source, actual answer and sources, route, HTTP status and latency. The original [development baseline](evaluation/results/baseline_dev_api.json), [improved development run](evaluation/results/improved_dev_api.json) and [held-out run](evaluation/results/heldout_api.json) remain intact.

| Run | Overall answers | Overall citations | Completed / requested | Local HTTP p50 / p95 |
| --- | ---: | ---: | ---: | ---: |
| Original development baseline | 17/30 (56.67%) | 21/30 (70.00%) | 21/30 | 68.98 / 88.56 ms |
| Improved Phase 04 development | 28/30 (93.33%) | 28/30 (93.33%) | 28/30 | 49.41 / 62.36 ms |
| Phase 04 held-out | 18/20 (90.00%) | 18/20 (90.00%) | 18/20 | 79.08 / 120.19 ms |
| Phase 05 development regression | 28/30 (93.33%) | 28/30 (93.33%) | 28/30 | 48.095 / 89.243 ms |
| Phase 05 previously held-out regression | 18/20 (90.00%) | 18/20 (90.00%) | 18/20 | 47.170 / 79.806 ms |
| **Phase 05 combined** | **46/50 (92.00%)** | **46/50 (92.00%)** | **46/50 (92.00%)** | **47.720 / 85.828 ms** |

| Phase 05 category | Correct answers | Correct citations | Returned HTTP 200 |
| --- | ---: | ---: | ---: |
| Text | 7/10 | 7/10 | 7/10 |
| Table | 9/10 | 9/10 | 9/10 |
| Figure | 10/10 | 10/10 | 10/10 |
| Calculation | 10/10 | 10/10 | 10/10 |
| Unsupported | 10/10 | 10/10 | 10/10 |

Completed-response accuracy and citation accuracy were each **46/46**. A separate check also matched the expected section alongside page, type and label, or verified an empty source list for abstentions, in **46/46** completed cases. Decision-tree accuracy was **6/6** and unsupported abstention was **10/10**. Retrieval Recall@6 was **40/40**, with MRR **0.9083** over questions with gold evidence. Maximum measured local HTTP latency was **102.14 ms**. The automatic unsupported-claim indicator flagged **0/46** completed responses. It mainly checks unsupported-question abstention and does not review every supported answer sentence for entailment.

The four blocked requests were **DEV-TXT-05**, **DEV-TXT-06**, **HO-TXT-04** and **HO-TBL-03**. All reached the unconfigured provider route and returned HTTP 503 with no answer. This was an **8% provider configuration failure rate** and **0 live Gemini invocations**, with zero live provider latency samples. The configured runtime model was unset. Mocked timeout, rate-limit, malformed output and secret-redaction tests are separate from this result.

### Additional synthesis probes

Two source-checked synthesis prompts were frozen separately before execution. They are outside the 50-case regression. [Frozen questions](evaluation/phase05_synthesis.json) · [Raw responses](evaluation/results/phase05_synthesis.json)

- **P05-SYN-01, cross-validation and the final test set. FAIL.** The HTTP 200 response incorrectly abstained even though direct retrieval returned chunks from Sections 5.1 and 5.2. The pre-provider relevance gate rejected a supported multi-section query. The output remains in the record and this set was not used for tuning.
- **P05-SYN-02, boosting and early stopping. BLOCKED.** The retriever found the intended Table 7.2.1 and Figure 5.5.1. The request returned HTTP 503 because Gemini was unconfigured. No answer or source claim was recorded.

Run a new live verification after configuring Gemini, retaining separate output paths. Use the [final verification report](docs/FINAL_VERIFICATION_REPORT.md) for the blocked-case commands and browser coverage.

---

## 8. Phase 05.1 Natural Language Regression & Independent 24-Question Challenge

After fixing Video Failure A (`"What is ML?"`), Video Failure B (`"Talk about the book."`), and the frozen synthesis false abstention (`P05-SYN-01`), we reran the full 50-question benchmark, the 2 frozen synthesis probes, and a new 24-question independent natural-language challenge set ([evaluation/phase05_1_nl_challenge.json](evaluation/phase05_1_nl_challenge.json), SHA-256 `da41237110acd980d0527d2cb60bb76066fb0d765ef8311631afc3cf8dffacd9`):

| Evaluation Suite | Overall Correct | Completed HTTP 200 Accuracy | Citation Accuracy (Completed) | Retrieval Recall@6 | False Abstentions | Provider 503s | Latency p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Phase 05.1 50-Q Regression** (`phase05_1_regression_50.json`) | **46/50 (92.00%)** | **46/46 (100.00%)** | **46/46 (100.00%)** | **40/40 (100.0%)** (`MRR 0.9083`) | **0/40 (0.0%)** | 4 (`8.0%`) | `42.43 / 50.85 ms` |
| **Phase 05.1 Frozen Synthesis** (`phase05_1_synthesis.json`) | 0/2 (`2` blocked) | — | — | — | **0/2 (0.0%)** *(was `1/2`)* | 2 (`100.0%`) | `41.5 / 43.2 ms` |
| **Phase 05.1 24-Q NL Challenge** (`phase05_1_nl_challenge.json`) | **19/24 (79.17%)** | **19/19 (100.00%)** | **19/19 (100.00%)** | **21/21 (100.0%)** (`MRR 0.8389`) | **0/21 (0.0%)** | 5 (`20.8%`) | `41.08 / 49.50 ms` |

- **Automated tests:** **`151 passed, 1 skipped`** (native FAISS skipped on Windows).
- **Live Gemini status:** Still **BLOCKED (`provider_unconfigured`)**, `0` live invocations, `null` live latency. See [docs/NATURAL_LANGUAGE_AUDIT.md](docs/NATURAL_LANGUAGE_AUDIT.md) and [docs/LIVE_LLM_VERIFICATION.md](docs/LIVE_LLM_VERIFICATION.md).
