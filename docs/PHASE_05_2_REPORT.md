# Phase 05.2 · Live Gemini and release verification

Verified 9 December 2026 on Windows with the existing CPython 3.13.15 environment and `gemini-3.5-flash-lite`. The starting checkpoint was `c6f1b05c29a1953187124bbc5d11576f479d06f6`. All 76 final requests returned HTTP 200. The frozen scorer accepted 74 answers and 74 citation results. Both synthesis probes invoked Gemini and passed. [Final raw results](../evaluation/results/phase05_2_release.json)

## Evaluation

| Suite | HTTP 200 | Correct answers | Correct citations |
| --- | ---: | ---: | ---: |
| 50-question regression | 50/50 | 49/50 | 50/50 |
| 24-question natural-language regression | 24/24 | 23/24 | 22/24 |
| Two frozen synthesis probes | 2/2 | 2/2 | 2/2 |
| **Combined** | **76/76** | **74/76 (97.37%)** | **74/76 (97.37%)** |

| Category | Correct answers | Correct citations |
| --- | ---: | ---: |
| Text | 21/23 | 21/23 |
| Tables | 13/13 | 13/13 |
| Figures | 14/14 | 14/14 |
| Calculations | 13/13 | 13/13 |
| Unsupported | 13/13 | 13/13 |

All 13 unsupported questions abstained correctly. All eight scored decision-tree cases passed. The frozen scorer flagged zero false abstentions across 63 supported questions. It checks required claim strings, numbers and expected citations, with limited detection of unsupported claims. The direct source audit below covers the previously blocked cases. Retrieval on 61 questions with annotated gold evidence scored Recall@1 **81.97%**, Recall@3 **91.80%**, Recall@6 **100%**, MRR **0.8844**. [Frozen scoring spec](../evaluation/scoring_spec.json)

Phase 05.1 scored **65/76** with 11 requests blocked by missing provider configuration. Both Phase 05.2 runs started with those 11 IDs. The first full live run recorded 74 HTTP 200 responses and scored 73/76 answers and 73/76 citations. Two structured drafts were rejected by the grounding checks. The final run used the revised prompt and kept all questions and scoring rules frozen. The 24-question challenge had already influenced development, so these runs are regression evidence. [Phase 05.1 archive](PHASE_05_1_REPORT.md) · [First Phase 05.2 full run](../evaluation/results/phase05_2_initial_release.json)

## Original-PDF audit of the eleven previously blocked cases

Physical PDF page numbers are used below. The table and figure were checked visually on pages 18, 27, 35 and 36. Other claims were checked against the relevant text in the same 48-page reference book.

| Case | Manual finding for the final live response |
| --- | --- |
| `NL-11` | **Incomplete.** Table 1.3.1 (p. 7) supports the listed algorithms. The answer omitted nearest neighbours, Naïve Bayes and ensembles, which the Preface (p. 2) covers. It also missed the frozen Preface citation. |
| `NL-12` | **Supported with citation mismatch.** Section 5.5 (p. 27) supports stopping when validation error stops improving and retaining the best model. The frozen scorer expects §8.4, p. 40, which discusses weight initialisation and gradient stability. The observed citation supports the answer. |
| `NL-15` | **Supported.** Table 3.5.1 (p. 18) marks Lasso as the method that sets weights exactly to zero. The answer identifies the requested method. The same row confirms Ridge does not. |
| `NL-22` | **Correct abstention.** §8.5 (p. 41) introduces attention and transformers. The book lacks the requested multi-head self-attention mechanism. No sources returned. |
| `NL-23` | **Correct abstention.** §7.2 (p. 35) names XGBoost as a gradient boosting implementation. It gives no histogram-based split procedure. No sources returned. |
| `DEV-TXT-05` | **Supported.** §1.2 (p. 6) explains one binary column per category, one active column per example, and avoiding artificial ordering. The returned §1.2 span includes p. 6. |
| `DEV-TXT-06` | **Supported.** §5.4 (pp. 26–27) explains why random search tends to find better settings for a fixed budget when only a few parameters matter. The answer preserves the qualification. |
| `HO-TXT-04` | **Correct core explanation, incomplete on the frozen rubric.** §8.1 (p. 38) supports the two-input XOR condition and the lack of a separating straight line. The answer left out the hidden-layer consequence required by the scorer. |
| `HO-TBL-03` | **Supported.** The Radial basis function row in Table 7.3.1 (p. 36) lists width (gamma) and C. Both settings and the actual table citation are present. |
| `P05-SYN-01` | **Supported.** §5.2 (pp. 24–25) supports k equal folds, k runs, and averaging scores. §5.1 (p. 24) reserves the test set for one final estimate after model selection. The answer includes both. |
| `P05-SYN-02` | **Supported with an inference.** Table 7.2.1 (p. 35) reports sequential boosting, a higher overfitting risk, and the need for early stopping. Figure 5.5.1 (p. 27) shows training loss still falling and validation loss edging upward after the minimum as the gap widens. The response's causal wording about sequential learners is an inference from the comparison. |

All final responses in this audit that included numeric or symbolic quantities agreed with the relevant source, including `k` folds and `k` runs. The visual synthesis made no exact curve-coordinate claim.

## Provider and performance

The structured probe passed in **2,017.81 ms** on the release prompt. The final 76-request run made **11 logical Gemini calls**, **12 SDK attempts**, received **11 drafts** and returned **11 grounded HTTP 200 responses** on the provider route. One transient timeout recovered on the configured retry. Provider-route terminal errors were **0/11** and SDK attempt errors were **1/12**. A separate live test with a 50 ms timeout produced two timeout attempts and HTTP 504, verifying that an exhausted provider call stays distinct from book abstention.

| Final latency | Samples | Min | p50 | p95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Provider lifecycle | 11 | 1,129.27 ms | 2,193.20 ms | 14,455.04 ms | 20,287.31 ms |
| Gemini SDK work across attempts | 11 | 1,125.27 ms | 2,172.90 ms | 14,326.28 ms | 20,033.44 ms |
| Local draft parsing and validation | 11 | 0.05 ms | 0.08 ms | 0.23 ms | 0.28 ms |
| Warm local HTTP without Gemini | 65 | 51.38 ms | 66.73 ms | 113.06 ms | 122.65 ms |

The release prompt uses compact JSON and gives clearer directions on exact evidence quotes, answer scope, unsupported methods and internal IDs. Median prompt tokens fell from **2,114 to 2,052** on the same eleven cases. Both final synthesis probes passed and accepted provider responses rose from **7/11 to 11/11** in the measured comparison. Provider median moved from **2,222.06 ms to 2,193.20 ms**, while p95 rose from **9,535.59 ms to 14,455.04 ms**. The small sequential samples and the retried timeout provide insufficient evidence for a general latency improvement. [Provider baseline](../evaluation/results/phase05_2_provider_baseline.json) · [Detailed performance report](PERFORMANCE_REPORT.md)

## Verification and release status

| Area | Result |
| --- | --- |
| Python and dependencies | **PASS**. Existing Python 3.13.15, `pip check` clean. |
| Source and index | **PASS**. Both original PDF SHA-256 hashes match. The task document has 4 pages. Corpus and index verification passed with 157 vectors, 384 dimensions and a 473-token maximum. |
| Application and schema | **PASS**. `/health`, `/ready`, `/api/status`, and the exact `/ask` JSON schema were verified. Empty questions returned 422. Natural-language smoke requests `What is ML?`, `Talk about the book.`, and `Summarize Chapter 3.` returned cited local answers. The Ridge question corrected the false premise on the table route. |
| Browser | **PASS**. Chrome smoke coverage at 360, 768, 1024 and 1440 px included the evidence viewer and figure zoom. |
| Tests | **PASS**. 152 passed, one skipped by Windows Application Control for optional native FAISS. Exact NumPy search was verified. The new test covers retry telemetry and the public JSON contract. |
| Security | **PASS**. Original PDFs, credentials, virtual environment and runtime caches are ignored. The real key was absent from the audited tracked and staged content and the captured runtime artifacts. Structured drafts have no enabled tool calls. Python restricts executable calculations to the existing allowlist. |
| NidusLab implementation | **PASS** for the tested backend, citation and UI requirements. The benchmark and report retain the remaining coverage and scoring limitations. [Requirement matrix](FINAL_VERIFICATION_REPORT.md) |
| External submission | **Pending**. Applicant disclosure, delivery of the private repository with reviewer access, and the 3–5 minute demo video remain. [Submission checklist](SUBMISSION_CHECKLIST.md) |

The local release checkpoint uses `fix: verify live Gemini synthesis and finalize DocIntel AI release`. The applicant's untracked launcher remains in the workspace.
