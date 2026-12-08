# DocIntel AI — Semantic Grounding and Hallucination Audit (Phase 04)

## 1. Audit Scope and Transparency Boundary

This audit independently examined:
1. **Deterministic local routes** (definitions, tables, figures, decision tree, calculations, relevance gating) under live HTTP execution.
2. **Backend citation construction** (`app/reasoning/grounding.py:answer_from`, `chunk.all_citations()`).
3. **LLM response validation boundary** (`app/reasoning/grounding.py:validated_support`) using adversarial mocked drafts (unit boundary tests — explicitly **not** live Gemini accuracy).

> **Important limitation:** Because `GEMINI_API_KEY` and `GEMINI_MODEL` are unavailable on this host, **live Gemini hallucination rate on prose synthesis questions has not been measured yet** and remains **BLOCKED**.

---

## 2. Structural Grounding Safeguards Verified

| Safeguard | Implementation | Audit Verdict |
| --- | --- | --- |
| Single knowledge source | Phase 02 corpus indexes only `Machine_Learning_Essentials.pdf` (verified by automated leakage test; zero task PDF or benchmark text). | **PASS** |
| Backend-owned citations | Public `sources` are generated solely from `chunk.all_citations()` on verified evidence chunks; LLM never emits page numbers or source objects. | **PASS** |
| Exact verbatim quote check | `validated_support()` requires every quote to be >= 10 chars and a contiguous substring of the cited chunk's `_compact(searchable_text)`. | **PASS** |
| Numeric hallucination check | `validated_support()` rejects any number/percentage/k-value in `draft.answer` not present in the cited quotes (`GroundingError -> HTTP 502`). | **PASS** |
| Figure visual-ambiguity preservation | `Figure 3.4.1` explicitly reports the source PDF's overlapping `sweet spot` / `Expected test error` text and refuses to fabricate coordinates. | **PASS** |
| Calculation binding integrity | `_planned_calculation()` requires every LLM-bound numeric value to appear verbatim in the user question; Python executes the allowlisted formula. | **PASS** |

---

## 3. Weaknesses Discovered and Fixed in Phase 04

### A. Tacked-On Hallucinated Sentence Vulnerability (`grounding.py`)
- **Finding:** Phase 03 `validated_support()` enforced only an aggregate answer-wide lexical overlap floor (`>= 0.35`). A hallucinating LLM could copy one verbatim 20-word quote and append an entirely fabricated 8-word non-numeric sentence (`"Bengio originally proposed this taxonomy at a Montreal symposium."`) while maintaining ~70% aggregate overlap and passing validation.
- **Fix Applied:** Added lightweight **sentence-level claim verification** in `app/reasoning/grounding.py:validated_support()`: every substantive sentence (`>= 5` non-stopword terms) in `draft.answer` must share at least `20%` lexical overlap with the cited quotes, or `GroundingError` (`HTTP 502`) is raised. Verified in `tests/test_phase04_evaluation.py::test_sentence_level_hallucination_rejection`.

### B. Weak Out-of-Scope Abstention Gate (`answer_generator.py`)
- **Finding:** On the baseline dev split, 4 of 6 unsupported questions (`DEV-UNS-02` AdamW, `DEV-UNS-03` GPT-3, `DEV-UNS-04` Bellman equation, `DEV-UNS-06` capital city of France) bypassed local abstention because a single generic/incidental word (`"city"`, `"parameters"`, `"weight"`, `"equation"`) matched an unrelated chunk.
- **Fix Applied:** Added corpus-vocabulary named-entity checking (`_unseen_named_entities`) plus dense semantic floor (`max_semantic_score < 0.50` when overlap `< 2`) inside `_plausibly_relevant()`.
- **Measured Result:**
  - **Dev unsupported abstention:** `2/6 (33.3%)` -> **`6/6 (100.0%)`**
  - **Frozen held-out unsupported abstention:** **`4/4 (100.0%)`**
  - **False abstention rate across all 40 supported questions (24 dev + 16 held-out):** **`0/40 (0.00%)`**
  - **Unsupported claim rate on completed HTTP 200 responses:** **`0/28` (dev)** and **`0/18` (held-out)** (`0.00%`).

---

## 4. Residual Hallucination Risks (Honest Assessment)

1. **Paraphrase-level semantic drift under live LLM synthesis:** Lexical sentence overlap (`>= 20%`) catches wholly unrelated tacked-on sentences and numeric fabrication, but cannot by itself detect subtle **polarity inversion** (e.g., swapping `"increases"` and `"decreases"` using words that appear in the quote) or **entity swapping** between two methods mentioned in the same quote. Mitigated by deterministic local handlers for tables, definitions, figures, and math, plus strict prompt instructions, but must still be verified on live Gemini output.
2. **All-lowercase out-of-book questions sharing common book vocabulary:** A purely lowercase out-of-book question with no unseen capitalized entities and moderate dense similarity (e.g., `"what is the dropout rate recommended in this book?"` where `"dropout"` is lowercase) will still pass `_plausibly_relevant` and rely on Gemini returning `status="insufficient"`.
3. **False-premise questions with mixed in-book terms:** Complex false-premise queries (e.g., `"Why does Table 3.5.1 say Ridge sets weights to zero?"`) rely on deterministic table rows when matched, or Gemini's `"Correct false premises from the evidence"` instruction when synthesized.
