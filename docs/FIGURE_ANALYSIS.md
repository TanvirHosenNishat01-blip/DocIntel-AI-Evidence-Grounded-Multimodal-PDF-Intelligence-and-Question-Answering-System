# Multimodal Visual Analysis of All 18 Figures (Phase 02)

All 18 figures in `Machine_Learning_Essentials.pdf` were **independently and directly visually inspected** using both their 250 DPI PNG crops (`data/figures/phase01/7a4021f0172eb239/figure-*.png`) and their full original PDF pages. Figure 3.4.1 was additionally inspected at 500 DPI alongside raw PDF glyph-span bounding boxes.

The complete, Pydantic-validated, searchable figure descriptions are committed locally at [`data/verified/figure_descriptions.json`](../data/verified/figure_descriptions.json) (and the structured decision tree at [`data/verified/decision_trees.json`](../data/verified/decision_trees.json)) so the downstream application operates offline with **zero runtime vision-model API dependency**.

## 1. Visual Verification Summary Table

| Figure | PDF Page | Printed Page | Section | Category | Crop SHA-256 (prefix) | Status | Key Visual-Only Findings |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| Figure 1.5.1 | 8 | 4 | 1.5 The Machine Learning Workflow | `workflow_diagram` | `12d773b851ec` | `visually_verified` | Inner loop returns `Tune hyper-parameters -> Train model`; dashed orange `new data` loop returns `Deploy & monitor -> Collect & clean data`. |
| Figure 2.2.1 | 12 | 8 | 2.2 Probability and Uncertainty | `probability_plot` | `2220e7ed441d` | `visually_verified` | Exact parameters `(μ=0, σ=1)`, `(μ=0, σ=2)`, `(μ=2, σ=0.7)` and bivariate correlation `ρ = 0.7` appear only inside the figure. |
| Figure 2.3.1 | 13 | 9 | 2.3 Optimisation | `optimisation_plot` | `8c28edd1381a` | `visually_verified` | Compares exact learning rates `η = 0.1` (smooth convergence) vs `η = 0.6` (zig-zagging across narrow `w₁` valley) toward red star minimum at `(0, 0)`. |
| Figure 3.2.1 | 16 | 12 | 3.2 Fitting by Least Squares | `regression_plot` | `db40c858f68b` | `visually_verified` | Legend contains explicit fitted equation `Fit: ŷ = 1.91x + 3.43` over 30 observations with vertical dotted residual segments. |
| Figure 3.3.1 | 17 | 13 | 3.3 Flexibility, Underfitting and Overfitting | `regression_plot` | `946dc581e5c0` | `visually_verified` | Compares exact polynomial degrees `Degree 1 (underfit)`, `Degree 3 (good fit)`, and `Degree 12 (overfit)` against dashed sine-like wave over `x ∈ [0, 1]`. |
| **Figure 3.4.1** | **18** | **14** | **3.4 The Bias–Variance Trade-off** | **`tradeoff_curve`** | `c4308a30fa96` | **`visually_verified_with_source_ambiguity`** | **Special check:** `Bias²` falls, `Variance` rises, `Irreducible noise` flat below 0.1, `Expected test error` U-shaped; source PDF has `sweet spot` overlapping `Expected test error`. |
| Figure 4.1.1 | 21 | 17 | 4.1 Logistic Regression | `classification_plot` | `e951e34ac8ce` | `visually_verified` | Left prints `Sigmoid σ(z) = 1/(1 + e⁻ᶻ)` with crosshairs at `(0, 0.5)`; right shows linear probability contours (`0.00` to `0.90` colorbar) and straight `P=0.5` black boundary. |
| Figure 5.2.1 | 25 | 21 | 5.2 Cross-Validation | `cross_validation_diagram` | `cdf4bc377dfe` | `visually_verified` | Five rounds (`Round 1`–`Round 5`) shifting orange validation fold diagonally; prints `Cross-validation score = average of the five scores`. |
| Figure 5.3.1 | 27 | 23 | 5.3 Measuring Classification Performance | `roc_curve` | `59bb2d1a8050` | `visually_verified` | Compares `Logistic regression (AUC=0.86)` vs `k-NN (k=15) (AUC=0.95)` vs `Random guess` diagonal; model names, `k=15`, and AUC values are visual-only. |
| Figure 5.5.1 | 27 | 23 | 5.5 Diagnosing Problems | `learning_curve` | `9585481a3350` | `visually_verified` | `Training loss` vs `Validation loss` over `Epoch` 0–100; dashed `early stop` vertical line around Epoch 75–77 where validation loss reaches minimum (~0.17) before rising. |
| Figure 6.1.1 | 29 | 25 | 6.1 k-Nearest Neighbours | `decision_boundary_plot` | `16594e9f1f5f` | `visually_verified` | Compares `k = 1` (jagged with isolated outlier islands), `k = 15` (smooth curved boundary — visual-only middle value), and `k = 75` (nearly linear oversmoothed cut). |
| **Figure 7.1.1** | **33** | **29** | **7.1 Decision Trees** | **`decision_tree`** | `ad2edccd8949` | **`visually_verified`** | **Special check:** All thresholds (`40k`, `0.45`), features (`Income`, `Has guarantor?`, `Debt ratio`), branches (`yes`/`no`), and leaves (`Approve`/`Reject`) are visual-only. |
| Figure 7.1.2 | 34 | 30 | 7.1 Decision Trees | `impurity_curve` | `8fad30150d71` | `visually_verified` | Plots `Entropy (bits)` (peak 1.0), `Gini ×2` (peak 1.0, explicitly scaled ×2), and `Misclassification` (linear tent, peak 0.5) over `Proportion of class 1, p`. |
| Figure 7.3.1 | 36 | 32 | 7.3 Support Vector Machines | `svm_plot` | `946e31c3a748` | `visually_verified` | Left shows linear SVM with dashed margin and exactly 3 circled support vectors (1 blue, 2 red); right shows `RBF kernel boundary` on two interleaved crescents. |
| Figure 8.1.1 | 39 | 35 | 8.1 From Neurons to Networks | `network_diagram` | `3f2479f88fca` | `visually_verified` | Fully connected `Input` (3) -> `Hidden 1` (4) -> `Hidden 2` (4) -> `Output` (2) feed-forward MLP; 36 weight arrows + 10 biases = 46 parameters. |
| Figure 8.2.1 | 39 | 35 | 8.2 Activation Functions | `activation_plot` | `4242e194b61d` | `visually_verified` | Compares `Sigmoid`, `tanh`, `ReLU`, and `Leaky ReLU` over `z ∈ [-4, 4]`; Leaky ReLU overlays ReLU for `z >= 0` and has small negative slope (~0.1) for `z < 0`. |
| Figure 9.1.1 | 43 | 39 | 9.1 Clustering | `clustering_plot` | `ea262e296062` | `visually_verified` | Three clusters (`After 1 iteration`, `After 2 iterations`, `After 10 iterations`) showing black X centroids migrating from poor initial placement to true cluster centers. |
| Figure 9.3.1 | 45 | 41 | 9.3 Dimensionality Reduction | `pca_plot` | `b16a1d50480f` | `visually_verified` | Left shows orthogonal `PC1` (long red) and `PC2` (short orange) arrows; right shows `Scree plot (8×8 digit images)` crossing dotted `0.90` line near Component 20–21. |

**Coverage:** 18 / 18 figures visually inspected (17 `visually_verified`, 1 `visually_verified_with_source_ambiguity`, 0 `unverified`).

## 2. Special Verification: Figure 7.1.1 — Loan Approval Decision Tree (PDF Page 33)

Direct visual inspection of `figure-7.1.1.png` and PDF page 33 confirmed the complete two-level binary tree structure:

```mermaid
flowchart TD
    R["Income above 40k?"] -->|no| L1["Has guarantor?"]
    R -->|yes| R1["Debt ratio above 0.45?"]
    L1 -->|yes| A1["Approve"]
    L1 -->|no| R2["Reject"]
    R1 -->|yes| R3["Reject"]
    R1 -->|no| A2["Approve"]
```

### Root-to-Leaf Rules & Deterministic Traversal Verification

Represented in [`data/verified/decision_trees.json`](../data/verified/decision_trees.json) (`tree_id: loan-approval-tree-7.1.1`) and verified via `app.ingestion.multimodal_assets.evaluate_decision_tree()`:

| Path ID | Root (`Income above 40k?`) | Level 2 Node | Level 2 Branch | Leaf Outcome |
| --- | --- | --- | --- | --- |
| `path_1_no_yes_approve` | `no` (`income <= 40k`) | `Has guarantor?` | `yes` | **Approve** |
| `path_2_no_no_reject` | `no` (`income <= 40k`) | `Has guarantor?` | `no` | **Reject** |
| `path_3_yes_yes_reject` | `yes` (`income > 40k`) | `Debt ratio above 0.45?` | `yes` (`> 0.45`) | **Reject** |
| `path_4_yes_no_approve` | `yes` (`income > 40k`) | `Debt ratio above 0.45?` | `no` (`<= 0.45`) | **Approve** |

Verified test inputs (automated in `tests/test_phase02_multimodal_chunking.py`):
- **Official task example:** `income_k > 40` (tested with `55` and `45`), `debt_ratio = 0.5` -> `yes` -> `yes` -> **Reject**.
- **Threshold boundaries:**
  - `income_k = 40.0` (`above 40k?` -> `no`, literal strict inequality `>`): with guarantor -> **Approve**; without guarantor -> **Reject**.
  - `income_k = 40.01`, `debt_ratio = 0.45` (`above 0.45?` -> `no`) -> **Approve**.
  - `income_k = 40.01`, `debt_ratio = 0.4501` (`above 0.45?` -> `yes`) -> **Reject**.
- **No invented branches:** Missing required branch attribute (`income_k = 60` without `debt_ratio`, or `income_k = 30` without `has_guarantor`) raises `KeyError`.
- **Documented limitations:** No currency symbol is printed on `40k`; exact boundary equality (`== 40k` or `== 0.45`) is not annotated separately in the figure, so literal strict inequality (`>`) is documented explicitly.

## 3. Special Verification: Figure 3.4.1 — Bias–Variance Trade-off (PDF Page 18)

Inspected at 250 DPI (`figure-3.4.1.png`), at 500 DPI high-resolution re-render, on full PDF page 18, and via PDF glyph-span coordinates:

- **Axes:** Horizontal axis `Model complexity →` (conceptual direction, no numeric ticks); vertical axis `Error` (ticks `0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4`).
- **Curves verified:**
  - `Bias²` (solid blue): decreases monotonically from high error (~1.25) at low complexity to near zero (~0.05) at high complexity.
  - `Variance` (solid orange): increases monotonically from near zero (~0.03) at low complexity to high error (>1.1) at high complexity.
  - `Irreducible noise` (horizontal grey dotted line): constant just below `0.1` (~0.08) across all complexity levels.
  - `Expected test error` (solid red): U-shaped curve lying above the component curves, dropping from ~1.36 to a minimum near ~0.70 before rising toward ~1.26.
- **Optimal complexity region:** Vertical black dashed line aligns with the minimum of `Expected test error` and the visual crossing of `Bias²` and `Variance`.
- **Confirmed source-PDF typography overlap (ambiguity):**
  - PDF glyph spans confirm `'sweet spot'` (`x=271.1–306.9, y=85.8–95.4`) physically overlaps `'Expected test error'` (`x=236.0–308.4, y=87.4–98.1`).
  - Both strings are unambiguously readable at 500 DPI and in the PDF span layer, and the visual overlap limitation is explicitly preserved in `figure_descriptions.json` (`verification_status: "visually_verified_with_source_ambiguity"`).
  - Exact curve formulas and exact complexity coordinates are not printed in the source and were not invented.
