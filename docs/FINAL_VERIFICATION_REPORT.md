# DocIntel AI release verification

## Submission verification · 11 December 2026

A fresh authenticated GitHub clone of `main` at `5406f6a` was tested on Windows with Python 3.13.15 and a new `.venv`. With the reference PDF absent, the launcher reported its required path and exited with code 1. The first install selected `regex` 2026.12.10 and scikit-learn 1.10.0. Windows Application Control blocked both native imports even though `pip check` passed. The release pins the previously verified `regex` 2026.12.6 and scikit-learn 1.9.1 wheels. The launcher then passed with the Windows policy in place.

- With the original 48-page PDF present, the launcher built 176 chunks, downloaded BGE, and built and verified a NumPy index of 157 vectors. The isolated clone had no `.env`.
- `/health` and `/ready` returned HTTP 200. The API contract, definition (page 5), table (page 47), decision tree (page 33), house-price calculation (page 16), abstention, and cited evidence previews passed over HTTP. A synthesis-only question returned the expected HTTP 503 without credentials.
- Chrome passed the browser smoke at widths of 360, 768, 1024, and 1440 pixels. The isolated install passed `pip check` and 172 automated tests. One optional native FAISS test was skipped under Windows Application Control. The experimental multilingual branch passed 222 tests with the same skip.
- The configured local checkout separately answered a live cross-validation question with Gemini 3.5 Flash-Lite in one provider request. It returned HTTP 200 and cited Sections 5.1 and 5.2 on physical pages 24–25.
- GitHub confirmed a private repository with `main` as default. Review of the tracked branch tips found neither original PDF nor any match for the checked credential patterns. GitHub reported zero direct non-owner collaborators and zero pending invitations.
- The Vercel homepage returned HTTP 200 and `/ready` returned HTTP 503 because retrieval assets were unavailable. Reviewers can use the [verified Windows setup](../README.md#set-up-on-windows).

```powershell
cmd.exe /d /c 'call "Open DocIntel AI.bat" -NoBrowser < NUL'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
```

Reviewer access, the accessible demo video, and the applicant's personal AI disclosure are tracked in the [submission checklist](SUBMISSION_CHECKLIST.md).

## Phase 05.5 selected release

The verified application checkpoint is `aeb345bee7cb190d6060d8fa1cc6f69c758ef1f9`. Live Gemini, exact API schema, source retrieval, table and figure answers, local mathematical working, abstention, original PDF fingerprints, the NumPy index and Chrome smoke checks passed. The full automated run passed **172 tests** with one optional native FAISS skip. The selected application was verified at **127.0.0.1:8774** after Windows command policy blocked replacing the older listener on port 8000. [Current release report](PHASE_05_5_FINAL_RELEASE_REPORT.md)

The historical verification returned **74/76 answers**, **74/76 citations** and **76/76 HTTP 200**. The separate sanity check recorded **7/12 answers**, **9/12 citations** and **10/12 HTTP 200** with two provider failures. The previous untouched **60%** result remained below internal reliability targets. [Applicant checklist](SUBMISSION_CHECKLIST.md)

## Phase 05.4 technical verification

The exact API, original source fingerprints, persistent index and browser workflows passed verification. The untouched confirmation reached **60%** for both strict answer and citation correctness, below the internal reliability targets. Applicant disclosure, reviewer access and the recorded demo remain external submission steps. [Phase 05.4 verification](PHASE_05_4_REPORT.md)

## Phase 05.3 reliability addendum

The core application and historical release regression were verified again. The independent confirmation scored 14/20 strict answers and 16/20 citations. That falls below the project's internal unseen-answer and citation targets. External submission still requires applicant disclosure, private reviewer access and a demo. [Phase 05.3 audit](PHASE_05_3_REPORT.md)

**Technical verification passed. External submission is pending.** Phase 05.2 verified `gemini-3.5-flash-lite`, 76 successful HTTP requests, both synthesis probes, 74/76 answer accuracy, and 74/76 citation correctness. The applicant still needs to confirm the AI disclosure, provide private repository access, and record and submit the demo. [Phase 05.2 audit](PHASE_05_2_REPORT.md) · [Submission checklist](SUBMISSION_CHECKLIST.md)

## Historical clean install and baseline

The Phase 04 baseline was clean at `c58c1f5c1662eaa0fd97dfa9ead76605210b3702` and passed **139 tests with one native FAISS skip**. The final isolated checkout on Windows used a new CPython 3.13.15 virtual environment, installed the pinned packages, downloaded CPU BGE weights independently, regenerated Phases 01–02, built and verified the NumPy index, and passed **145 tests with one native FAISS skip** in 22.26 seconds. `pip check` passed. The documented launcher served the UI, Swagger, a real loan-tree answer, and its hash-verified figure preview in the clean environment. The final browser smoke test also passed against that checkout.

The first clean checkout changed audited JSON and frozen benchmark hashes through Git's newline conversion. Git attributes now preserve LF for the three audited assets and for the development and held-out datasets. The combined dataset retains the published CRLF bytes. Both original PDF hashes and all historical evaluation artifacts were preserved.

The pre-Gemini 50-question regression scored **46/50 answers and citations** overall. Four requests returned HTTP 503 because Gemini was unconfigured. The Phase 05 frozen synthesis run produced one false abstention and one provider-blocked request. [Historical test results](../TEST_REPORT.md)

## Mandatory task requirements

| NidusLab requirement | Implementation and checks | Observed evidence | Status / limit |
| --- | --- | --- | --- |
| 1. Read the full PDF and preserve its structure | `app/ingestion/pdf_parser.py` and the table/figure extractors. See `test_pdf_readability_and_page_inventory`, `test_table_relationships_and_markdown`, `test_visual_inventory_matches_printed_captions`. | Both originals matched their recorded hashes. Regeneration processed all 48 physical reference pages and yielded 416 validated records and 15 structured tables. | **PASS**. Extraction is specific to the audited edition. |
| 2. Make figures searchable | `data/verified/figure_descriptions.json`, `app/ingestion/multimodal_assets.py`, `test_figure_description_schema_and_complete_inventory`, and browser crop checks. | 18 descriptions loaded and passed crop checksum verification. Browser previews decoded the real Figure 7.1.1 and Figure 8.1.1 crops. | **PASS**. Figure 3.4.1 retains documented source ambiguity. |
| 3. Chunk while keeping complete evidence | `app/ingestion/chunker.py`, `test_atomic_preservation_cross_page_and_metadata`, and token-window tests. | 176 chunks including 15 intact tables, 29 formulas, 10 complete worked examples, and 18 figures. Parent recovery preserved cross-page metadata. | **PASS**. 19 oversized parents use retrieval children for embedding. |
| 4. Embed and retrieve | `app/retrieval/embeddings.py`, `vector_store.py`, `hybrid_search.py`, and `test_real_tokenizer_and_embedding`. | 157 normalized 384-dimensional CPU BGE vectors rebuilt and verified. Token maximum 473 of 512. Dense/BM25 fusion retrieved verified evidence. | **PASS** on the NumPy exact backend. Native FAISS is optional and blocked by policy. |
| 5. Answer with an LLM and cite evidence | `app/reasoning/llm_provider.py`, `grounding.py`, and live HTTP evaluation. | Gemini produced 11 accepted responses. Both synthesis probes had the required citations. The 76-case citation score was 74/76. | **PASS** for the observed live routes. Book-wide coverage and citation-target mismatches remain. |
| 6. Calculate from book formulas and show working | `app/reasoning/math_engine.py` and `test_all_29_formula_handlers_unseen_valid`. | All 29 handlers covered by automated checks. The browser showed **$179,500** with substituted coefficients and units. | **PASS** for the tested calculations and supported units. |
| 7. Abstain and correct false premises | `app/reasoning/answer_generator.py`, `table_reasoner.py`, and `test_abstention_and_injection_security`. | All 13 unsupported cases abstained, including two Gemini cases. The live table route corrected the Ridge/Lasso premise with Table 3.5.1. | **PASS** on the tested cases. |
| 8. Build and validate the FastAPI contract | `app/main.py`, `app/schemas.py`, `test_api_errors_health_and_unsupported`, and Phase 05 preview tests. | Real `/health`, `/ready`, `/ask`, Swagger, safe invalid-input errors, and the separate evidence routes were exercised. | **PASS**. Provider failures remain explicit HTTP errors. |
| 9. Evaluate all five categories and explain genuine mistakes | `evaluation/evaluate.py`, frozen scoring, and the test report. | The 50-case suite has ten items per category. The release ran all 76 questions and reported every score. The source audit explains remaining answer gaps and a citation-target mismatch. | **PASS**. [Test report](../TEST_REPORT.md) · [Source audit](PHASE_05_2_REPORT.md) |

## Submission deliverables

| Deliverable | Status and evidence |
| --- | --- |
| Mandatory response and citations | **PASS**. Successful body has only `answer` and `sources`. Citations use an allowed type, physical page, section, and table/figure label when applicable. |
| Secret management and evidence isolation | **PASS**. Configuration reads ignored local environment values. Missing credentials are reported without printing secrets. The evidence API matches corpus citations and accepts only registered figure IDs with contained paths and verified checksums. |
| Repository privacy | **PASS for privacy**. An authenticated GitHub metadata read on 9 December showed a private repository with default branch `main`. The applicant checklist tracks reviewer access. |
| README and architecture | **PASS**. Setup instructions were exercised in an isolated Windows checkout and environment, and the diagram describes the implemented runtime. |
| Test report | **PASS**. Historical outputs and the final run are available with expected and actual answers, expected and returned sources, failures and latency. |
| AI disclosure | **BLOCKED for applicant confirmation**. Engineering provenance and observed errors are recorded. The applicant must confirm personal changes, review, and a personally rejected AI suggestion. |
| Demo video | **BLOCKED for recording and sharing**. The [3–5 minute script](DEMO_SCRIPT.md) uses verified UI actions. No video was recorded or uploaded. |

## Browser and evidence

The Playwright smoke test used installed Chrome and real HTTP requests against Uvicorn. At 360, 768, 1024 and 1440 pixels it checked that the document had no horizontal overflow, drawers opened and closed, and focus was visible after resetting the chat. It checked loading, duplicate prevention, Enter and Shift+Enter, real clipboard copy, and retry into the same conversation turn. A rendering-only injected response verified that markup displays as text. Browser automation used actual server responses for the screenshots and functional answers.

- Tracked screenshot `docs/screenshots/phase05-overview.png` shows the empty homepage.
- Local screenshots under `docs/screenshots/local/` show the table, loan figure, calculation, abstention and mobile layout. The folder is ignored to avoid redistributing source material.
- The optional [browser smoke test](../tests/browser_smoke.cjs) can be rerun with Playwright installed outside the repository and an installed Chrome.

```powershell
$browserTools = Join-Path $env:TEMP 'docintel-browser-tests'
npm.cmd install --prefix $browserTools --no-audit --no-fund playwright
$env:PLAYWRIGHT_MODULE = Join-Path $browserTools 'node_modules/playwright'
$env:DOCINTEL_URL = 'http://127.0.0.1:8000'
node tests/browser_smoke.cjs
```

## Live-provider reproducibility

The probe and full-run commands, safe timing measurements, retry behavior, and original PDF review are recorded with the release artifacts. [Live verification commands](LIVE_LLM_VERIFICATION.md) · [Performance report](PERFORMANCE_REPORT.md)

## Phase 05.1 addendum (natural language intelligence & dashboard UX)

Starting from checkpoint `d52523dc939f8041280f6418fcac7e767d1ff269`, Phase 05.1 resolved Video Failure A (`"What is ML?"`), Video Failure B (`"Talk about the book."`), and the frozen synthesis false abstention (`P05-SYN-01`), added honest capability status (`Local ready · LLM off` / `Gemini ready`) on `/ready` and `/api/status`, upgraded dashboard readability and Figure Lightbox Zoom, and verified:
- **Automated suite:** **151 passed, 1 skipped** (native FAISS skipped on Windows).
- **50-question regression:** **46/50 (92.0%)** overall, **46/46 (100%)** completed, **40/40** Recall@6, **0/40** false abstentions, `p50 = 42.43 ms`.
- **Frozen synthesis probes (`P05-SYN-01..02`):** False abstentions reduced from `1/2` to **0/2** (both legitimately return `503 provider_unconfigured`).
- **24-question independent NL challenge (`evaluation/phase05_1_nl_challenge.json`):** **19/24 (79.2%)** overall, **19/19 (100%)** completed, **21/21** Recall@6, **0/21** false abstentions, `5` provider-blocked `503`s.
- **Browser smoke (`tests/browser_smoke.cjs`):** Passed in real Chrome at `360 / 768 / 1024 / 1440 px` with zero horizontal overflow, verified Figure Lightbox Zoom, and updated `docs/screenshots/phase05-overview.png`.
- **Historical Gemini status:** Blocked at Phase 05.1 with `provider_unconfigured`. [Phase 05.1 report](PHASE_05_1_REPORT.md)

See [the applicant checklist](SUBMISSION_CHECKLIST.md) for remaining release actions.
