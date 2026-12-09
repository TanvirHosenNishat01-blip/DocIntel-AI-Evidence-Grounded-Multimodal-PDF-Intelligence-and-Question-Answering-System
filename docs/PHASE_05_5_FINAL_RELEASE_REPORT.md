# Phase 05.5 final release verification

The starting checkpoint was `8e0b4b4`. This phase used the existing local corpus and NumPy index with `gemini-3.5-flash-lite`. It ran one focused correction cycle for the regression, input extraction and grounding. The Phase 05.4 untouched result remains **12/20 answers**, **12/20 citations** and **14/20 HTTP 200**. [Phase 05.4 record](PHASE_05_4_REPORT.md)

## Historical regression review

The Phase 05.4 public API had returned 502 on `NL-15`, `NL-22` and `P05-SYN-02`. Its archived responses retain the errors and evidence IDs. They do not contain the discarded drafts. Phase 05.5 replayed the three through the original pipeline, along with six of the relevant confirmation failures. The ignored local diagnostic captured the evidence, structured drafts, safe error reasons and attempt telemetry when available.

| Case | What the audit established | Correction |
| --- | --- | --- |
| `NL-15` | The live replay reproduced a lexical rejection. Its answer correctly named Lasso, but the quoted yes/no row lacked the method headers that made its claim interpretable. The published Table 3.5.1 on p. 18 supports the answer. The earlier successful answer had quoted sufficient context. | Answer unambiguous positive-property queries from the verified binary row and column headers. Preserve numerical and lexical guards for synthesis. |
| `NL-22` | The replay gave a related description of attention and placed a full sentence in `missing_information`. The validator correctly enforced a short field label. The book introduces attention and transformers on p. 41 but does not describe the requested multi-head mechanism. | Clarify whole-question abstention versus an explicitly requested supported subpart. A rejected draft can get one constrained repair. |
| `P05-SYN-02` | Original 05.4 error details were unavailable and the replay failed at the provider transport. Both the verified Table 7.2.1 and Figure 5.5.1 support early stopping and the widening loss gap. A specific historical validation cause remains unconfirmed. | Preserve the complete table and figure in the existing multi-source path and retain exact quote and numeric checks. The focused live run answered both parts with both citations. |

The replay reproduced two particular rejection mechanisms. These results do not establish that the Phase 05.4 prompt change alone caused all three historical failures. Gemini output and transport behavior varied across runs.

## Mathematical extraction and bounded correction

`N02` asked for specificity using totals and overlapping counts. A baseline draft supplied derived counts as if they appeared in the question. The binding correctly failed. The focus run also showed that the verified specificity formula was present while the equivalent table fell outside the bounded context. The formula now qualifies as the evidence anchor. The extractor accepts role labels on either side of an explicitly stated count. Python checks count consistency, derives the false positives and true negatives, and calls the audited specificity handler.

`N06` asked for one-dimensional centroid updates with starting centres introduced by a verb before the list. The existing parser missed that connector and the baseline model abstained. Shared list parsing now accepts ordinary starting-location connectors, and the fallback can bind exact passages for the centres and observations. Python assigns the points and computes the means. Unspecified ties, empty groups, invalid counts and missing inputs remain explicit cases.

The existing calculation-plan schema now covers seven named book-derived operations as well as the audited formula registry. An offered operation is tied to its exact evidence ID and declared input roles. Literal role-labelled passages, overlapping bindings, signs, percentages and count/value domains are checked before execution. The provider can supply a plan. Python computes the result and builds citations. Deterministic input extraction still runs first.

One corrective generation is allowed for a rejected Gemini draft. It receives the same verified evidence and a static validation reason, without the rejected answer text or any credential. That generation has no transport retry. The public contract remains unchanged. Benchmark records count routed HTTP requests, Gemini generations, SDK attempts and transport retries separately.

## Regression and focused checks

| Checkpoint | Historical answers | Historical citations | HTTP 200 |
| --- | ---: | ---: | ---: |
| Phase 05.2 `df42eb3` | 74/76 | 74/76 | 76/76 |
| Phase 05.4 `8e0b4b4` | 71/76 | 71/76 | 73/76 |
| Phase 05.5 application `aeb345b` | **74/76** | **74/76** | **76/76** |

The release scored 13/13 calculations, 8/8 decision-tree cases, 13/13 table questions, 14/14 figure questions and 13/13 unsupported abstentions. All three historical failures recovered with the frozen answer and citation criteria. The answer for `HO-TXT-04` omitted hidden layers and `NL-11` omitted nearest neighbours. `NL-12` cited valid early-stopping evidence on p. 27 while the frozen scorer expected p. 40. The original scoring rules remain in force. [Historical results](../evaluation/results/phase05_5_76_regression.json)

The 13 preliminary HTTP checks returned ten 200s, one 502 (`N02` before the audited-formula refinement), and two 503s (`N06` and `N10`). `N14` correctly read about 90% retained variation at 20 components from Figure 9.3.1. `N15` compared both interpretability ratings and the relevant scaling value in Table A.1.1. `N18` defined the supported mixture-model term and flagged the requested cutoff as absent. On the final application both missed math cases returned 200 with local calculations. `N02` produced **91.1765%** with p. 26. `N06` updated the centres to **−5 and 6** with pp. 43–44. `N10` remains transport-blocked in this focused capture. [Focused responses and final rechecks](../evaluation/results/phase05_5_focused.json)

A separate smoke question, “In a group of 240 patients, 36 actually have the disease. Forty-eight are flagged positive, and 30 of those are correct. What is specificity?”, returned HTTP 502 with a rejected provider draft. This phrasing combines a spelled-out count and an indirect reference to the true-positive count. It shows that the supported specificity calculation still has phrasing limits. The smoke question was outside the frozen evaluation and the application stayed unchanged.

| Run | Gemini-routed questions | Generations | SDK attempts | Transport retries | Grounding repairs | Final failures |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Diagnostic baseline replay | 9 | 9 | 15 | 6 | 0 | Six validation rejections and one provider failure in the replay |
| Preliminary focused HTTP | 12 | 13 | 18 | 5 | 1 | One HTTP 502 and two HTTP 503 |
| Final two math rechecks | 0 | 0 | 0 | 0 | 0 | Zero |
| Historical 76 | 10 | 12 | 14 | 2 | 2 | Zero |
| Frozen sanity 12 | 9 | 10 | 14 | 4 | 1 | Two HTTP 503 |

The historical provider p50/p95 was **2.29/3.98 s** across 10 provider-routed requests. Phase 05.4's historical run measured **1.76/2.51 s**. Warm local Phase 05.5 p50/p95 was **63/98 ms** across 66 requests. On the sanity run the provider p50/p95 was **3.16/3.95 s**, including the failed calls. No billing change was made.

## Independent sanity check

Codex checked the gold answers against the original PDF and froze the dataset against `aeb345b` before sending the requests. An overlap audit found no exact or normalized duplicates among 265 historical questions. Two numerical questions use new values or a new case of a previously tested book rule. The set contains four arithmetic questions, three multi-source questions (two cross-chapter), two table/figure questions, two conceptual questions and one unsupported question. The frozen rubric and raw responses were retained. The application was unchanged after this check. [Freeze](../evaluation/phase05_5_freeze.json) · [Overlap audit](../evaluation/results/phase05_5_overlap.json) · [Raw results](../evaluation/results/phase05_5_sanity_raw.json) · [Semantic review](../evaluation/results/phase05_5_sanity_review.json)

| Measure | Result |
| --- | ---: |
| Strict answers | **7/12 (58.3%)** |
| Citation results | **9/12 (75.0%)** |
| HTTP 200 | **10/12 (83.3%)** |
| Calculations | 2/4 |
| Multi-source | 3/3 |
| Table and figure | 1/2 strict |
| Concepts | 0/2 strict |
| Unsupported abstention | 1/1 |

`Z03` (log-odds) and `Z11` (recurrent networks) returned 503 after provider attempts. `Z04` incorrectly abstained when the supplied inputs and book rule supported five updates with the short final batch. `Z09` correctly described the margin and S-shaped curve but omitted the two crescents required by the frozen rubric. `Z10` explained why randomness breaks identical learning but omitted the role of small, scaled weights. The two partial answers cited the right evidence. This small check supplements the earlier untouched result of 12/20. It cannot estimate comprehensive document-wide accuracy. [Scored sanity results](../evaluation/results/phase05_5_sanity_scored.json)

## Selected release and reproducibility

Phase 05.5 application checkpoint `aeb345bee7cb190d6060d8fa1cc6f69c758ef1f9` is the selected implementation. It restored the Phase 05.2 historical results, kept Phase 05.4's validated book-derived operations and resolved both missed mathematical cases. The bounded repair rescued two historical responses and one response in the sanity set while preserving exact evidence validation. The independent result leaves omissions, false abstention and transport failures visible. Its score and the earlier 12/20 came from different question sets. The selection reflects both deterministic recovery and verified task compliance. Native FAISS remains optional and unavailable under Windows Application Control.

| Release check | Result |
| --- | --- |
| Original PDFs | Both readable. Reference 48 pages, task 4 pages. Reference SHA-256 `0ad5b52fa4b2788ce6e1d288882eab3b000ba5b307be7e7d0881de3834ab954e`. Task SHA-256 `b43a38fb182bb211354c0fb972de816e494524550dd426d6c74ceb325505dd04`. |
| Corpus and index | Verified corpus SHA-256 `6e27de78dd220b4f236ad0c720e0cc96cc91afe9d01a4742e35330756baab325`. NumPy, 157 vectors of dimension 384, actual longest embedded input 473 tokens. |
| Python dependencies and automated checks | `pip check` passed. **172 tests passed**, with one optional native FAISS skip. |
| FastAPI and browser | Selected revision started on loopback port 8774. `/health` and `/ready` passed. OpenAPI and live requests verified `POST /ask`, citation fields, empty input HTTP 422 and 200 responses for mathematics, figures, tables, synthesis and abstention. Headless Chrome passed chat, evidence previews, safe rendering and layouts at 360, 768, 1024 and 1440 pixels. Browser transport-error UI checks used controlled fixtures. |
| Local server handover | The Windows command policy rejected replacing the older listener on 8000. The verified release is served separately on 8774. |
| Credentials and private repository | Local credentials, original PDFs, logs and indexes match Git ignore rules. All 186 indexed files passed the local credential and restricted-path checks. The configured key was absent from local Phase 05.5 diagnostic artifacts. Authenticated GitHub metadata returned private on 9 December 2026. |

From the repository root with the configured local environment, use:

```powershell
.\scripts\run.ps1 -Port 8774
Invoke-RestMethod 'http://127.0.0.1:8774/health'
Invoke-RestMethod 'http://127.0.0.1:8774/ready'
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
```

Use a fresh output location when reproducing a live run. The Phase 05.5 captures used 4.5 seconds between provider-routed requests and a 48-second rate-limit cooldown. Hosted responses can vary. [Reproduction commands](../TEST_REPORT.md)

The mandatory application and technical submission artifacts passed verification. Remaining applicant steps are AI disclosure confirmation, approval or performance of the final push, granting and verifying authorized private reviewer access, recording and sharing an accessible 3–5 minute demo, and submitting both links by 11 December 2026. [Mandatory verification](FINAL_VERIFICATION_REPORT.md) · [Applicant checklist](SUBMISSION_CHECKLIST.md)
