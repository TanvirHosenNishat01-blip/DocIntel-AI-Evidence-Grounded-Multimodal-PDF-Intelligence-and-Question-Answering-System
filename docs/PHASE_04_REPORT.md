# Phase 04 Executive Report — Independent AI Quality Audit, Evaluation & Optimization

**Date:** 2026-12-08  
**Branch:** `main`  
**Starting Checkpoint:** `1da5e3dcfbb58755902990dcd9cccf25ba05a80a` (Phase 03)  
**Host:** Windows 11, CPython `3.13.15` AMD64  

---

## 1. Independent Baseline Verification

Before any modification to `app/`, we independently audited the Phase 03 checkpoint:
- **Git & PDF Integrity:** Clean working tree at `1da5e3dcfbb58755902990dcd9cccf25ba05a80a`. Both original PDFs were read completely and SHA-256 verified unchanged (`Machine_Learning_Essentials.pdf`: `0AD5B52FA4B2788CE6E1D288882EAB3B000BA5B307BE7E7D0881DE3834AB954E`; `NidusLab_AI_Software_Engineer_Intern_Task.pdf`: `B43A38FB182BB211354C0FB972DE816E494524550DD426D6C74CEB325505DD04`).
- **Environment & Artifacts:** `pip check` clean (`No broken requirements found.`). Phase 01 (416 records, 15 tables, 18 crops, 29 formulas), Phase 02 (176 chunks, 163 edges, 129 labels), and Phase 03 vector index (`flat-ip-f32-v1`, `numpy`, 157 × 384 normalized float32 vectors, max `473 <= 512` tokens) all verified byte-for-byte.
- **Baseline Tests & Diagnostics:** `pytest` passed `73 passed, 1 skipped` (native FAISS blocked by Windows Application Control). Baseline live HTTP diagnostics passed `10/11` locally and returned expected `503` on `text-synthesis`.
- **Code Integrity Audit:** Confirmed zero hard-coded evaluation answers, zero external knowledge leakage, and deterministic backend-owned citations.

---

## 2. Live Gemini Verification Status — `BLOCKED`

- Checked local environment variables and repo `.env` both inside and outside sandbox: `GEMINI_API_KEY`, `GOOGLE_API_KEY`, and `GEMINI_MODEL` are all unset.
- Ran `.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase03_diagnostics --probe-gemini` -> exited with code `1` and `{"provider_probe": "provider_unconfigured"}`.
- **Verdict:** Live Gemini synthesis, live LLM grounding behavior, and live provider latency remain **BLOCKED (`provider_unconfigured`)**. No credentials were fabricated, logged, or exposed; mocked provider boundary tests are explicitly separated from live LLM accuracy.

---

## 3. Benchmark Design & Scientific Evaluation Protocol

Created a 50-question source-verified benchmark frozen by SHA-256 (`evaluation/scoring_spec.json`) before any code change:
- **Development Split (`evaluation/dev_questions.json`, `n=30`, 6/category):** SHA-256 `c892526ae3f689ec7c8ad407167e4648dc0085349cb4e88851c8b16d3b8c0647`. Contains the 4 official NidusLab task examples.
- **Frozen Held-Out Split (`evaluation/heldout_questions.json`, `n=20`, 4/category):** SHA-256 `9336870a8993108340aff259a828d3c00070006bb379cd371ff7f273da2edc59`. Kept strictly untouched during all dev analysis and optimization, and executed **once** after code freeze.
- **Reproducible Evaluation CLI (`evaluation/evaluate.py`):** Supports `--mode retrieval | ablation | tune | api | compare | probe-gemini` and `--split dev | heldout | all`.

---

## 4. Key Quantitative Results

### A. Retrieval Ablation & Tuning (`docs/RETRIEVAL_EVALUATION.md`)
- 5-strategy ablation on dev (`n=24`): `dense_only` (`R@6=0.625, MRR=0.529`) < `bm25_only` (`R@6=0.958, MRR=0.568`) < `hybrid_rrf` (`R@6=0.750, MRR=0.597`) < `hybrid_exact_label` (`R@6=0.958, MRR=0.816`) < `hybrid_full_parent` (**`R@1=0.833, R@3=0.917, R@6=1.000, MRR=0.889`**).
- 7-config dev tuning sweep confirmed Phase 03 defaults (`15/15`, `RRF=60`, `top_k=6`, `related[:1]`) are already optimal without inflating prompt context.
- Frozen held-out retrieval (`n=16`): **`R@1=0.875, R@3=1.000, R@6=1.000, MRR=0.9375`**.

### B. End-to-End Live HTTP `POST /ask` Improvement (Dev -> Frozen Held-Out)
- **Baseline Dev (`n=30`):** `21/30` HTTP 200 (`9` 503s), **`17/30` (56.67%) overall**, **`17/21` (80.95%) on completed** — uncovering 4 genuine HTTP-200 wrong answers (`DEV-FIG-03`, `DEV-FIG-04`, `DEV-CAL-03`, `DEV-CAL-04`) plus structural bugs in `_definition()` (missed 13/49 definitions), `table_reasoner.py` (unit headers + verb morphology), and `_plausibly_relevant()` (false routing on `"city"` in `"capital city of France"` and out-of-book named entities).
- **Improved Dev (`n=30`):** `28/30` HTTP 200 (`2` legitimate prose-synthesis 503s: `DEV-TXT-05`, `DEV-TXT-06`), **`28/30` (93.33%) overall**, **`28/28` (100.00%) on completed**, **`28/28` (100.00%) citations**, `0/24` false abstentions, `p50 = 49.41 ms`.
- **Frozen Held-Out (`n=20`, evaluated once after freeze):** `18/20` HTTP 200 (`2` 503s: `HO-TXT-04`, `HO-TBL-03`), **`18/20` (90.00%) overall**, **`18/18` (100.00%) on completed**, **`18/18` (100.00%) citations**, **`4/4` math**, **`2/2` decision tree**, **`4/4` abstention**, `0/16` false abstentions, `p50 = 79.08 ms`.

---

## 5. Summary of Principled Code Improvements

1. `app/reasoning/answer_generator.py`: Fixed `_definition()` header-line stripping (36/49 -> **49/49** numbered definitions matchable); strengthened `_plausibly_relevant()` with dense semantic floor + corpus-vocabulary unseen-entity gate (`0%` false abstention).
2. `app/reasoning/figure_reasoner.py`: Added operator-aware threshold parsing to `DEBT` and contraction negation to `GUARANTOR`.
3. `app/reasoning/math_engine.py`: Added plural/equality connectors (`are`, `equals`, `equal to`) and `sigmoid of/at/for z` parsing; added `variance` `mean_value` consistency validation.
4. `app/reasoning/table_reasoner.py` & `app/retrieval/keyword_search.py`: Stripped parenthetical unit suffixes from header matching while requiring key-header binding on purely numeric row IDs (preventing `"5 years old"` collision); added general verb aliases (`reduces/needs/requires/handles`).
5. `app/reasoning/grounding.py`: Added lightweight sentence-level claim verification and expanded prompt-injection patterns.
6. `app/retrieval/vector_store.py` & `app/retrieval/hybrid_search.py`: Added `search_scored()`, `max_semantic_score`, and precomputed `corpus_vocab` with zero extra embedding overhead.

---

## 6. Verification & Deliverable Status

- **Automated Test Suite:** `139 passed, 1 skipped` (`66` new independent audit tests in `tests/test_phase04_evaluation.py`).
- **Submission Readiness:** **Conditional / Partially Verified.** All deterministic local retrieval, multimodal table/figure/decision-tree, mathematical, grounding-boundary, and security requirements are independently verified at high accuracy. **Live Gemini synthesis verification remains a mandatory prerequisite before final submission** once authorized credentials (`GEMINI_API_KEY`, `GEMINI_MODEL`) are available.
