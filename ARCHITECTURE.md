# Planned architecture

The current FastAPI service exposes `GET /health`.

- **Ingestion** will extract text, tables, figures, and formulas from the Machine Learning Essentials PDF and retain page references in chunks.
- **Retrieval** will combine BM25 keyword search with embedding similarity using a local FAISS index.
- **Reasoning** will generate answers grounded in retrieved evidence, cite PDF pages, and use targeted math or figure reasoning where needed.
- **Evaluation** will measure answer correctness and evidence grounding using questions and expected references.
- **Interface** will eventually let users submit questions and inspect the cited evidence.

## Phase 00.1 baseline

The recovered repository keeps the health endpoint and test from Phase 00. The ingestion, retrieval, reasoning, static interface, and evaluation files are placeholders for subsequent phases. The service binds to loopback through the Windows launchers. Original PDFs live under the ignored paths `data/raw/` and `docs/task/`, and provider credentials belong in local environment variables or an ignored `.env` file.
