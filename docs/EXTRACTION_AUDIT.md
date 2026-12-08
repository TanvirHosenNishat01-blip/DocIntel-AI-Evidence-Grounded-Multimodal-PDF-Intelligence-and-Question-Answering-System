# Independent Extraction Audit (Phase 02)

Independent audit of the Phase 01 extraction snapshot (`data/processed/phase01/7a4021f0172eb239/manifest.json`) performed directly against the 48-page reference PDF (`data/raw/Machine_Learning_Essentials.pdf`) on 8 December 2026.

## 1. Baseline & Artifact Integrity Verification

| Check | Reported (Phase 01) | Independently Verified (Phase 02) | Status |
| --- | --- | --- | --- |
| Git starting checkpoint | `ea59e86b61553f37739424d1b078d46702e141c1` on `main` | `ea59e86b61553f37739424d1b078d46702e141c1` on `main`, clean working tree | Verified |
| Reference book SHA-256 | `0ad5b52fa4b2788ce6e1d288882eab3b000ba5b307be7e7d0881de3834ab954e` | `0AD5B52FA4B2788CE6E1D288882EAB3B000BA5B307BE7E7D0881DE3834AB954E` (48 pages) | Verified |
| Task PDF SHA-256 | Ignored / excluded from ingestion | `B43A38FB182BB211354C0FB972DE816E494524550DD426D6C74CEB325505DD04` (4 pages) | Verified |
| Python environment & dependencies | CPython 3.13.15, clean deps | CPython 3.13.15, `pip check`: `No broken requirements found.` | Verified |
| Manifest file hashes | 70 hashed artifacts | 70 / 70 files present, 0 missing, 0 SHA-256 mismatches | Verified |
| Pydantic record validation | 416 unique records | 416 unique records validated via `app.schemas.RECORDS.validate_json` | Verified |
| Record counts by type | 354 text, 15 tables, 18 figures, 29 formulas | 354 text (68 headings, 177 paragraphs, 49 definitions, 4 key ideas, 9 chapter summaries, 35 exercises, 10 worked examples, 1 callout, 1 checklist), 15 tables (71 data rows), 18 figures, 29 formulas | Verified |
| Figure PNG crops | 18 PNGs at 250 DPI | 18 / 18 readable PNGs matching recorded `(width, height)` and manifest hashes | Verified |
| Existing automated tests | 13 passed | 12/12 `tests/test_pdf_extraction.py` passed + 1/1 `tests/test_environment.py` passed (13/13 total) | Verified |

## 2. Independent Table Audit (All 15 Tables)

Every table header, row, column, multiline cell, axis group, and caption was inspected directly against the rendered original PDF pages.

| Table | PDF Page | Printed Page | Shape (Rows × Cols) | Semantic / Numeric Errors | Discretionary Wraps Normalized | Audit Status | Key Verification Notes |
| --- | ---: | ---: | --- | ---: | ---: | --- | --- |
| Table 1.2.1 | 6 | 2 | 5 × 6 | 0 | 0 | `verified` | All 5 housing examples, numeric values, and `Area (m²)` superscript match verbatim. |
| Table 1.3.1 | 7 | 3 | 4 × 4 | 0 | 3 | `verified_with_normalization` | Normalized `ac-\ntions`, `rep-\nresentations`, `con-\ntrastive`; preserved compound `long-term`. |
| Table 2.3.1 | 13 | 9 | 5 × 4 | 0 | 0 | `verified` | All 5 optimisation methods and properties match verbatim. |
| **Table 3.5.1** | **18** | **14** | **5 × 4** | **0** | **0** | **`verified`** | **Special check:** Row `Sets weights exactly to zero` accurately maps `Ordinary least squares = no`, `Ridge = no`, `Lasso = yes`. Blank top-left header stub preserved. |
| Table 4.4.1 | 22 | 18 | 6 × 3 | 0 | 1 | `verified_with_normalization` | Normalized `exam-\nples` -> `examples`; all 6 generative vs discriminative rows accurate. |
| Table 5.3.1 | 25 | 21 | 2 × 3 | 0 | 0 | `verified` | Binary confusion matrix preserves rotated `row_group = Actual`, spanning `column_group = Predicted`, and all four TP/FN/FP/TN cells. |
| Table 5.3.2 | 26 | 22 | 5 × 3 | 0 | 0 | `verified` | All 5 classification metric expressions (`(TP + TN) / all`, `TP / (TP + FP)`, `TP / (TP + FN)`, `TN / (TN + FP)`, `harmonic mean of precision and recall`) match verbatim. |
| Table 5.5.1 | 28 | 24 | 3 × 4 | 0 | 1 | `verified_with_normalization` | Normalized `augmenta-\ntion` -> `augmentation`; High/High, Low/High, Low/Low-and-close diagnoses accurate. |
| Table 6.1.1 | 30 | 26 | 4 × 3 | 0 | 1 | `verified_with_normalization` | Normalized `im-\nage` -> `image`; all 4 distance measures accurate. |
| Table 6.2.1 | 31 | 27 | 6 × 3 | 0 | 0 | `verified` | All 6 k-NN vs Naïve Bayes comparison rows (`Needs feature scaling`: `yes` vs `no`, etc.) match verbatim. |
| Table 7.2.1 | 35 | 31 | 5 × 3 | 0 | 0 | `verified` | All 5 Bagging / random forest vs Gradient boosting rows match verbatim. |
| Table 7.3.1 | 36 | 32 | 3 × 3 | 0 | 2 | `verified_with_normalization` | Normalized `inter-\nactions` -> `interactions` and `Radial basis func-\ntion` -> `Radial basis function`. |
| Table 8.2.1 | 40 | 36 | 5 × 3 | 0 | 0 | `verified` | All 5 activation functions and ranges (including Unicode minus in `−1 to 1`) match verbatim. |
| Table 9.3.1 | 46 | 42 | 5 × 4 | 0 | 4 | `verified_with_normalization` | Normalized `exam-\nple`, `probabili-\nties`, `compo-\nnents`, `bottle-\nneck`; preserved `assign–update`, `expectation–maximisation`, `eigen-decomposition`. |
| **Table A.1.1** | **47** | **43** | **8 × 5** | **0** | **4** | **`verified_with_normalization`** | **Special check:** Exactly two algorithms (`k-nearest neighbours` and `Kernel SVM`) have `Scales to big data = slow`; the other six have `yes`. Normalized `Interpret-\nability`, `re-\ngression`, `neigh-\nbours`, `fea-\nture`; preserved compound `high-dimensional`. |

### Reproducible Table Normalization Mechanism

Phase 01 faithfully preserved raw visual line wraps in table cells (e.g., `k-nearest neigh-\nbours`, `Interpret-\nability`, `Radial basis func-\ntion`). While faithful to PDF layout, raw hyphen-split words degrade lexical retrieval (BM25) and keyword matching in Phase 03.

Phase 02 resolves this **without mutating Phase 01 raw table JSON or Markdown**:

- All 16 documented discretionary line-wrap normalizations across 8 tables are recorded explicitly in [`data/verified/audit_corrections.json`](../data/verified/audit_corrections.json).
- `app.ingestion.multimodal_assets.normalize_table_content()` applies these deterministic normalizations when constructing searchable table chunks and linked row slices, while preserving the original Phase 01 `raw_table` verbatim inside chunk metadata.
- Genuine compound hyphens (`long-term`, `high-dimensional`, `k-nearest`, `eigen-decomposition`, `expectation–maximisation`) are explicitly preserved.

## 3. Text & Structural Audit Observations

- **Multi-page continuations (9 Phase 01 records):** Verified intact across PDF pages `[6, 7]`, `[26, 27]`, `[30, 31]`, `[31, 32]` (Chapter 6 summary), `[33, 34]`, `[34, 35]` (Definition 7.2.1), `[35, 36]`, `[44, 45]`, and `[47, 48]` (A.2 Project Checklist).
- **Prose discretionary hyphenation:** Audited across all 354 text records; only one genuine compound modifier (`gradient-descent`) remains hyphenated across line breaks.
- **Navigation furniture (`Contents`, PDF pages 3–4):** The 11 `Contents` text records contain dot-leaders (`...`) and printed page numbers (which are offset by 4 from physical PDF page numbers). These remain intact in Phase 01 `records.json` and are explicitly excluded from the Phase 02 searchable retrieval corpus (`excluded_records`) to prevent lexical noise and page-number confusion.
- **Unresolved source-PDF issues:** Figure 3.4.1 on PDF page 18 contains an upstream typography overlap (`sweet spot` colliding with `Expected test error`). See [FIGURE_ANALYSIS.md](FIGURE_ANALYSIS.md).
