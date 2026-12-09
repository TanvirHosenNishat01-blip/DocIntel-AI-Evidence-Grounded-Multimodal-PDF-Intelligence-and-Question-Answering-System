# Document-wide generalisation

## Phase 05.5 frozen sanity check

Twelve new questions were frozen before live execution and reviewed against the original PDF. Strict answers were **7/12**, valid citation results **9/12** and HTTP 200 completion **10/12**. All three multi-source questions passed. Mathematical generalisation was **2/4**, including one provider failure and one false abstention on keeping a short final batch. Two supported responses omitted required detail. Both cited relevant evidence. One unsupported question correctly abstained. These are descriptive results for a small separate set. The earlier Phase 05.4 untouched result remains **12/20 (60%)**. [Frozen sanity results](../evaluation/results/phase05_5_sanity_scored.json) · [Phase 05.5 report](PHASE_05_5_FINAL_RELEASE_REPORT.md)

The Phase 05.5 historical suite reused 76 questions and recovered **74/76** strict answers and citations, with **76/76** HTTP completion. The Phase 05.4 reused 60- and 20-question suites remain archived at **43/60** and **16/20**. [Historical regression](../evaluation/results/phase05_5_76_regression.json) · [Phase 05.4 report](PHASE_05_4_REPORT.md)

The next frozen confirmation, Phase 05.4, had **12/20 strict answers**, **12/20 citations**, and **14/20 HTTP 200**. It covered new calculation inputs and new evidence combinations. Its rubric was frozen before live execution. [Phase 05.4 confirmation and regressions](PHASE_05_4_REPORT.md)

The first 60-question run measures the released application at `df42eb3`. The same 60 cases were reused for post-fix regression. The 20 confirmation questions were frozen independently against `63066d4`. The runs have different evidence value and different provider conditions. [Method and reproduction](UNSEEN_QUESTION_STRESS_TEST.md)

## Original 60-question run

The frozen cases produced 18 HTTP 200 responses, 14 grounding rejections and 28 provider HTTP 503 responses. Of these 503s, 27 reached the account rate limit and one was a provider availability error. All 60 requests were attempted. Six full answers and three correct abstentions earned strict credit (**9/60**). Four more answers were partially correct (**4/60**), for **11/60 partial-credit accuracy**. Citation correctness was **15/60** and 20/130 required claims were met. [Original-PDF audit and per-case traces](../evaluation/results/phase05_3_unseen_scored.json)

| Primary chapter | Strict answers | Correct citations |
| --- | ---: | ---: |
| 1. What Is Machine Learning? | 2/5 | 2/5 |
| 2. Foundations | 1/5 | 1/5 |
| 3. Regression | 1/5 | 4/5 |
| 4. Classification | 2/5 | 2/5 |
| 5. Evaluation and Selection | 0/7 | 1/7 |
| 6. Nearest Neighbours and Naïve Bayes | 1/7 | 1/7 |
| 7. Trees, Ensembles and SVM | 0/6 | 1/6 |
| 8. Neural Networks | 0/7 | 1/7 |
| 9. Unsupervised Learning | 1/7 | 1/7 |
| Appendix | 1/6 | 1/6 |

| Category | Strict answers | Correct citations |
| --- | ---: | ---: |
| Definitions | 3/6 | 3/6 |
| Concepts | 2/6 | 2/6 |
| Comparisons | 1/3 | 1/3 |
| Applications | 0/5 | 0/5 |
| Tables | 0/11 | 2/11 |
| Figures | 0/9 | 1/9 |
| Calculations | 0/8 | 2/8 |
| Chapter summaries | 0/2 | 0/2 |
| Cross-chapter synthesis | 0/3 | 1/3 |
| False premise | 0/1 | 0/1 |
| Mixed supported and unsupported | 0/2 | 0/2 |
| Ambiguous | 0/1 | 0/1 |
| Unsupported | 3/3 | 3/3 |

Strict scores by difficulty were **5/15 easy**, **2/25 medium**, and **2/20 hard**. Across the four questions spanning multiple chapters, including the false-premise case, strict accuracy was **0/4** and citation accuracy **1/4**. Unsupported abstention was **3/3**. False abstentions were **3/56** answerable or partially answerable questions. This AI audit found **0/18** completed responses with a distinct unsupported factual claim. A failed provider draft could have contained such a claim, but the API returned only the rejection.

| Retrieval | Recall@1 | Recall@3 | Recall@6 | MRR |
| --- | ---: | ---: | ---: | ---: |
| Any relevant source group | 44/56 | 51/56 | 54/56 | 0.85642 |
| All required source groups | 42/56 | 49/56 | 52/56 | — |
| Any group on multi-group questions | 3/6 | 6/6 | 6/6 | 0.75000 |
| All groups on multi-group questions | 1/6 | 4/6 | 4/6 | — |

## Known limits

High retrieval recall can coexist with low answer accuracy. Several failed questions had their source ranked first, including the information-gain calculation and the figure and table drafts rejected for grounding. Rejecting an unverifiable draft protects the public response but lowers completion. Some HTTP 200 answers also missed a requested facet while citing the correct table or figure.

The short baseline provider median reflects many quick rejections and rate-limited responses. Compare latency with completion and provider errors before drawing speed conclusions. Aggregate scores on the 20-case set have wide uncertainty, and the independent audit used the AI assistant and the original PDF. Applicant review remains a separate step.

## Untouched 20-question confirmation

On the fixed application, **14/20** questions earned strict credit, **15/20** on the partial-credit measure, **16/20** earned correct citations, and **29/40** required claims were met. **18/20** returned HTTP 200. There were 16 live Gemini calls, zero retries and two grounding rejections. There were two false abstentions across 19 answerable cases, and the only unsupported question abstained successfully. No unsupported factual claim was identified among the 18 completed responses. [Scored confirmation results](../evaluation/results/phase05_3_confirmation_scored.json)

| Primary chapter | Strict answers | Correct citations |
| --- | ---: | ---: |
| 1. What Is Machine Learning? | 2/2 | 2/2 |
| 2. Foundations | 0/2 | 2/2 |
| 3. Regression | 2/2 | 2/2 |
| 4. Classification | 2/2 | 2/2 |
| 5. Evaluation and Selection | 0/2 | 0/2 |
| 6. Nearest Neighbours and Naïve Bayes | 2/2 | 2/2 |
| 7. Trees, Ensembles and SVM | 1/2 | 1/2 |
| 8. Neural Networks | 1/2 | 1/2 |
| 9. Unsupervised Learning | 2/2 | 2/2 |
| Appendix | 2/2 | 2/2 |

Calculations earned **3/6** strict credit. The dot product was numerically right but omitted explicitly requested intermediates. Leave-one-out and batch-count questions failed. The only direct figure case was qualitatively right but left out both printed learning rates (**0/1** strict). The table cases scored **2/4**. Recall@1/3/6 for any gold group was **15/19, 18/19, 19/19**, and for all groups was **14/19, 18/19, 19/19**. MRR was **0.85526**. [Confirmation raw responses](../evaluation/results/phase05_3_confirmation_raw.json)

## Historical release regression

All **76/76** requests completed on the fixed application. The original scoring gave **74/76** answers and **74/76** citations, matching Phase 05.2. The split results were 49/50, 23/24 and 2/2 for answers. Citations were 50/50, 22/24 and 2/2. The complete automated suite passed **157 tests** with the expected optional FAISS skip. [Release regression](../evaluation/results/phase05_3_release_regression.json)

## Same-60 post-fix regression

The rerun scored **36/60 strict answers**, **40/60 partial-credit accuracy**, **44/60 citations**, and **85/130 required claims**. Eight answers were partial. There were 50 completed requests, of which none had a distinct unsupported factual claim in the audit. All **3/3** unsupported cases abstained correctly and **6/56** answerable or mixed-scope cases were refused. Paced evaluation reduced provider failures and made additional answer-level failure modes visible. [Scored same-60 regression](../evaluation/results/phase05_3_unseen_regression_scored.json)

| Primary chapter | Strict answers | Correct citations |
| --- | ---: | ---: |
| 1. What Is Machine Learning? | 3/5 | 4/5 |
| 2. Foundations | 3/5 | 4/5 |
| 3. Regression | 4/5 | 4/5 |
| 4. Classification | 4/5 | 5/5 |
| 5. Evaluation and Selection | 3/7 | 4/7 |
| 6. Nearest Neighbours and Naïve Bayes | 5/7 | 5/7 |
| 7. Trees, Ensembles and SVM | 2/6 | 4/6 |
| 8. Neural Networks | 4/7 | 5/7 |
| 9. Unsupervised Learning | 3/7 | 4/7 |
| Appendix | 5/6 | 5/6 |

| Category | Strict answers | Correct citations |
| --- | ---: | ---: |
| Definitions | 4/6 | 4/6 |
| Concepts | 3/6 | 6/6 |
| Comparisons | 2/3 | 3/3 |
| Applications | 3/5 | 3/5 |
| Tables | 9/11 | 9/11 |
| Figures | 8/9 | 8/9 |
| Calculations | 3/8 | 3/8 |
| Chapter summaries | 0/2 | 2/2 |
| Cross-chapter synthesis | 1/3 | 2/3 |
| False premise | 0/1 | 1/1 |
| Mixed supported and unsupported | 0/2 | 0/2 |
| Ambiguous | 0/1 | 0/1 |
| Unsupported | 3/3 | 3/3 |

Strict scores by difficulty were **11/15 easy**, **18/25 medium**, and **7/20 hard**. Strict cross-chapter correctness including the false-premise case was **1/4**. Any-group Recall@1/3/6 was **45/56, 51/56, 54/56**. All-group recall was **43/56, 49/56, 52/56**, with MRR **0.86535**. For the six questions with multiple essential groups, all-group Recall@1/3/6 was **1/6, 4/6, 4/6**. Difficult arithmetic and full support for multi-source claims remain the clearest gaps.
