# AI usage

We document every AI tool used across phases, what each tool produced, and genuine mistakes discovered and corrected during engineering.

## Phase 00 & Phase 00.1 recovery

OpenAI Codex authored the Phase 00 scaffold, FastAPI health endpoint, smoke test, Windows scripts, dependency configuration, and initial documentation, and restored the scaffold in Phase 00.1 using local Poppler checks with no external model API calls. See [the recovery report](docs/PHASE_00_RECOVERY_REPORT.md).

## Phase 01

The user provided the phase requirements and the original reference book and task PDFs. OpenAI Codex authored the extraction modules, Pydantic schemas, reference-edition geometry profile, automated tests, and documentation. During Phase 01, Codex rejected the planned PyMuPDF 2.2 pin after seeing it pulled ONNX Runtime and layout extras, choosing PyMuPDF 1.26.7 instead, and fixed an early low-level error on truncated PDFs with an explicit corrupt-input message. See [the Phase 01 report](docs/PHASE_01_REPORT.md).

## Phase 02

Google Antigravity (Gemini 4 Neon) executed the independent Phase 01 audit, direct visual inspection of all 18 figure PNG crops and all 48 original PDF pages, formula and worked-example audits, structure-aware chunking implementation (`app/ingestion/phase02_schemas.py`, `app/ingestion/multimodal_assets.py`, `app/ingestion/chunker.py`), committed verified multimodal assets (`data/verified/*.json`), automated test suite (`tests/test_phase02_multimodal_chunking.py`), and Phase 02 documentation.

### Ideas rejected / design boundaries enforced

- **Rejected runtime vision API dependency & heavyweight tokenizer downloads:** Instead of calling an external vision API at query time or downloading BGE/HuggingFace weights during Phase 02, all 18 figures were directly visually inspected offline and saved in `data/verified/figure_descriptions.json` with crop SHA-256 hashes, and chunking uses a transparent deterministic subword estimator (`deterministic_subword_estimate_v1`) leaving BGE tokenizer verification to Phase 03.
- **Rejected mutating Phase 01 raw tables:** Instead of overwriting Phase 01 extracted table JSON/Markdown to fix line-wrap hyphens, Phase 02 introduced a separate documented normalization registry (`data/verified/audit_corrections.json`) while preserving untouched raw tables inside chunk metadata.

### Genuine AI mistakes caught and fixed in Phase 02

1. **Unhashable Pydantic model in relationship deduplication:** The first implementation of `_build_relationships_and_index()` called `dict.fromkeys()` on a list of `KnowledgeChunk` objects, causing `TypeError: unhashable type: 'KnowledgeChunk'` when running `app.ingestion.chunker`. Found immediately during CLI execution and fixed by deduplicating via `{t.chunk_id: t for t in ...}.values()`.
2. **Benchmark example wording inside curated notes:** During self-audit of the first corpus build (`f99828eca3f48d82`), review of `data/verified/figure_descriptions.json` (Figure 7.1.1) and `data/verified/audit_corrections.json` (`house-price`) caught illustrative mentions of the task benchmark's specific values (`"debt ratio 0.5"` and `"$179,500"`). Both strings were removed so the searchable corpus contains pure source-book knowledge only, the corpus was cleanly regenerated (`289bab1e0d429903`), and `test_exclusion_of_non_reference_documents_and_contents_noise` was tightened to assert neither string appears anywhere in the serialized `knowledge_corpus.json`.

See [the Phase 02 report](docs/PHASE_02_REPORT.md) for complete verification details.

## Phase 03

OpenAI Codex implemented and verified the hybrid retriever, local model and index workflow, deterministic handlers, Gemini integration, FastAPI contract, tests, and handoff. It reused the Phase 02 source audit, descriptions, and decision-tree data. No new external factual sources entered the corpus.

Codex initially chose the newer Transformers 5.27.0 and Sentence Transformers 6.3.0 pins. Actual import exposed a Windows Application Control failure in the additional Rust kernel dependency. The runtime now uses Transformers 4.57.6 and Sentence Transformers 5.2.2, which ran the pinned BGE model on the existing CPU environment. The two attempted native FAISS wheels were also blocked. The runtime reports the exact NumPy fallback and retains the native implementation for a compatible host. Codex used injected Gemini test responses to test the validation boundary and recorded live Gemini as blocked because runtime configuration was absent.

## Phase 04

Google Antigravity executed the independent baseline verification, live Gemini credential probe (`BLOCKED: provider_unconfigured`), 50-question source-verified benchmark construction (`30` dev + `20` frozen held-out), 5-strategy retrieval ablation, controlled dev parameter sweep, independent 29-formula/grounding/security/performance audits, principled dev-driven fixes, one-shot frozen held-out evaluation, 66 new automated tests (`tests/test_phase04_evaluation.py`), and Phase 04 audit documentation.

### Genuine AI mistakes caught and fixed during Phase 04

1. **Table numeric-row collision during dev optimization:** After stripping parenthetical units (`"Price ($1000)"` -> `"price"`) in `app/reasoning/table_reasoner.py`, running the full Phase 03 test suite immediately caught a regression where bare numeric row ID `"5"` in `Table 1.2.1` collided with `"5 years old"` in `"House-price model: 70 m², 5 years old. Price?"`. Fixed via `_row_matches()` requiring the key column header adjacent to purely numeric row IDs (e.g., `"house 3"`).
2. **Dead key reference in initial `evaluation/evaluate.py`:** Early run of `evaluate.py` raised `KeyError: 'expected_label'` on an unused list comprehension line; removed immediately and re-verified on live HTTP runs.
3. **Phase 03 baseline defects independently uncovered and fixed:** `_definition()` failed on 13 of 49 numbered definitions due to single-newline metadata headers; `figure_reasoner.py` missed operator-qualified debt ratios and contracted guarantor negations; `math_engine.py` missed plural `"are"` and `"sigmoid of X"` and unchecked `variance` `mean_value`; `grounding.py` lacked sentence-level claim verification; `_plausibly_relevant()` allowed out-of-book proper-noun queries through on single incidental words.

See [TEST_REPORT.md](TEST_REPORT.md), [docs/FAILURE_ANALYSIS.md](docs/FAILURE_ANALYSIS.md), and [docs/PHASE_04_REPORT.md](docs/PHASE_04_REPORT.md).

## Phase 05

OpenAI Codex Desktop integrated the existing chatbot with the plain HTML/CSS/JavaScript interface, added verified citation previews and response telemetry, and authored the browser and evidence tests and final documentation. Codex exercised clean Windows installation, ran the real localhost UI and regression checks, and captured the screenshots from Chrome. Live Gemini generation was unavailable because no authorized runtime key or model was configured.

The first clean checkout exposed a reproducibility mistake. Earlier work depended on byte hashes without preserving the relevant newline styles in Git. Windows checkout converted the audited assets and some benchmark datasets to CRLF, which changed corpus identity and failed the frozen dataset check. Codex added path-specific Git attributes and verified the original byte hashes. An early browser assertion also looked for wording the saved MLP description did not use. It now checks the source-specific result of 46 learned parameters. See [the final verification report](docs/FINAL_VERIFICATION_REPORT.md).

### Phase 05.1

Google Antigravity executed the targeted natural-language intelligence and UX polish phase: diagnosed and fixed Video Failure A (`"What is ML?"`), Video Failure B (`"Talk about the book."`), and the frozen synthesis false abstention (`P05-SYN-01`); added `app/retrieval/query_understanding.py` (book-verified abbreviation expansion and overview/chapter summary routing), plural exact-label matching, raw-token corpus vocabulary, capability status in `/ready` and `/api/status`, a user-friendly dashboard upgrade (honest capability status, structured DOM-only typography, wider evidence panel, Figure Lightbox Zoom, 6 balanced suggestions), a 24-question independent NL challenge set, 6 new automated tests (`tests/test_phase05_1_nl.py`), and responsive Chrome browser verification (`360/768/1024/1440 px`).

#### Genuine mistakes caught and fixed during Phase 05.1
1. **Abbreviation expansion breaking exact table row `"Kernel SVM"` (`NL-14`):** Expanding `"SVM"` -> `"support vector machine"` before calling `table_answer()` caused `"Kernel SVM"` to miss Table A.1.1's literal `"Kernel SVM"` row. Fixed by trying `table_answer(question, chunk)` first and falling back to `table_answer(normalized_q, chunk)`.
2. **Abbreviation expansion breaking `Definition 5.3.4 (ROC curve)`:** Expanding `"ROC curve"` in `_definition()` without also comparing against the unexpanded/expanded definition title caused `test_all_49_numbered_definitions_are_locally_matchable` to fail on `ROC curve`. Fixed by matching both raw and expanded forms against both raw and expanded definition titles.
3. **360 px mobile header horizontal overflow:** Making the runtime status badge visible at `360 px` caused `browser_smoke.cjs` to fail `scrollWidth <= innerWidth`. Fixed with `flex-wrap: wrap`, compact status pill sizing, and `overflow-wrap: anywhere` on `.answer-math`, then re-verified `PASS` in real Chrome across `360/768/1024/1440 px`.

### Phase 05.2

The applicant reported configuring and independently probing `gemini-3.5-flash-lite`. OpenAI Codex verified the same model against the running FastAPI app, added provider metrics, refined the synthesis prompt, ran the regression suites, checked the eleven previously blocked cases against the reference PDF, and wrote the release documentation. Gemini generated runtime drafts from retrieved reference-book evidence. Python retained exact quote and numeric checks and assembled the public citations.

In the live audit, Gemini included internal evidence IDs in an answer. Their numbers tripped the numerical-claim check. It also quoted a list of algorithms without the row context that connected it to supervised learning. Codex used the rejected responses to clarify the prompt and retained the recorded failures as evidence. The applicant’s editing, review, and personal decision about an AI suggestion remain for the applicant to confirm. [Release audit](docs/PHASE_05_2_REPORT.md)

### Phase 05.3

OpenAI Codex audited the existing question sets and Git history, read the original reference PDF and task specification, authored and froze the new questions and rubric, performed semantic review against the original PDF, and implemented scoped fixes with regression tests. Gemini generated live application drafts. AI semantic judgments and automated diagnostics are recorded separately. The applicant's personal review or authorship can only be confirmed by the applicant. [Unseen evaluation method](docs/UNSEEN_QUESTION_STRESS_TEST.md)

The first sequential evaluation hit the provider's rate limit. Codex retained the failed requests and paced later runs. The audit also exposed consequential mistakes, including a response that calculated a prediction when the question asked for a signed residual and a single table cell returned for a two-part diagnosis. [Failure analysis](docs/FAILURE_ANALYSIS.md)

### Phase 05.4

OpenAI Codex reviewed the original PDFs, classified archived failures, captured ten new Gemini drafts for comparison, implemented and tested scoped reasoning changes, and assessed the final frozen confirmation through FastAPI. The earlier rejected drafts were unavailable. The replay provides evidence about reproducible failure patterns. Codex performed the semantic evaluation. [Grounding review](docs/GROUNDING_REJECTION_ANALYSIS.md)

### Phase 05.5

OpenAI Codex compared archived results with live baseline replays, read the original task PDF and relevant book pages, implemented the scoped math and grounding changes, and prepared tests and release documentation. Codex authored and froze 12 sanity questions and audited their responses against the PDF. Gemini generated the live application drafts. The replay reproduced malformed abstention fields, omitted table context and an invalid numeric binding. Archive gaps limited attribution for one historical rejection. [Phase 05.5 verification](docs/PHASE_05_5_FINAL_RELEASE_REPORT.md)

### Experimental multilingual support

Codex implemented and tested an experimental Bengali and Banglish layer, authored the frozen multilingual evaluation, and reviewed the live results against the original PDF. Gemini provided optional structured normalization, grounded English synthesis, and Bengali translation with a separate equivalence judgment. Codex reviewed the captured outputs as an AI reviewer. [Multilingual evaluation](docs/MULTILINGUAL_EVALUATION_REPORT.md)

### Final multilingual correction cycle

Codex audited the original PDF and historical failure captures, implemented the scoped cache, glossary and provider safeguards, then froze the fresh evaluation before running it. Gemini provided live synthesis, normalization and translation. Codex reviewed the outputs as an AI reviewer. The translation audit identified the prior loss of the divergence distinction and records a direct live probe of the corrected phrase. [Technical fidelity audit](docs/TRANSLATION_FIDELITY_AUDIT.md)

### Final release verification

Codex performed the final release audit, added the ambiguity and bounded localization changes, authored the frozen final confirmation, and checked the live results against the original PDF. Gemini provided the live English synthesis, normalization, translation, and semantic review when invoked. Codex manually inspected the outputs as an AI reviewer. The disclosure still requires the applicant's own account of personal implementation and review. [Final release audit](docs/FINAL_MULTILINGUAL_RELEASE_REPORT.md)

### Applicant confirmation before submission

- Confirm the actual Google Antigravity model names and reasoning variants used in Phases 02 and 04. Phase 02 records Gemini 4 Neon. The Phase 04 project history identifies Antigravity without establishing an exact model variant. List Gemini 4 Neon High, Claude Opus 5.5 Medium, or another tool only if you actually used it.
- State which code and documents you personally wrote or changed and which answers, figures, tables and calculations you independently checked. The project record documents AI-produced modules and automated checks. Your own review belongs here after you perform it.
- Name one AI suggestion you personally rejected and explain why. Earlier engineering notes list decisions such as preserving the original table JSON and using saved figure descriptions instead of a runtime vision API. Use one of those only if it reflects your own decision.
- Read the attribution and observed-error notes above, then put your verified account in your own words before submission.
