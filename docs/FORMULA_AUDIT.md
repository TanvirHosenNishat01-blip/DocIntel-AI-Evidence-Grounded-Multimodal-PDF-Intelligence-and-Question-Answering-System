# Formula and Mathematical Integrity Audit (Phase 02)

Independent audit of all **29 formula registry entries** (`data/formulas/phase01/7a4021f0172eb239/registry.json`) and all **10 worked examples** directly against `data/raw/Machine_Learning_Essentials.pdf`.

Phase 02 audits mathematical correctness, units, restrictions, and printed-vs-normalized fidelity. Per scope restrictions, the runtime mathematical reasoning engine is deferred to later phases.

## 1. Summary of Audit Findings

- **Formula entries audited:** 29 / 29 (0 algebraic or sign errors found).
- **Explicitly stated formulas:** 8 (`numbered_equation` × 4: Equations `2.2.1`, `2.3.1`, `3.1.1`, `4.1.1`; `table_expression` × 4: Accuracy, Precision, Recall, Specificity in Table 5.3.2).
- **Equivalently derived normalizations:** 21 (`prose_rule` × 18, `inline_calculation` × 2, `table_expression` × 1 for F1 harmonic mean).
- **Worked examples audited:** 10 / 10 complete and numerically verified against the PDF.
- **Documented audit nuances:** 4 entries (`variance`, `gradient-descent`, `house-price`, `r-squared`) flagged `verified_with_nuance` in [`data/verified/audit_corrections.json`](../data/verified/audit_corrections.json) with explicit notes for Phase 03/04 calculator authors.

## 2. Complete 29-Entry Formula Audit Table

| # | Key | Name | PDF Page | Form | Origin | Normalized Expression | Units (`result`) | Audit Status |
| ---: | --- | --- | ---: | --- | --- | --- | --- | --- |
| 1 | `dot-product` | Dot product | 10 | `prose_rule` | `equivalently_derived` | `sum(x_i * y_i for each i)` | product of component units | `verified` |
| 2 | `bayes-theorem` | Bayes’ theorem (Eq. 2.2.1) | 11 | `numbered_equation` | `explicitly_stated` | `likelihood * prior / evidence_probability` | dimensionless | `verified` |
| 3 | `expected-value` | Expected value | 11 | `prose_rule` | `equivalently_derived` | `sum(value_i * probability_i for each i)` | same units as random variable | `verified` |
| 4 | `standard-deviation` | Standard deviation | 11 | `prose_rule` | `equivalently_derived` | `sqrt(variance)` | same units as observed value | `verified` |
| 5 | `variance` | Variance | 11 | `prose_rule` | `equivalently_derived` | `mean((value_i - mean_value) ** 2)` | squared units of observed value | `verified_with_nuance` |
| 6 | `gradient-descent` | Gradient descent update (Eq. 2.3.1) | 13 | `numbered_equation` | `explicitly_stated` | `weights - learning_rate * gradient` | same units as weights | `verified_with_nuance` |
| 7 | `multiple-regression` | Multiple linear regression | 15 | `prose_rule` | `equivalently_derived` | `intercept + sum(weight_i * feature_i for each i)` | same units as target | `verified` |
| 8 | `linear-regression` | Single-feature linear regression (Eq. 3.1.1) | 15 | `numbered_equation` | `explicitly_stated` | `intercept + weight * feature` | same units as target | `verified` |
| 9 | `residual` | Signed regression residual | 15 | `prose_rule` | `equivalently_derived` | `target - prediction` | same units as target | `verified` |
| 10 | `mse` | Mean squared error | 15 | `prose_rule` | `equivalently_derived` | `mean(residual_i ** 2)` | squared target units | `verified` |
| 11 | `house-price` | Fitted house-price model | 16 | `inline_calculation` | `equivalently_derived` | `40 + 2.1 * area_m2 - 1.5 * age_years` | thousands of dollars | `verified_with_nuance` |
| 12 | `standardisation` | Feature standardisation | 18 | `prose_rule` | `equivalently_derived` | `(value - training_mean) / training_std` | dimensionless | `verified` |
| 13 | `mae` | Mean absolute error | 18 | `prose_rule` | `equivalently_derived` | `mean(abs(residual_i))` | same units as target | `verified` |
| 14 | `rmse` | Root mean squared error | 18 | `prose_rule` | `equivalently_derived` | `sqrt(mse)` | same units as target | `verified` |
| 15 | `r-squared` | Coefficient of determination | 19 | `prose_rule` | `equivalently_derived` | `explained_variation / total_variation` | dimensionless | `verified_with_nuance` |
| 16 | `sigmoid` | Sigmoid (Eq. 4.1.1) | 20 | `numbered_equation` | `explicitly_stated` | `1 / (1 + exp(-z))` | dimensionless | `verified` |
| 17 | `log-odds` | Natural log-odds | 20 | `prose_rule` | `equivalently_derived` | `ln(odds)` | dimensionless | `verified` |
| 18 | `odds` | Odds from probability | 20 | `prose_rule` | `equivalently_derived` | `p / (1 - p)` | dimensionless | `verified` |
| 19 | `cross-validation-mean` | Mean cross-validation score | 24 | `prose_rule` | `equivalently_derived` | `mean(score_i)` | same units as fold scores | `verified` |
| 20 | `accuracy` | Accuracy (Table 5.3.2) | 26 | `table_expression` | `explicitly_stated` | `(tp + tn) / total` | dimensionless | `verified` |
| 21 | `f1` | F1 score (Table 5.3.2) | 26 | `table_expression` | `equivalently_derived` | `2 * precision * recall / (precision + recall)` | dimensionless | `verified` |
| 22 | `precision` | Precision (Table 5.3.2) | 26 | `table_expression` | `explicitly_stated` | `tp / (tp + fp)` | dimensionless | `verified` |
| 23 | `recall` | Recall (Table 5.3.2) | 26 | `table_expression` | `explicitly_stated` | `tp / (tp + fn)` | dimensionless | `verified` |
| 24 | `specificity` | Specificity (Table 5.3.2) | 26 | `table_expression` | `explicitly_stated` | `tn / (tn + fp)` | dimensionless | `verified` |
| 25 | `euclidean-distance` | Euclidean distance | 30 | `prose_rule` | `equivalently_derived` | `sqrt(sum((x_i - y_i) ** 2 for each i))` | coordinate units | `verified` |
| 26 | `manhattan-distance` | Manhattan distance | 30 | `prose_rule` | `equivalently_derived` | `sum(abs(x_i - y_i) for each i)` | coordinate units | `verified` |
| 27 | `neighbour-vote` | Nearest-neighbour vote fraction | 30 | `inline_calculation` | `equivalently_derived` | `votes_for_class / k` | dimensionless | `verified` |
| 28 | `information-gain` | Information gain | 34 | `prose_rule` | `equivalently_derived` | `parent_impurity - sum(child_count_i * child_impurity_i) / total_count` | impurity units | `verified` |
| 29 | `within-cluster-ss` | Within-cluster sum of squares | 43 | `prose_rule` | `equivalently_derived` | `sum(distance_to_centroid_i ** 2)` | squared distance units | `verified` |

## 3. House-Price Model Verification (PDF Page 16)

Source: `Worked Example: Reading a fitted model` (PDF page 16, printed page 12, section `3.2 Fitting by Least Squares`).

- **Book parameters:**
  - Target unit: **thousands of dollars**
  - Intercept: `40`
  - Weight on floor area: `+2.1` per `m²` (`+$2,100` per extra `m²`)
  - Weight on age: `-1.5` per `year` (`-$1,500` per extra year)
  - Model: `price_thousands = 40 + 2.1 * area_m2 - 1.5 * age_years`
- **Verification Case 1 (Printed Worked Example):**
  - Input: `area_m2 = 100`, `age_years = 20`
  - Calculation: `40 + 2.1 × 100 − 1.5 × 20 = 40 + 210 − 30 = 220` thousand dollars = **\$220,000**
  - Residual check (actual sale `235` thousand dollars): `235 − 220 = +15` thousand dollars (`+\$15,000`). Matches PDF page 16 verbatim.
- **Verification Case 2 (Exercise 3.1, PDF Page 19 / Task Example):**
  - Input: `area_m2 = 70`, `age_years = 5`
  - Calculation: `40 + 2.1 × 70 − 1.5 × 5 = 40 + 147 − 7.5 = 179.5` thousand dollars = **\$179,500**
  - Verified with exact `decimal.Decimal` arithmetic in `tests/test_phase02_multimodal_chunking.py`.

## 4. Documented Mathematical Nuances & Additional Source Calculations

1. **`variance` (PDF p. 11):** Matches the book's literal prose (`average squared distance from the mean`, dividing by $n$ with no inferred Bessel $n-1$ sample correction). For discrete probability distributions with unequal probabilities $p_i$, probability-weighted expectation $\sum p_i (v_i - \mu)^2$ applies.
2. **`gradient-descent` (PDF p. 13):** Raw PyMuPDF `source_excerpt` has a minor span-spacing artifact (`−learning`), while `original_expression` and `normalized_expression` are exact.
3. **`r-squared` (PDF p. 19):** The prose-derived ratio `explained_variation / total_variation` accommodates negative $R^2$ (explicitly noted by the book when a model performs worse than predicting the mean) when `explained_variation` is interpreted as `total_variation - residual_variation` (i.e., $1 - SS_{\text{res}} / SS_{\text{tot}}$).
4. **Additional worked examples & figure equations audited (not duplicated into the 29-entry Phase 01 registry):**
   - **Medical test (PDF p. 11):** $10\,000$ people, $1\%$ prevalence ($100$ ill, $95$ TP; $9\,900$ healthy, $495$ FP) $\Rightarrow P(\text{ill} \mid +) = 95 / 590 \approx 16.1\%$ ("about 16%"). Linked to `bayes-theorem` in Phase 02 relationships.
   - **Figure 3.2.1 visual-only equation (PDF p. 16):** `Fit: ŷ = 1.91x + 3.43` — captured in Figure 3.2.1's structured visual description.
   - **Logistic credit model (PDF p. 21):** $e^{0.4} \approx 1.49$ ("about 1.5"), $e^{-0.7} \approx 0.497$ ("halve the odds"). Linked to `odds` and `log-odds`.
   - **Softmax example (PDF p. 22):** Scores `[2.0, 1.0, 0.1]` yield probabilities `65.9%, 24.2%, 9.9%` ("about 66%, 24% and 10%"). Preserved intact in atomic worked-example chunk.
   - **Fraud detector metrics (PDF p. 26):** $TP=80, FP=40, FN=20, TN=9\,860 \Rightarrow$ Accuracy $99.4\%$, Precision $66.7\%$ ("67%"), Recall $80\%$, F1 $72.7\%$ ("about 73%"). Linked to `accuracy`, `precision`, `recall`, `f1`.
   - **Figure 8.1.1 parameter count (PDF p. 39):** $3 \times 4 + 4 \times 4 + 4 \times 2 = 36$ weights $+ (4 + 4 + 2) = 10$ biases $= 46$ parameters. Captured in Figure 8.1.1 visual description.
