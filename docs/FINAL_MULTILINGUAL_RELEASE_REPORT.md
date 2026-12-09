# Final DocIntel AI multilingual release report

**Submission choice: protected main.** The exact candidate passed the reused 32-question gates but missed several in the reused 20. The English rerun was rate-limited and the fresh confirmation is partial. The applicant can submit the already-published protected commit once access, disclosure and video are ready.

## Verified revisions

| Role | Revision |
| --- | --- |
| Initial experimental checkpoint | `b038cab7ffd0110a5fb01cd7ca615f0e94ed602c` |
| Previous multilingual HTTP captures | `3701ffaad155868d5848570f59a93716478e7425` |
| Previous post-capture adapter and browser changes | `3e766b2b8491036b5cf34ffce68650ff7d44ae4b` |
| Protected `main` and GitHub `main` | `a03969b8febc066966cfb1922f4a5a5e652dbcb3` |
| Exact final candidate used for all live runs and 222 tests | `89d22c019b3dc227e070a018aa68668897f2e34d` |

## Remaining failures at the start

The older files identify the error and published answer. They do not always retain the translated query, rejected draft or internal review judgment. A deterministic query is shown only where it can be reconstructed from the earlier code. [Previous 32 responses](../evaluation/results/multilingual_regression_v2.json) · [Previous 20 responses](../evaluation/results/multilingual_confirmation_v2.json)

| Case | Original question and intent | Normalization or answer | Observed cause and localized result |
| --- | --- | --- | --- |
| B01 | মেশিন লার্নিং কী? (bn → bn) | “What is machine learning?” The p. 5 definition was already grounded. | Two language calls recorded an unavailable provider; the verified definition appeared in the marked English fallback. |
| B06 | রিজ ও ল্যাসোর মধ্যে পার্থক্য কী? (bn → bn) | Prior provider-produced normalized text was not retained. The p. 18 table comparison was valid. | Three language calls covered normalization and localization. A provider-unavailable error left the English table comparison visible. |
| R03 | Overfitting ar underfitting er moddhe difference ki? (Banglish → bn) | “What is the difference between Overfitting and underfitting?” | Synthesis failed after two unavailable attempts. There was no verified answer to localize, so the endpoint returned HTTP 503. |
| C17 | Table 6.1.1 অনুযায়ী কোন distance vector-এর দৈর্ঘ্য উপেক্ষা করে, এবং কোথায় সেটি কাজে লাগে? (mixed → bn) | Provider normalization text was not retained. The answer correctly identified cosine distance and cited Table 6.1.1. | Rate limiting affected the synthesis and language stages. The eventual verified comparison appeared in the English fallback. |
| C19 | Explain how information gain weights the child impurities for a split with unequal children. Answer in Bangla. (en → bn) | The English query loses only the language suffix. The accepted answer uses p. 34 size-weighted impurity. | One localization call recorded provider unavailability, so the verified explanation used the marked English fallback. |
| C14 | Eta kon model bolo? (Banglish → bn) | The exact provider normalization is unavailable. The question has no named model. | The previous pipeline reached an abstention after normalization. It needed a request to identify the subject. |

The five response-language misses were provider or localization-stage failures. Their language-selection headers already selected Bengali. C14 was a separate question-routing defect.

## Final correction and architecture

The stateless ambiguity check examines demonstratives, question grammar and whether a named subject or numeric context is present. For a bare referent it returns a short clarification in the selected language before retrieval, with an empty source list. Ordinary English and named questions retain the existing route. It leaves mathematical input checks, true unsupported questions and provider errors to their usual paths.

Prose localization continues to translate the verified English answer. It preserves the glossary, locked technical qualifiers, numbers, operators, canonical page and source labels, and a separate semantic review. A Bengali prose check counts the explanation after removing citation labels and protected technical terms. A Bengali prefix alone cannot pass. Deterministic Bengali table formatting translates known headings and cell vocabulary from the already verified table result and preserves which column owns each value. Unfamiliar structures use the language adapter. The next step after a transient language error can use one retry shared across language stages within the existing HTTP request budget. The cache holds only accepted outputs and binds entries to prompt version, corpus and answer or question identity.

The audited PDF extraction, 176 evidence chunks, BGE model and 157-vector NumPy index are unchanged. Gemini remains `gemini-3.5-flash-lite`. The optional experiment adds no new model or dependency. The readonly source viewer and `POST /ask` contract still use canonical source objects. [Architecture](../ARCHITECTURE.md) · [Translation fidelity](TRANSLATION_FIDELITY_AUDIT.md)

## Mandatory task evidence

| Requirement | Verified evidence |
| --- | --- |
| Complete PDF and structure | Original 48-page book and four-page task hashes match. The audited extraction contains 416 records including 15 tables, 18 figures and 29 formulas. |
| Searchable figures, tables, chunking, embeddings | 176 structure-aware chunks plus atomic parents and short retrieval children, with 157 normalized 384-dimensional vectors. Chrome displayed the table and decoded the original figure crop. |
| Grounded LLM answers and citations | The protected release reported 74/76 citation scores. The exact `answer` / `sources` boundary and canonical section, physical page, type and label were verified. |
| Math, false premise and unsupported handling | The protected demo verified `$179,500.00` from p. 16, Ridge does not set weights exactly to zero in Table 3.5.1, and an outside-book question returned no sources. |
| Evaluation and genuine mistakes | Phase 05.5 preserved incomplete hidden-layer and nearest-neighbour details in `HO-TXT-04` and `NL-11`, and the `Z04` false abstention on the short last batch. Results and explanations are retained. |
| Code, reproducibility and honest disclosure | Setup and pinned packages are documented. No credential or PDF is packaged in Git. Applicant confirmation of personal work, sharing permissions, and video remain submission actions. |

[Protected release verification](FINAL_VERIFICATION_REPORT.md) · [Protected test results](PHASE_05_5_FINAL_RELEASE_REPORT.md) · [AI disclosure](../AI_USAGE.md)

## Startup and reproduction

For the protected release, clone or use the primary checkout, install 64-bit Python 3.13, and place the original book at `data/raw/Machine_Learning_Essentials.pdf`. The batch launcher creates the environment, installs pinned packages, builds the corpus/index, and opens the application. See the [Windows setup](../README.md) for the individual commands. To select an explicit loopback port after setup, start from the protected checkout:

```powershell
Set-Location 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI'
.\scripts\run.ps1 -Port 8774
```

Port 8774 is already running the protected release. In a fresh checkout any free loopback port can be selected. For Gemini synthesis, copy `.env.example` to the ignored `.env` and supply an authorized `GEMINI_API_KEY` plus `GEMINI_MODEL=gemini-3.5-flash-lite`. Local routes work without a key.

The experimental worktree reuses the verified local environment, corpus, and cache. Run from a free port or use the already running instance on 8777:

```powershell
Set-Location 'C:\Users\TANVIR HOSEN NISHAT\.codex\worktrees\multilingual-support\DocIntel-AI'
$docIntelPython = 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI\.venv\Scripts\python.exe'
& $docIntelPython -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8777
```

All release captures used serial HTTP requests, a 4.5-second wait after provider-routed questions, and a 48-second cooldown after recorded rate limits. Keep the exact tested application files and dataset fingerprints when reproducing. Use a new output file; source-backed semantic grading is separate.

```powershell
$docIntelPython = 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI\.venv\Scripts\python.exe'
$revision = '89d22c019b3dc227e070a018aa68668897f2e34d'
& $docIntelPython -X utf8 -m pytest -q -ra
& $docIntelPython -X utf8 -m evaluation.multilingual capture --base-url http://127.0.0.1:8777 --revision $revision --output logs/replay32.json
& $docIntelPython -X utf8 -m evaluation.multilingual capture --base-url http://127.0.0.1:8777 --questions evaluation/multilingual_confirmation_v2.json --revision $revision --output logs/replay20.json
& $docIntelPython -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8777 --provider-interval 4.5 --quota-cooldown 48 --output logs/replay76.json
& $docIntelPython -X utf8 -m evaluation.multilingual capture --base-url http://127.0.0.1:8777 --questions evaluation/multilingual_confirmation_final.json --output logs/replay-confirmation.json
```
## Targeted and reused bench results

The targeted six cases all returned HTTP 200. Five published Bengali answers, including the table result with zero language calls. C14 and all five additional no-referent probes returned a clarification with an empty source list and zero language calls. On the same B01 Bengali question, the first accepted localization took 2,375 ms and two language calls. The verified cache repeat took 138 ms and zero language calls. The full rerun began with a fresh process and an empty service cache. [Targeted HTTP evidence](../evaluation/results/multilingual_targeted_final.json)

| Check | Prior reused 32 | Final 32 | Prior reused 20 | Final reused 20 |
| --- | ---: | ---: | ---: | ---: |
| Detection | 32/32 | 32/32 | 20/20 | 20/20 |
| Requested reply language | 29/32 | 31/32 | 18/20 | 15/20 |
| Strict facts | 30/32 | 31/32 | 18/20 | 16/20 |
| Citations | 31/32 | 31/32 | 20/20 | 17/20 |
| HTTP 200 | 31/32 | 31/32 | 20/20 | 17/20 |
| English-anchor consistency | 14/14 | 13/14 | 5/5 | 4/5 |
| Source-based consistency on those pairs | 14/14 | 13/14 | 5/5 | 4/5 |
| Math | 5/5 | 5/5 | 4/4 | 4/4 |
| Unsupported abstention | 3/3 | 3/3 | 2/2 | 1/2 |
| Clarification | 1/1 | 1/1 | 0/1 | 1/1 |
| Extra language generations / SDK attempts | 20 / 20 | 15 / 15 | 27 / 27 | 23 / 26 |
| End-to-end p50 / p95 | 74 / 3,726 ms | 69 / 5,979 ms | 2,690 / 8,619 ms | 1,543 / 8,795 ms |

Five language-cache hits occurred in the final 32. Its only HTTP failure was a rate-limited synthesis request, R06. The final reused 20 had three HTTP 503 responses. C18 and C20 were blocked during normalization, C19 during synthesis. C17 completed with an English fallback after rate-limited localization, and C07 completed with a marked English fallback after localization could not be verified. The archived headers for C07 do not identify which invariant or review decision rejected the draft. C13 omitted the conditional-on-class qualification. Ordinary English had zero language-stage invocations. Math kept the same formula, operators, working and original citations.

[32-case response and review](../evaluation/results/multilingual_regression_final_32.json) · [20-case response and review](../evaluation/results/multilingual_regression_final_20.json)

## Protected submission and manual Git steps

Use the protected **main** release for submission. The final experimental branch remains a fast-forward descendant, but it missed material acceptance gates. Keep the branch separate. The checked private GitHub main already points to the protected commit, so a push is unnecessary unless the applicant makes an authorized subsequent change.

Review these commands in the protected checkout before any manual push. The ancestry check should report 0 and 0 for the verified current state.

```powershell
Set-Location 'C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI'
git switch main
git fetch origin
git status --short --branch
git rev-parse HEAD
git rev-list --left-right --count origin/main...main
git push origin main
```

Expected protected HEAD: `a03969b8febc066966cfb1922f4a5a5e652dbcb3`. Do not substitute the experimental branch. Before 11 December 2026, complete the AI disclosure in your own words, grant authorized reviewers private repository access, record and share the 3–5 minute demo, and submit both accessible links. [Applicant checklist](SUBMISSION_CHECKLIST.md) · [Demo sequence](DEMO_SCRIPT.md)
## English verification

| Run | Answers | Citations | HTTP 200 |
| --- | ---: | ---: | ---: |
| Protected historical release | 74/76 | 74/76 | 76/76 |
| Exact final experimental candidate | 67/76 | 68/76 | 68/76 |

Eight changed cases ended in provider HTTP 503 with rate limiting: `DEV-TXT-06`, `HO-TBL-03`, `NL-11`, `NL-12`, `NL-22`, `NL-23`, `P05-SYN-01` and `P05-SYN-02`. The run recorded 17 rate-limit responses over 19 SDK attempts, including transient attempts and the eight terminal failures. No question text was changed in English normalization. All 76 requests used zero language-stage calls. The run did not establish live English parity. [Candidate English capture](../evaluation/results/multilingual_english_final_76.json) · [Protected English capture](../evaluation/results/phase05_5_76_regression.json)

## Runtime, browser and provenance checks

- Candidate: **222 passed, 1 optional native FAISS skip**. Protected checkout: **172 passed, 1 optional native FAISS skip**. Python 3.13 dependency check passed. Application Control still blocks the optional native FAISS import.
- Actual Chrome passed the candidate at **360, 768, and 1440 pixels** for English, grammar tolerance, Bengali math, Banglish clarification, source cards and previews. The visible fallback and localized error paths replayed archived response bodies and statuses. The protected instance's live Figure 7.1.1 crop and zoom also passed.
- A disposable checkout reused the pinned installation and verified local assets. Its protected launcher started `a03969b` on 8001. After switching the **disposable checkout** to `89d22c0`, the candidate launcher declined to reopen that old instance, started on 8002, and reused only the same revision on the next launch. Both temporary instances were closed. The actual protected listeners remained untouched.
- Authenticated GitHub metadata showed a private repository and default branch `main`. The live remote ref and protected checkout both resolve to `a03969b`. The feature branch descends from that commit. Known key formats and the configured credentials were checked against 349 reachable Git blobs.
- Book SHA-256 `0ad5b52fa4b2788ce6e1d288882eab3b000ba5b307be7e7d0881de3834ab954e`. Task sheet SHA-256 `b43a38fb182bb211354c0fb972de816e494524550dd426d6c74ceb325505dd04`. The corpus SHA-256 was `6e27de78dd220b4f236ad0c720e0cc96cc91afe9d01a4742e35330756baab325`. NumPy verification checked 157 vectors at dimension 384. The only whole-question text coincidence in the corpus scan was the book heading “What is machine learning?”, verified in the original PDF. No benchmark material entered the searchable index.
## Fresh independent confirmation

The 20 questions were frozen against `89d22c0` before the first request. The audit compared 237 distinct normalized earlier questions and found no identical form. Some calculation families deliberately use different inputs, and the within-set equivalents share identical gold rules. The expected answers were checked against the original PDF. The exact book, source figures, and dataset hashes used for review did not change.

The hosted portion was paused after sustained rate limits across the serial English and fresh captures, with 48-second cooldowns. In the fresh set `F02`, `F03` and `F04` failed in synthesis and `F06` failed in normalization, each after two rate-limited attempts. `F01` and `F05` completed before the interruption. Four statically identified local routes (`F07`, `F10`, `F11` and `F15`) then ran on the same FastAPI instance with zero provider attempts. Their completion does not change the original failed requests.

| Observed metric | Actual result |
| --- | ---: |
| Executed | **10 of 20** |
| Language detection | **10/10 executed** |
| Requested reply language | **6/10 executed** |
| Facts, citations, and successful HTTP responses | **6/10 each, executed** |
| Equivalent mathematical questions | **3/3 executed** |
| Ambiguity clarification | **2/2 executed** |
| Original anchor and independent gold consistency | **2/2 observed sigmoid pairs** |
| Unsupported question | **Unexecuted** |
| Additional language generations / attempts | **1 / 2** |
| End-to-end latency p50 / p95 | **76 / 1,565 ms among executed requests** |

The three equivalent sigmoid questions preserved `z = -1.75`, the p. 20 formula, and ≈`0.148047198032`. Bengali and Banglish bare-referent questions both requested clarification. The mixed-language loan question preserved the 53k income, 42% debt ratio, audited threshold, and Figure 7.1.1 approval.

Unexecuted IDs are **F08, F09, F12, F13, F14, F16, F17, F18, F19 and F20**. None received an HTTP status or synthetic answer. The partial capture cannot establish full-set accuracy. Even if all ten unexecuted requests had passed requested response language, the maximum would be 16/20, below the 19/20 gate. [Frozen confirmation](../evaluation/multilingual_confirmation_final.json) · [Actual partial capture and review](../evaluation/results/multilingual_confirmation_final.json)

## Acceptance decision

The reused 32 meets the headline language, factual, citation, cross-language, mathematical, abstention and HTTP thresholds on this run. The reused 20 misses requested response language, factual accuracy, citations, consistency, unsupported abstention, and HTTP completion. The fresh set cannot reach the 95% response-language gate after the four observed failures. The English rerun did not establish parity because of provider rate limiting. Deterministic calculation and ambiguity checks passed in the measured cases. These are internal engineering gates. The official task requires grounded English PDF answering with citations, structure-aware extraction, numerical working and honest evaluation. The protected release provides those independently of the optional multilingual experiment.

The protected cross-section demo question has a real, successful archived `P05-SYN-02` response with Table 7.2.1 and Figure 5.5.1. Seven protected local demonstration requests were verified again in this cycle. The current provider quota prevented a fresh cross-section check without adding hosted attempts. Before recording, run the documented live probe and use the answer and evidence actually shown by the current service. No demo video was recorded in this cycle.
