# Deterministic reasoning

All 29 audited formula IDs have explicit Python handlers in `app/reasoning/math_engine.py`. The registry's normalized strings are used for display only. This phase adds no evaluator for arbitrary formulas or SymPy input. The handler validates finite bounded decimals, required variables, shapes, count consistency, probability ranges, and denominators.

| Family | Executable formula IDs |
| --- | --- |
| Regression | `linear-regression`, `multiple-regression`, `house-price`, `residual`, `mse`, `rmse`, `mae`, `r-squared`, `standardisation` |
| Probability and optimisation | `bayes-theorem`, `expected-value`, `variance`, `standard-deviation`, `gradient-descent` |
| Classification | `sigmoid`, `odds`, `log-odds`, `accuracy`, `precision`, `recall`, `specificity`, `f1`, `cross-validation-mean`, `neighbour-vote` |
| Vector, tree and clustering statistics | `dot-product`, `euclidean-distance`, `manhattan-distance`, `information-gain`, `within-cluster-ss` |

The locally parsed input forms include named scalar values, named vectors, coordinate pairs for distance and dot products, and percentages. Unsupported phrasings may need Gemini for a structured binding request. The backend verifies literal numeric spans in the question, rejects duplicate parameter names, and requires the selected formula among retrieved evidence. It checks both named parameters and their units again for the house-price model. With ambiguous roles, provide variable names explicitly. The general parser uses the formula's units and cannot infer arbitrary conversions.

The house-price model checks its retrieved normalization against the audited PDF page 16 coefficients. It accepts area in square metres and age in years. Decimal arithmetic gives $220,000 at 100 m² and 20 years, $179,500 at 70 m² and 5 years, and $199,750 at 82.5 m² and 9 years. Generic regression requires the coefficients to be supplied. The sigmoid uses a sign-dependent exponential to avoid overflow and saturates in the reported numerical representation at extreme scores.

Figure 7.1.1 traversal calls the Phase 02 evaluator with branch-specific inputs. Income strictly above 40k leads to the debt-ratio branch. A ratio strictly above 0.45 rejects. At or below 40k the guarantor determines the outcome. Equality therefore takes the no branch at both thresholds. The source leaves the income currency unspecified. The answer uses the trace's printed conditions and yes/no branches without turning numerical range placeholders into claimed input values.
