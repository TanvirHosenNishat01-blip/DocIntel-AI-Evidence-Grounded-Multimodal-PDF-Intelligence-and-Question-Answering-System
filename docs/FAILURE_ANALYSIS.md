# DocIntel AI failure analysis

## Phase 05.5 focused recovery

Two live baseline replays exposed specific failure mechanisms. `NL-15` quoted a yes/no row without the table headers that support the Lasso answer. `NL-22` returned related background and an invalid full-sentence missing-information field for a mechanism the book does not cover. `P05-SYN-02` recovered in the focused run with the original table and figure. Its archived draft is unavailable and the baseline replay encountered a provider error, so the original rejection cause is unresolved.

For `N02`, the replay proposed derived confusion counts as literal question inputs. The corrected route binds the supplied counts and computes the derived values with the audited specificity formula. For `N06`, the parser missed a phrase that introduced the starting centres. Shared list parsing now reads that construction. Both corrected cases returned HTTP 200 with deterministic working and book citations. [Phase 05.5 analysis](PHASE_05_5_FINAL_RELEASE_REPORT.md)

## Phase 05.4 targeted follow-up

The 05.3 failures remain preserved. The follow-up records provider infrastructure failures, formula and input problems, incomplete reasoning, citation coverage and grounding errors separately. [Reasoning report](REASONING_IMPROVEMENT_REPORT.md) · [Ten grounding replays](GROUNDING_REJECTION_ANALYSIS.md) · [Per-case baseline classification](../evaluation/results/phase05_4_baseline_failure_audit.json)

## Phase 05.3 unseen cases

The case-by-case audit records raw responses, expected and actual sources, retrieved evidence IDs, failure stages, severity, and remaining risks. [Scored baseline](../evaluation/results/phase05_3_unseen_scored.json)

| Case | What happened | Correction or remaining risk |
| --- | --- | --- |
| `U08` | The changed-input medical test was refused despite its worked example ranking first. The expected posterior was 42.86%. | The relevance gate is still brittle for some paraphrased probability applications. A future fix must verify the user-supplied event rates and derive their marginal probability safely. |
| `U13` | The answer returned a $198,400 price but omitted the requested +$11,600 residual. | Compose the two audited formulas, use the explicit sale amount in dollars, and cite the prediction and residual sources. |
| `U21`, `U60` | Qualified “CV” prompts reached an early abstention, even though the relevant cross-validation section appeared in the retrieved evidence. | Expand only the qualified cross-validation usages. Bare `CV` remains ambiguous. |
| `U23` | The table route returned only “Validation error = High.” Neither diagnostic comparison nor the requested remedies were present. | Explicit follow-up clauses route through synthesis instead of returning a single-cell fragment. Complex synthesized tables can still miss a facet. |
| `U32` | The calculator found the information-gain formula but asked for already stated counts and impurities. | Parse named vectors and common paired inputs. Keep the existing count and total validation. |
| `U03`, `U04`, `U07`, `U09` | The validator rejected structured drafts on numeric checks even though the cited asset was at the top of retrieval. | Treat an explicitly named table or figure ID already present in the selected source metadata as a reference. Continue to reject unsupported factual numbers. |
| `U54`, `U56` | One draft supplied an invalid quote or ID. Another used quotes unrelated to an ambiguous question. | The exact-quotation checks still apply. Source selection across chapters and clarification remain limitations. |

## Archived Phase 04–05.1 failures

This document catalogs every genuine failure observed on the unmodified Phase 03 baseline (`1da5e3dcfbb58755902990dcd9cccf25ba05a80a`) against the 30-question development benchmark (`evaluation/dev_questions.json`) and the 2 remaining provider-blocked failures on the frozen 20-question held-out benchmark (`evaluation/heldout_questions.json`).

All baseline outputs are archived verbatim in `evaluation/results/baseline_dev_failures.json`; improved dev outputs are in `evaluation/results/dev_comparison.json`; frozen held-out failures are in `evaluation/results/heldout_failures.json`.

---

## 1. Confirmed HTTP-200 Wrong/Incomplete Baseline Answers (4 Failures — All Fixed)

### Failure 1 — `DEV-FIG-03`: Operator-Qualified Debt Ratio Ignored in Figure 7.1.1

- **Question:** `"In Figure 7.1.1, if income is 55k and debt ratio is above 0.45, what is the decision?"`
- **Expected Answer:** `Reject` (Income 55k > 40k -> Yes; Debt ratio > 0.45 -> Yes -> Reject).
- **Baseline Actual Answer (HTTP 200):** `"Income is on the high-income branch. Please provide the debt ratio."`
- **Baseline Citations:** `[{"section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1"}]`
- **Retrieved Chunks (top 3):** `figure:7.1.1` (rank 1), `figure:6.1.1`, `formula:neighbour-vote`
- **Route Used:** Deterministic local figure route (`loan_answer`)
- **Root Cause:** `app/reasoning/figure_reasoner.py:13` defined `DEBT` as `r"\bdebt[ -]ratio\s*(?:is\s+|of\s+|[:=]\s*)?({NUMBER}\s*%?)"`, omitting comparison operators (`above|over|greater than|below|under|less than|at most|at least|>=|<=|[<>]`), even though `INCOME` already supported them. The parser failed to extract `debt_ratio`, causing `evaluate_decision_tree` to raise `KeyError("debt_ratio")`.
- **Fix Applied:** Upgraded `DEBT` in `app/reasoning/figure_reasoner.py` with operator-aware boundary parsing mirroring `INCOME`, rejecting straddling ranges cleanly (e.g., `"above 0.30"`) and validating `[0, 1]`.
- **After Fix (HTTP 200):** `"Reject. Income above 40k? Yes (income 55k). Debt ratio above 0.45? Yes (debt ratio stated as above 0.45)."` (PASS)
- **Remaining Limitation:** Unstructured paraphrases such as `"debt exceeds half of income"` still require the LLM route.

### Failure 2 — `DEV-FIG-04`: Contracted Negation Missed for Guarantor in Figure 7.1.1

- **Question:** `"In Figure 7.1.1, if an applicant has income of 35k and doesn't have a guarantor, what is the loan decision?"`
- **Expected Answer:** `Reject` (Income 35k <= 40k -> No; Has guarantor? No -> Reject).
- **Baseline Actual Answer (HTTP 200):** `"Income is on the lower-income branch. Please say whether the applicant has a guarantor."`
- **Baseline Citations:** `[{"section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1"}]`
- **Retrieved Chunks (top 3):** `figure:7.1.1` (rank 1), `worked_example:30`, `formula:neighbour-vote`
- **Route Used:** Deterministic local figure route (`loan_answer`)
- **Root Cause:** `app/reasoning/figure_reasoner.py:14-17` matched `"does not have"` but missed English contractions (`doesn't have`, `don't have`) and `"without any"`.
- **Fix Applied:** Expanded `GUARANTOR` and its negation detector in `app/reasoning/figure_reasoner.py` to support standard apostrophe/curly-apostrophe contractions (`doesn['’]t have`, `don['’]t have`, `n['’]t`).
- **After Fix (HTTP 200):** `"Reject. Income above 40k? No (income 35k). Has guarantor? No (no guarantor)."` (PASS)
- **Remaining Limitation:** Idiomatic negations like `"nobody will co-sign"` remain outside deterministic parsing.

### Failure 3 — `DEV-CAL-03`: Plural Verb Connector Missed in Math Input Extraction

- **Question:** `"Calculate precision when true positives are 80 and false positives are 40."`
- **Expected Answer:** `80 / (80 + 40) = 2/3 ≈ 0.666666666667`.
- **Baseline Actual Answer (HTTP 200):** `"Please provide tp, fp."`
- **Baseline Citations:** `[{"section": "5.3 Measuring Classification Performance", "page": 26, "type": "formula", "label": ""}]`
- **Retrieved Chunks:** `worked_example:26`, `text:5-3`, `table:5.3.2`, `formula:precision` (rank 4), `table:5.3.1`, `formula:f1`
- **Route Used:** Deterministic local math route (`local_inputs` -> `calculate`)
- **Root Cause:** `app/reasoning/math_engine.py:360` only allowed connectors `(?:=|:|\bis\b|\bof\b)?` between variable aliases and numbers, omitting plural `"are"` and `"equals"` / `"equal to"`.
- **Fix Applied:** Extended the connector group in `app/reasoning/math_engine.py` to `(?:=|:|\bis\b|\bare\b|\bequals?\b|\bequal to\b|\bof\b)?`.
- **After Fix (HTTP 200):** `"Precision: tp / (tp + fp). Using tp = 80, fp = 40, result ≈ 0.666666666667 (dimensionless)."` (PASS)
- **Remaining Limitation:** Word-order inversions such as `"80 true positives and 40 false positives"` without explicit `tp =` still rely on Gemini calculation-binding planning when configured.

### Failure 4 — `DEV-CAL-04`: Prepositional Sigmoid Input Missed

- **Question:** `"Compute sigmoid of 0."`
- **Expected Answer:** `0.5` (`1 / (1 + exp(0))`).
- **Baseline Actual Answer (HTTP 200):** `"Please provide z."`
- **Baseline Citations:** `[{"section": "4.1 Logistic Regression", "page": 20, "type": "formula", "label": ""}]`
- **Retrieved Chunks (top 3):** `formula:sigmoid` (rank 1), `figure:8.2.1`, `figure:4.1.1`
- **Route Used:** Deterministic local math route (`local_inputs` -> `calculate`)
- **Root Cause:** `app/reasoning/math_engine.py:368` matched only parenthesized `sigmoid(0)`, ignoring `"sigmoid of 0"`, `"sigmoid at 0"`, and `"sigmoid for 0"`.
- **Fix Applied:** Updated the `sigmoid` fallback regex in `app/reasoning/math_engine.py` to accept both `sigmoid(z)` and `sigmoid of/at/for z`.
- **After Fix (HTTP 200):** `"Sigmoid: 1 / (1 + exp(-z)). Using z = 0, result ≈ 0.5 (dimensionless)."` (PASS)
- **Remaining Limitation:** Complex phrasing such as `"evaluate the logistic curve when the score equals zero"` (written out as a word `"zero"`) requires LLM binding.

---

## 2. Structural Bugs Causing Avoidable HTTP-503 Failures on Supported Questions (3 Fixed)

### Failure 5 — `DEV-TXT-01`: `_definition()` Missed 13 of 49 Numbered Book Definitions

- **Question:** `"What is machine learning?"`
- **Expected Answer:** Definition 1.1.1 (`"Machine learning is the field of computer science concerned with algorithms that improve their performance on a task by learning from data..."`, p. 5).
- **Baseline Actual:** HTTP `503` (`"This question requires a configured Gemini provider."`) even though `0ad5b52fa4b2:chunk:text:1-1-defining-machine-learning:01` was retrieved at **rank 1**.
- **Root Cause:** Every text chunk's `searchable_text` begins with `"Chapter: ... | Section: ...\n"` separated from the first body paragraph by a **single newline `\n`**, not `\n\n`. `app/reasoning/answer_generator.py:154` split by `"\n\n"`, fusing the metadata header onto the first paragraph so `^Definition ` failed on all **13** numbered definitions appearing at the start of a chunk (including Machine learning, Linear regression, Regularisation, Cross-entropy loss, k-fold cross-validation, k-nearest neighbours, Naïve Bayes, Decision tree, Activation function, Clustering, and Algorithmic bias).
- **Fix Applied:** Stripped the leading `"Chapter: ... | Section: ...\n"` line in `AnswerService._definition()` before paragraph splitting. Verified by automated test that all **49 / 49** numbered definitions now match.
- **After Fix (HTTP 200):** Exact Definition 1.1.1 with `[1.1 Defining Machine Learning, p. 5]`. (PASS)

### Failure 6 — `DEV-TBL-04` & `DEV-TBL-05`: Table Lookup Missed Morphological Verb and Unit-Annotated Headers

- **Questions:**
  - `DEV-TBL-04`: `"In Table 7.2.1, what does gradient boosting mainly reduce?"` (Expected: `bias`, p. 35)
  - `DEV-TBL-05`: `"In Table 1.2.1, what is the price of House 3?"` (Expected: `190`, p. 6)
- **Baseline Actual:** Both returned HTTP `503` despite retrieving their exact gold tables at **rank 1**.
- **Root Causes:**
  1. `keyword_search.ALIASES` did not normalize `"reduces"` to `"reduce"`, so header `"Mainly reduces"` did not subset-match `"mainly reduce"`.
  2. `table_reasoner._label_terms("Price ($1000)")` retained `"1000"` as a required token, preventing `"price"` from matching `"Price ($1000)"`.
  3. **Mid-fix regression caught by unit tests:** Stripping parenthetical units initially caused purely numeric row keys (`"5"` in `Table 1.2.1`) to collide with `"5 years old"` in `"House-price model: 70 m², 5 years old. Price?"`! Fixed immediately in `table_reasoner._row_matches()` by requiring the key column header adjacent to bare numeric row IDs (e.g., `"house 3"`).
- **After Fix (HTTP 200):**
  - `DEV-TBL-04`: `"Gradient boosting — Mainly reduces: Bias."` `[Table 7.2.1, p. 35]` (PASS)
  - `DEV-TBL-05`: `"3 — Price ($1000): 190."` `[Table 1.2.1, p. 6]` (PASS)
  - Zero regression on house-price calculation tests.

---

## 3. Weak Relevance Gate Causing HTTP-503 Instead of Clean Abstention (4 Dev Failures Fixed)

### Failure 7 — `DEV-UNS-02`, `DEV-UNS-03`, `DEV-UNS-04`, `DEV-UNS-06`

- **Questions:**
  - `DEV-UNS-02`: `"What is the AdamW decoupled weight decay update equation?"`
  - `DEV-UNS-03`: `"How many parameters does GPT-3 have?"`
  - `DEV-UNS-04`: `"What is the exact Bellman equation for Q-learning?"`
  - `DEV-UNS-06`: `"What is the capital city of France?"`
- **Baseline Actual:** All 4 returned HTTP `503` instead of HTTP `200` abstention.
- **Root Cause:** `app/reasoning/answer_generator.py:134-146` (`_plausibly_relevant`) checked only raw chunk lexical overlap (`required = 1` for short queries, `2` for longer queries). Thus `"city"` in `"What is the capital city of France?"` matched `"city blocks"` in Manhattan distance (`max_cos = 0.395`), while generic words `"parameters"`, `"weight"`, and `"equation"` triggered false relevance for `GPT-3`, `AdamW`, and `Bellman` even though none of those named entities appear anywhere in the 48-page book.
- **Fix Applied:** Exposed `max_semantic_score` and `corpus_vocab` on `HybridRetriever` (zero extra compute) and added two domain-general checks in `_plausibly_relevant`:
  1. Reject low dense similarity + weak overlap (`max_semantic_score < 0.50` and `best_overlap < 2`).
  2. Reject queries with out-of-corpus named/technical entities (mid-sentence proper nouns, mixed-case identifiers, or acronyms absent from the entire 2,799-term book vocabulary) when top-chunk lexical coverage is weak (`best_overlap / len(query) <= 0.60`).
- **After Fix (HTTP 200):** All 6/6 dev unsupported questions and all 4/4 frozen held-out unsupported questions cleanly abstain (`"I don't know. The answer is not available in the provided book."`, `sources: []`), with **0.00% false abstentions** across all 40 supported questions (24 dev + 16 held-out).

---

## 4. Subtle Math Audit Defect Found & Fixed

- **Audit Finding:** `app/reasoning/math_engine.py` `variance` handler computed `mean((x_i - mean_value)^2)` without verifying that a user-supplied `mean_value` matched `mean(value_i)` (e.g., `value_i=[2,4,6], mean_value=100` returned `9218.67`).
- **Fix Applied:** Added consistency validation in `_inputs_for` (mirroring `accuracy`, `f1`, `rmse`, and `r-squared`) rejecting `mean_value` conflicting with `mean(value_i)` beyond tolerance `max(1e-6, 1% relative)`.

---

## 5. Remaining Failures (Honest Unresolved Items)

### Remaining Dev Provider-Blocked Questions (2 / 30 — Legitimate LLM Synthesis)
1. **`DEV-TXT-05`** (`"What is one-hot encoding?"`) — Inline bold glossary explanation in Section 1.2 (not a numbered `Definition X.Y.Z`); gold chunk retrieved at rank 2; legitimately awaits configured Gemini synthesis (`HTTP 503`).
2. **`DEV-TXT-06`** (`"Why does random search usually beat grid search for the same budget?"`) — Open-ended explanatory `"Why"` question; gold chunk retrieved at rank 1; legitimately awaits configured Gemini synthesis (`HTTP 503`).

### Remaining Frozen Held-Out Provider-Blocked Questions (2 / 20 — Untouched per Frozen Split Protocol)
1. **`HO-TXT-04`** (`"Why can a single perceptron not solve the XOR problem?"`) — Open-ended prose explanation; gold chunk retrieved at rank 1; legitimately awaits Gemini synthesis (`HTTP 503`).
2. **`HO-TBL-03`** (`"In Table 7.3.1, what settings are tuned for the Radial basis function kernel?"`) — Gold `Table 7.3.1` retrieved at rank 1; deterministic table lookup missed `"Settings to tune"` because `"tuned"` is not aliased to `"tune"`, deferring cleanly to Gemini synthesis (`HTTP 503`). Kept unfixed because held-out is frozen.

---

## 6. Phase 05.1 Video-Observed & Frozen Synthesis Failures (All 3 Fixed)

1. **Video Failure A (`"What is ML?"`):** Previously returned `"I don't know..."` because the book spells out `"machine learning"` (37×) and never uses `"ML"` (0×). Fixed via book-verified abbreviation expansion in `app/retrieval/query_understanding.py` -> now returns `Definition 1.1.1 — Machine learning` `[1.1 Defining Machine Learning, p. 5]`.
2. **Video Failure B (`"Talk about the book."`):** Previously returned `"I don't know..."` because `keyword_search.STOP` stripped `"about"` and `"book"`, leaving `{"talk"}` (`0` overlap). Fixed via `book_overview` / `chapter_summary` intent routing retrieving actual `Preface` (`p. 2`), `Cover` (`p. 1`), and `Chapter Summary` chunks directly from the verified corpus.
3. **Frozen Synthesis Failure (`P05-SYN-01`):** Previously falsely abstained (`HTTP 200`, `"I don't know..."`) because `LABEL` matched only singular `"Section"` (missing `"Sections 5.1 and 5.2"`) and `corpus_vocab` excluded stopwords so capitalized `"Sections"` was flagged as an unseen proper noun. Fixed via plural/paired `LABEL` matching and full-token `corpus_vocab` -> `0/2` false abstentions. See [docs/NATURAL_LANGUAGE_AUDIT.md](NATURAL_LANGUAGE_AUDIT.md).
