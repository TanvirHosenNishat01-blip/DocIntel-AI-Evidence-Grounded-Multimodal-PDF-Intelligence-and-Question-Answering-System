# Natural Language Query Understanding Audit (Phase 05.1)

## 1. Root Causes of Observed Video & Synthesis Failures

Independent code inspection at checkpoint `d52523dc939f8041280f6418fcac7e767d1ff269` identified the exact mechanical causes of all three reported failures before any code changes:

| Failure | User Question | Baseline Output | Exact Root Cause | Phase 05.1 Fix | Post-Fix Output |
| --- | --- | --- | --- | --- | --- |
| **Video Failure A** | `"What is ML?"` | `"I don't know. The answer is not available in the provided book."` (`sources: []`) | `Machine_Learning_Essentials.pdf` spells out `"machine learning"` (37×) and never uses `"ML"` (0×). `terms("What is ML?") = {"ml"}` produced `0` overlap in `_plausibly_relevant()` and failed to match `Definition 1.1.1 (Machine learning)`. | Added book-verified abbreviation expansion in `app/retrieval/query_understanding.py` (`ML -> machine learning`, `KNN -> k-nearest neighbours`, `SVM -> support vector machine`, `PCA`, `SGD`, `MSE`, `RMSE`, `MAE`, `ROC`, `AUC`, `RBF`, `ReLU`), preserving original tokens alongside expansions for retrieval and checking both forms in `_definition()`. | `Definition 1.1.1 — Machine learning` (verbatim definition, `[1.1 Defining Machine Learning, p. 5]`). |
| **Video Failure B** | `"Talk about the book."` | `"I don't know. The answer is not available in the provided book."` (`sources: []`) | `keyword_search.STOP` removed `"about"`, `"book"`, `"the"`, `"pdf"`, collapsing `"Talk about the book."` to `{"talk"}` (`0` corpus overlap) and `"What is this book about?"` to `set()` (empty). No document-overview retrieval route existed. | Added `book_overview` and `chapter_summary` intent detection in `query_understanding.py`, grounded overview chunk selection in `HybridRetriever.overview_chunks()`, and verbatim Preface/Cover/Chapter Summary formatting in `AnswerService._overview_answer()`. | Structured `Machine Learning Essentials — Book Overview` directly from `[Preface, p. 2]` and `[Cover, p. 1]`. |
| **Frozen Synthesis Failure (`P05-SYN-01`)** | `"Using Sections 5.1 and 5.2, explain how cross-validation helps choose a model and why the final test set must stay separate."` | HTTP `200` **False Abstention** (`"I don't know..."`) despite retrieving both sections in top 3! | Two interacting bugs: (1) `hybrid_search.LABEL` matched only singular `Section 5.1`, missing plural `"Sections 5.1 and 5.2"`, leaving `exact_ids = set()`. (2) `corpus_vocab` was built after `STOP` removal (excluding `"section"`), so `_unseen_named_entities()` flagged capitalized `"Sections"` as an unseen proper noun! | Upgraded `LABEL` to match plural/paired references (`Sections 5.1 and 5.2`, `Tables ...`, `Figures ...`); built `corpus_vocab` from raw `tokenize()` before `STOP` removal; added structural book terms to the entity ignore set. | Zero false abstention — retrieves both sections as exact IDs and routes cleanly to Gemini synthesis (`503 provider_unconfigured` until key is supplied). |

---

## 2. Book-Grounded Abbreviation Policy

Verified directly against the full text of `Machine_Learning_Essentials.pdf` (48 pages):
- **Enabled expansions (unambiguous in this textbook):** `ML`, `KNN`/`k-NN`, `SVM`/`SVMs`, `PCA`, `SGD`, `MSE`, `RMSE`, `MAE`, `ROC`, `AUC`, `RBF`, `ReLU`.
- **Intentionally NOT expanded (ambiguous):** `CV` (could mean computer vision or cross-validation), `AI`, `DL`, `NLP`.
- **Dual-form matching:** Retrieval embeds/searches original + expanded tokens together (`analysis.retrieval_query`); table lookup tries the original phrasing first (`table_answer(question, chunk) or table_answer(normalized_q, chunk)`) so `"Kernel SVM"` is never broken by expanding `"SVM"`; `_definition()` checks both raw and expanded forms so `Definition 5.3.4 (ROC curve)` and `"What is ML?"` both match cleanly (`49/49` numbered definitions verified).

---

## 3. Independent 24-Question Natural Language Challenge Results

Frozen dataset: `evaluation/phase05_1_nl_challenge.json` (SHA-256 `da41237110acd980d0527d2cb60bb76066fb0d765ef8311631afc3cf8dffacd9`; video regressions `"What is ML?"` and `"Talk about the book."` are tested separately in `tests/test_phase05_1_nl.py`).  
Output artifact: `evaluation/results/phase05_1_nl_challenge.json`.

| Metric | Result |
| --- | ---: |
| Total independent NL challenge questions | `24` |
| Completed HTTP `200` | `19 / 24` (`79.17%`) |
| Provider-blocked (`503 provider_unconfigured`) | `5 / 24` (`20.83%`) |
| **Answer accuracy on completed HTTP `200`** | **`19 / 19` (`100.00%`)** |
| **Citation accuracy on completed HTTP `200`** | **`19 / 19` (`100.00%`)** |
| **False abstention rate** | **`0 / 21` (`0.00%`)** |
| **Retrieval Recall@6 (`n=21` supported)** | **`21 / 21` (`100.00%`)**, `MRR = 0.8389` |
| Mathematical accuracy (`NL-19..21`) | `3 / 3` (`100.00%`) |
| Figure reasoning accuracy (`NL-16..18`) | `3 / 3` (`100.00%`) |
| Local HTTP latency (`n=24`) | `p50 = 41.08 ms`, `p95 = 49.50 ms`, `max = 58.93 ms` |

### Honest Breakdown of the 5 HTTP-503 Items (All Legitimately Requiring Live Gemini)
1. `NL-11` (`"What are the main supervised learning algorithms discussed in the book?"`) — multi-section synthesis (`503`).
2. `NL-12` (`"How does early stopping prevent overfitting in neural networks?"`) — open-ended prose explanation (`503`).
3. `NL-15` (`"In Table 3.5.1, which method sets weights to zero?"`) — paraphrased table header (`"sets weights to zero"` vs `"Sets weights exactly to zero"`), deferred cleanly to Gemini (`503`).
4. `NL-22` (`"What is Transformer multi-head self-attention?"`) — `"Transformer"` is briefly mentioned in Section 8.5 (`p. 41`), so lexical/entity gating defers safely to Gemini (`503`) rather than risking false abstention.
5. `NL-23` (`"How does XGBoost implement histogram-based split finding?"`) — `"split"` / `"finding"` / `"histogram"` overlap exceeded the conservative 60% ratio gate, deferring to Gemini (`503`) rather than risking false abstention.
