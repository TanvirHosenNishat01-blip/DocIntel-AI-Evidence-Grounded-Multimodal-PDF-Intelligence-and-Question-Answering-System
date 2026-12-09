# Phase 05 final verification

**Status: blocked for submission.** The application, local evaluation and browser flows were verified. The running chatbot has not yet been verified with a live Gemini model. The applicant still needs to confirm their AI disclosure, share private reviewer access, and record and submit the video.

## Baseline, clean install, and regression

The Phase 04 baseline was clean at `c58c1f5c1662eaa0fd97dfa9ead76605210b3702` and passed **139 tests with one native FAISS skip**. The final isolated checkout on Windows used a new CPython 3.13.15 virtual environment, installed the pinned packages, downloaded CPU BGE weights independently, regenerated Phases 01–02, built and verified the NumPy index, and passed **145 tests with one native FAISS skip** in 22.26 seconds. `pip check` passed. The documented launcher served the UI, Swagger, a real loan-tree answer, and its hash-verified figure preview in the clean environment. The final browser smoke test also passed against that checkout.

The first clean checkout changed audited JSON and frozen benchmark hashes through Git's newline conversion. Git attributes now preserve LF for the three audited assets and for the development and held-out datasets. The combined dataset retains the published CRLF bytes. Both original PDF hashes and all historical evaluation artifacts were preserved.

The final 50-question regression scored **46/50 answers and citations** overall. Four requests returned HTTP 503 because Gemini was unconfigured. No live model identifier or latency was available. The two separately frozen synthesis prompts produced one false abstention and one provider-blocked request. Neither result was used for tuning. See [the final test report](../TEST_REPORT.md) for the raw results, sample counts and timings.

## Mandatory task requirements

| NidusLab requirement | Implementation and checks | Observed evidence | Status / limit |
| --- | --- | --- | --- |
| 1. Read the full PDF and preserve its structure | `app/ingestion/pdf_parser.py` and the table/figure extractors. See `test_pdf_readability_and_page_inventory`, `test_table_relationships_and_markdown`, `test_visual_inventory_matches_printed_captions`. | Both originals matched their recorded hashes. Regeneration processed all 48 physical reference pages and yielded 416 validated records and 15 structured tables. | **PASS**. Extraction is specific to the audited edition. |
| 2. Make figures searchable | `data/verified/figure_descriptions.json`, `app/ingestion/multimodal_assets.py`, `test_figure_description_schema_and_complete_inventory`, and browser crop checks. | 18 descriptions loaded and passed crop checksum verification. Browser previews decoded the real Figure 7.1.1 and Figure 8.1.1 crops. | **PASS**. Figure 3.4.1 retains documented source ambiguity. |
| 3. Chunk while keeping complete evidence | `app/ingestion/chunker.py`, `test_atomic_preservation_cross_page_and_metadata`, and token-window tests. | 176 chunks including 15 intact tables, 29 formulas, 10 complete worked examples, and 18 figures. Parent recovery preserved cross-page metadata. | **PASS**. 19 oversized parents use retrieval children for embedding. |
| 4. Embed and retrieve | `app/retrieval/embeddings.py`, `vector_store.py`, `hybrid_search.py`, and `test_real_tokenizer_and_embedding`. | 157 normalized 384-dimensional CPU BGE vectors rebuilt and verified. Token maximum 473 of 512. Dense/BM25 fusion retrieved verified evidence. | **PASS** on the NumPy exact backend. Native FAISS is optional and blocked by policy. |
| 5. Answer with an LLM and cite evidence | `app/reasoning/llm_provider.py`, `grounding.py`, and injected provider validation tests. | Probe reported `provider_unconfigured`. No authorized key or model was set, and live synthesis, live claim fidelity, and live timing remain unverified. | **BLOCKED**. Local routes and mocked provider checks do not establish live LLM behavior. |
| 6. Calculate from book formulas and show working | `app/reasoning/math_engine.py` and `test_all_29_formula_handlers_unseen_valid`. | All 29 handlers covered by automated checks. The browser showed **$179,500** with substituted coefficients and units. | **PASS** for the tested calculations and supported units. |
| 7. Abstain and correct false premises | `app/reasoning/answer_generator.py`, `table_reasoner.py`, and `test_abstention_and_injection_security`. | Browser displayed the canonical refusal with no sources for an unsupported question and corrected the ridge/lasso premise using the table. | **PASS** for local evaluation. Live Gemini abstention and correction remain unverified. |
| 8. Build and validate the FastAPI contract | `app/main.py`, `app/schemas.py`, `test_api_errors_health_and_unsupported`, and Phase 05 preview tests. | Real `/health`, `/ready`, `/ask`, Swagger, safe invalid-input errors, and the separate evidence routes were exercised. | **PASS**. Provider failures remain explicit HTTP errors. |
| 9. Evaluate all five categories and explain genuine mistakes | `evaluation/evaluate.py`, frozen benchmark and scoring spec, [TEST_REPORT](../TEST_REPORT.md), and [failure analysis](FAILURE_ANALYSIS.md). | The 50-case rerun kept failed requests in the denominator. Historical debt comparator, contracted negation, precision and sigmoid parsing failures, causes, and fixes remain archived. | **PASS** for local evaluation. Live LLM accuracy is blocked. |

## Submission deliverables

| Deliverable | Status and evidence |
| --- | --- |
| Mandatory response and citations | **PASS**. Successful body has only `answer` and `sources`. Citations use an allowed type, physical page, section, and table/figure label when applicable. |
| Secret management and evidence isolation | **PASS**. Configuration reads ignored local environment values. Missing credentials are reported without printing secrets. The evidence API matches corpus citations and accepts only registered figure IDs with contained paths and verified checksums. |
| Repository privacy | **PASS for privacy**. An authenticated GitHub metadata read on 9 December showed a private repository with default branch `main`. **BLOCKED for final sharing** until the applicant authorizes push and grants reviewer access. |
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

## Live-provider follow-through

After an authorized key and account-supported model are configured locally, restart the app and run the probe. Then rerun the previously blocked questions and the two separately frozen synthesis prompts. Review actual answers and citations, unsupported-claim behavior, source ambiguity, and provider latency. Keep these runs separate from the archived Phase 04 evaluation.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split all --question-ids DEV-TXT-05 DEV-TXT-06 HO-TXT-04 HO-TBL-03 --base-url http://127.0.0.1:8000 --output data/indexes/live_blocked_cases.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split synthesis --base-url http://127.0.0.1:8000 --output data/indexes/live_synthesis.json
```

## Phase 05.1 addendum (natural language intelligence & dashboard UX)

Starting from checkpoint `d52523dc939f8041280f6418fcac7e767d1ff269`, Phase 05.1 resolved Video Failure A (`"What is ML?"`), Video Failure B (`"Talk about the book."`), and the frozen synthesis false abstention (`P05-SYN-01`), added honest capability status (`Local ready · LLM off` / `Gemini ready`) on `/ready` and `/api/status`, upgraded dashboard readability and Figure Lightbox Zoom, and verified:
- **Automated suite:** **151 passed, 1 skipped** (native FAISS skipped on Windows).
- **50-question regression:** **46/50 (92.0%)** overall, **46/46 (100%)** completed, **40/40** Recall@6, **0/40** false abstentions, `p50 = 42.43 ms`.
- **Frozen synthesis probes (`P05-SYN-01..02`):** False abstentions reduced from `1/2` to **0/2** (both legitimately return `503 provider_unconfigured`).
- **24-question independent NL challenge (`evaluation/phase05_1_nl_challenge.json`):** **19/24 (79.2%)** overall, **19/19 (100%)** completed, **21/21** Recall@6, **0/21** false abstentions, `5` provider-blocked `503`s.
- **Browser smoke (`tests/browser_smoke.cjs`):** Passed in real Chrome at `360 / 768 / 1024 / 1440 px` with zero horizontal overflow, verified Figure Lightbox Zoom, and updated `docs/screenshots/phase05-overview.png`.
- **Live Gemini status:** Still **BLOCKED (`provider_unconfigured`)** — see [docs/LIVE_LLM_VERIFICATION.md](LIVE_LLM_VERIFICATION.md) and [docs/PHASE_05_1_REPORT.md](PHASE_05_1_REPORT.md).

See [the applicant checklist](SUBMISSION_CHECKLIST.md) for remaining release actions.
