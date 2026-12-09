# Translation fidelity audit

The first experimental run accepted a Bengali translation that changed “may diverge” into “may be different.” The original explanation in physical p. 13 concerns the risk of optimization failing to converge when the learning rate is too large. A broad model equivalence verdict accepted the translation. The original internal review reasoning was not retained.

The improved path protects the exact qualified phrase as a placeholder before translation and renders it as “অভিসারিত না হয়ে বিচ্যুত হতে পারে।” Other protected phrases include exact versus approximate zero, strict versus inclusive comparisons, and qualified wording about convergence. Deterministic checks compare placeholders, operators, numeric tokens, references, technical abbreviations, and selected direction or negation markers. They reject missing or substituted placeholders and changed arithmetic. The backend runs a separate equivalence check for remaining prose and asks it to compare the roles, direction, conditions, and all parts of the answer. A review can still miss a linguistic error. One correction is available after a validation failure when the request budget permits. A failed correction leaves the verified answer and its original citations visible with an explicit fallback notice.

## Book-based terminology

| Source pages | Terms and Bengali renderings |
| --- | --- |
| 12–13 | Convergence → অভিসরণ. Divergence → অভিসরণ থেকে বিচ্যুতি. Gradient → গ্রেডিয়েন্ট. Learning rate → শেখার হার. Cost function → ব্যয় ফাংশন. |
| 15–18, 21 | Residual → অবশিষ্ট ত্রুটি. Bias → বায়াস. Variance → ভ্যারিয়েন্স. Regularisation → রেগুলারাইজেশন. Loss function → ক্ষতি ফাংশন. Overfitting → ওভারফিটিং. Underfitting → আন্ডারফিটিং. Generalisation → নতুন ডেটায় কার্যকারিতা. |
| 11, 25–26 | Probability → সম্ভাবনা. Precision → প্রিসিশন. Recall → রিকল. Specificity → স্পেসিফিসিটি. |
| 29, 33–36, 43 | Nearest neighbours → নিকটতম প্রতিবেশী. Entropy → এনট্রপি. Information gain → তথ্য লাভ. Decision boundary → সিদ্ধান্তসীমা. Support vectors → সাপোর্ট ভেক্টর. Centroid → কেন্দ্রক. |

The glossary supplies terminology for text that the English pipeline has already grounded. It supplies no standalone factual answers. Numerical working comes from the same deterministic handlers as English. The loan renderer uses the verified branch trace and dynamic thresholds. If a figure trace cannot be safely formatted locally, normal localization and fallback rules apply.

## Focused automated checks

- A missing protected divergence phrase fails translation, and a correct placeholder restores the qualified Bengali meaning.
- Swapping the comparison operator or the direction of change fails deterministic validation. Omitting a clear negation also fails.
- Exact numerical signs, currency, values, and operators are retained. Source objects remain equal through translation, fallback, and a cache hit.
- A Bengali decision-tree rendering preserves the source figure, decision, and supplied thresholds without a model call.
- Cached answers come from accepted localization and review. A rejected output is never stored as a successful result.

Live outcomes, including any remaining mistranslations or fallback responses, are in [the final acceptance report](MULTILINGUAL_FINAL_ACCEPTANCE_REPORT.md).
