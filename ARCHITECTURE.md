# Architecture

The current FastAPI service exposes `GET /health`. Offline ingestion and multimodal knowledge-corpus preparation (Phases 01–02) run independently of FastAPI and produce hashed, Pydantic-validated local artifacts for downstream retrieval and grounded answering.

- **Ingestion & Multimodal Intelligence (Phases 01–02, implemented):** Extracts text, tables, vector figure crops, and formulas from `Machine_Learning_Essentials.pdf`, verifies figure descriptions and decision trees offline, normalizes table line-wrap hyphens without mutating raw tables, and builds a structure-aware parent-child knowledge corpus with explicit evidence relationships and exact-label lookup.
- **Retrieval (Phase 03, planned):** Will combine BM25 keyword search (over all 176 chunks) with dense BGE embedding similarity in a local FAISS index (over the 157 chunks within the safe token budget, expanding linked child hits back to their atomic parent records) plus exact-label lookup.
- **Reasoning (Phase 04, planned):** Will generate answers grounded strictly in retrieved evidence, cite physical PDF pages via `chunk.citation()`, traverse structured decision trees deterministically, and compute verified formulas in Python.
- **Evaluation & Interface (Phase 05, planned):** Will evaluate 20+ multi-category questions and expose `POST /ask` plus a lightweight inspection interface.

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
