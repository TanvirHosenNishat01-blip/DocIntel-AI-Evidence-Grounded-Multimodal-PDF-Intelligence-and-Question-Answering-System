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
