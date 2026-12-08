# Architecture

FastAPI exposes `GET /health`, `GET /ready`, and `POST /ask`. Offline ingestion and multimodal knowledge-corpus preparation (Phases 01–02) produce hashed, Pydantic-validated local artifacts for retrieval and grounded answering.

- **Ingestion & Multimodal Intelligence (Phases 01–02, implemented):** Extracts text, tables, vector figure crops, and formulas from `Machine_Learning_Essentials.pdf`, verifies figure descriptions and decision trees offline, normalizes table line-wrap hyphens without mutating raw tables, and builds a structure-aware parent-child knowledge corpus with explicit evidence relationships and exact-label lookup.
- **Retrieval (Phases 03–04):** Combines BM25 over 176 chunks, exact dense search over 157 normalized BGE vectors (`search_scored()` exposing top cosine similarity), exact label lookup, complete parent expansion, and precomputed corpus vocabulary for relevance gating. The Windows run uses the verified NumPy exact inner-product backend after native FAISS DLLs were blocked by Application Control.
- **Reasoning, Grounding, and API (Phases 03–04):** Uses deterministic local handlers for all 49 numbered definitions, unit-aware table lookups (with key-header binding on numeric row IDs), figure facts, operator- and contraction-aware Figure 7.1.1 decision-tree traversal, and 29 audited Decimal formula handlers (including `variance` mean consistency validation). Gemini handles structured synthesis when configured; `validated_support()` enforces exact verbatim quotes, numeric grounding, and sentence-level claim overlap. Backend citations come exclusively from `chunk.all_citations()`.
- **Evaluation and interface (Phase 04):** Independent 50-question benchmark (`30` dev + `20` frozen held-out), 5-strategy retrieval ablation, dev parameter sweep, security/hallucination/math/performance audits, and `139` passing automated tests. Live Gemini synthesis remains blocked pending credentials; UI polish belongs to Phase 05.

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
