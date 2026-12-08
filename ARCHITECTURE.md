# Architecture

FastAPI exposes `GET /health`, `GET /ready`, and `POST /ask`. Offline ingestion and multimodal knowledge-corpus preparation (Phases 01–02) produce hashed, Pydantic-validated local artifacts for retrieval and grounded answering.

- **Ingestion & Multimodal Intelligence (Phases 01–02, implemented):** Extracts text, tables, vector figure crops, and formulas from `Machine_Learning_Essentials.pdf`, verifies figure descriptions and decision trees offline, normalizes table line-wrap hyphens without mutating raw tables, and builds a structure-aware parent-child knowledge corpus with explicit evidence relationships and exact-label lookup.
- **Retrieval (Phase 03):** Combines BM25 over 176 chunks, exact dense search over 157 normalized BGE vectors, exact label lookup, and complete parent expansion. The Windows run used a NumPy inner-product backend after the native FAISS import was blocked.
- **Reasoning and API (Phase 03):** Uses deterministic table comparisons, figure facts, decision-tree paths and audited calculations. Gemini handles structured synthesis when configured. Backend citations come from `chunk.all_citations()`.
- **Evaluation and interface:** Phase 03 includes focused diagnostics. Held-out evaluation and interface changes belong to later phases.

## Phase 00.1 baseline

The Phase 00.1 checkpoint restored the health endpoint, its test, and placeholders for later phases. The service binds to loopback through the Windows launchers. Original PDFs live under the ignored paths `data/raw/` and `docs/task/`, and provider credentials belong in local environment variables or an ignored `.env` file.

## Phase 01–02 offline multimodal document pipeline

```mermaid
flowchart LR
    Book["Local reference PDF (48 pp)"] --> P1["Phase 01: PyMuPDF + pdfplumber extraction"]
    P1 --> Records["416 Pydantic records & 70 hashed artifacts"]
    Records --> Verify["Phase 02: Hash & schema verification"]
    Curated["Committed data/verified/*.json\n(18 figure descriptions, Figure 7.1.1 tree, table/formula audits)"] --> Verify
    Verify --> Chunk["Structure-aware chunker\n(atomic tables/figures/formulas/examples + semantic text)"]
    Chunk --> Corpus["KnowledgeCorpus (176 chunks, 163 relationships, 129 labels)"]
    Corpus --> Reports["Quality report, 4/4 diagnostic checks & Phase 02 manifest"]
```

### Evidence & Citation Invariants

- **Physical page preservation:** Every chunk records all contributing one-based physical PDF pages (`pages: list[int]`) and printed folios; 23 cross-page chunks preserve multi-page provenance intact.
- **Atomic parent + linked child pattern:** Complete tables (15), verified figures (18), formulas (29), and worked examples (10) are never destructively split. Oversized atomic parents (all 18 full figure descriptions and `Table A.1.1`, `> 450` est. tokens) remain whole and link to compact `figure_facts` and header-preserving `table_rows` child chunks (`<= 430` est. tokens) via `parent_chunk_id` and `parent_child` edges.
- **Deterministic public citations:** `chunk.citation()` emits validated `app.schemas.Citation` objects (`section`, `page`, `type`, `label`) directly from backend metadata rather than LLM guesses.
- **Source isolation:** `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` and evaluator gold answers are strictly excluded from ingestion and verified absent by automated tests.

See [PDF_EXTRACTION.md](docs/PDF_EXTRACTION.md), [CHUNKING_REPORT.md](docs/CHUNKING_REPORT.md), and [PHASE_02_HANDOFF.md](docs/PHASE_02_HANDOFF.md).

See [the Phase 03 runtime architecture](docs/RAG_ARCHITECTURE.md) for the index, ranked fusion, evidence selection, provider boundary, and API flow.
