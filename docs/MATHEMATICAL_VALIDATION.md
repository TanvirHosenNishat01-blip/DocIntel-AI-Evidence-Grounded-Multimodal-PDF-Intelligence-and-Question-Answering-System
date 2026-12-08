# DocIntel AI — Mathematical Validation Report (Phase 04)

## 1. Deterministic Calculation Architecture Audit

We independently audited all **29** formula handlers in `app/reasoning/math_engine.py` against the source formulas in `Machine_Learning_Essentials.pdf` and the Phase 02 formula registry (`data/verified/formula_registry.json`):

- **Execution safety:** Zero use of `eval()`, `exec()`, `ast.literal_eval()`, or dynamic code execution. All calculations execute allowlisted Python functions using 32-digit `decimal.Decimal` arithmetic (`localcontext().prec = 32`).
- **Range & finiteness guards:** `number()` rejects booleans, `NaN`, `Infinity`, and exponents outside `[-30, 30]`. `sigmoid()` branches at `abs(z) > 100` to prevent exponential overflow/underflow.
- **Unit enforcement:** `house-price` explicitly enforces floor area in square metres (`m²`) and age in years, rejecting square feet / acres / months with an actionable clarification message.

---

## 2. Complete 29-Handler Verification Matrix

Every formula handler was independently verified with unseen inputs in `tests/test_phase04_evaluation.py::test_all_29_formula_handlers_unseen_valid` (`29/29 PASSED`):

| # | Handler ID | Formula Expression | Unseen Test Input | Verified Output |
| --: | --- | --- | --- | --- |
| 1 | `linear-regression` | `intercept + weight * feature` | `2, 3, 4` | `14` |
| 2 | `multiple-regression` | `intercept + sum(w_i * x_i)` | `1, [2,-1], [5,3]` | `8` |
| 3 | `house-price` | `40 + 2.1 * area_m2 - 1.5 * age_years` (× \$1,000) | `95 m², 12 yr` | `\$221,500.00` |
| 4 | `residual` | `target - prediction` | `12, 9.5` | `2.5` |
| 5 | `mse` | `mean(r_i^2)` | `[1, -3, 2]` | `14/3 ≈ 4.666666666667` |
| 6 | `rmse` | `sqrt(mse)` | `16` | `4` |
| 7 | `mae` | `mean(|r_i|)` | `[-2, 4, -6]` | `4` |
| 8 | `r-squared` | `explained / total` | `75, 100` | `0.75` |
| 9 | `bayes-theorem` | `likelihood * prior / evidence` | `0.9, 0.1, 0.2` | `0.45` |
| 10 | `gradient-descent` | `w - lr * g` | `[2,4], 0.5, [1,-2]` | `[1.5, 5]` |
| 11 | `euclidean-distance` | `sqrt(sum((x_i - y_i)^2))` | `[0,0], [3,4]` | `5` |
| 12 | `sigmoid` | `1 / (1 + exp(-z))` | `0` | `0.5` |
| 13 | `accuracy` | `(tp + tn) / total` | `40, 50, 100` | `0.9` |
| 14 | `precision` | `tp / (tp + fp)` | `80, 40` | `2/3 ≈ 0.666666666667` |
| 15 | `recall` | `tp / (tp + fn)` | `80, 20` | `0.8` |
| 16 | `specificity` | `tn / (tn + fp)` | `90, 10` | `0.9` |
| 17 | `f1` | `2 * P * R / (P + R)` | `0.8, 0.6` | `0.96/1.4 ≈ 0.685714285714` |
| 18 | `dot-product` | `sum(x_i * y_i)` | `[1,2,3], [4,-5,6]` | `12` |
| 19 | `expected-value` | `sum(v_i * p_i)` | `[10,20], [0.3,0.7]` | `17` |
| 20 | `variance` | `mean((v_i - mean)^2)` | `[2,4,6], 4` | `8/3 ≈ 2.666666666667` |
| 21 | `standard-deviation` | `sqrt(variance)` | `9` | `3` |
| 22 | `standardisation` | `(v - mean) / std` | `85, 70, 10` | `1.5` |
| 23 | `odds` | `p / (1 - p)` | `0.75` | `3` |
| 24 | `log-odds` | `ln(odds)` | `1` | `0` |
| 25 | `cross-validation-mean` | `mean(score_i)` | `[0.8, 0.85, 0.9, 0.85]` | `0.85` |
| 26 | `manhattan-distance` | `sum(|x_i - y_i|)` | `[1,2], [4,6]` | `7` |
| 27 | `neighbour-vote` | `votes / k` | `4, 5` | `0.8` |
| 28 | `information-gain` | `parent - sum(c_i * imp_i) / total` | `0.5, [4,6], [0.2,0.3], 10` | `0.24` |
| 29 | `within-cluster-ss` | `sum(d_i^2)` | `[1, 2, 3]` | `14` |

---

## 3. Edge Cases, Defects Discovered, and Fixes

1. **Defect Fixed — `variance` inconsistent `mean_value`:** Previously, passing `value_i=[2,4,6]` and `mean_value=100` silently returned `9218.67`. Added consistency validation in `_inputs_for()` rejecting supplied `mean_value` differing from `mean(value_i)` beyond `max(1e-6, 1% relative)`.
2. **Defect Fixed — Plural verb connector in `local_inputs()` (`DEV-CAL-03`):** `"Calculate precision when true positives are 80 and false positives are 40."` failed because `"are"` was not in the value connector regex. Extended to `(?:=|:|\bis\b|\bare\b|\bequals?\b|\bequal to\b|\bof\b)?`.
3. **Defect Fixed — Prepositional `sigmoid` phrasing (`DEV-CAL-04`):** `"Compute sigmoid of 0."` failed because only `sigmoid(0)` matched. Extended fallback to support `sigmoid of/at/for z`.
4. **Invalid-Input Matrix (`16/16` new edge cases + `8/8` Phase 03 cases rejected via `InvalidInputs`):** Division by zero (`tp=0, fp=0`; `p=1` in odds; `std=0`), `log(0)`, probabilities not summing to `1`, `child_count` sum mismatch, `votes > k`, `explained > total`, `1e999`, `NaN`, `Infinity`, negative distances, negative ages, mismatched vector lengths, and non-metric house-price units.

---

## 4. Benchmark Calculation Accuracy (Live HTTP `POST /ask`)

- **Baseline Dev (`n=6`):** `4 / 6` (`66.67%`) — `DEV-CAL-03` & `DEV-CAL-04` failed.
- **Improved Dev (`n=6`):** **`6 / 6` (`100.00%`)**.
- **Frozen Held-Out (`n=4`):** **`4 / 4` (`100.00%`)** (`house-price`, `manhattan-distance`, `gradient-descent`, `f1`).
