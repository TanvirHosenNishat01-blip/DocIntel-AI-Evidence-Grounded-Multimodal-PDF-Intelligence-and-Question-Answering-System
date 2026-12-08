# Architecture

The current FastAPI service exposes `GET /health`.

- **Ingestion** will extract text, tables, figures, and formulas from the Machine Learning Essentials PDF and retain page references in chunks.
- **Retrieval** will combine BM25 keyword search with embedding similarity using a local FAISS index.
- **Reasoning** will generate answers grounded in retrieved evidence, cite PDF pages, and use targeted math or figure reasoning where needed.
- **Evaluation** will measure answer correctness and evidence grounding using questions and expected references.
- **Interface** will eventually let users submit questions and inspect the cited evidence.

## Phase 00.1 baseline

The Phase 00.1 checkpoint restored the health endpoint, its test, and placeholders for later phases. The service binds to loopback through the Windows launchers. Original PDFs live under the ignored paths `data/raw/` and `docs/task/`, and provider credentials belong in local environment variables or an ignored `.env` file.

## Phase 01 extraction

```mermaid
flowchart LR
    Book["Local reference PDF"] --> Profile["Validate SHA-256 and open the 48 pages"]
    Profile --> Text["PyMuPDF blocks and source hierarchy"]
    Profile --> Table["pdfplumber glyphs and verified table grids"]
    Profile --> Figure["PyMuPDF vector-page crops"]
    Text --> Formula["Source-linked calculation registry"]
    Table --> Formula
    Text --> Schema["Pydantic records and page inventory"]
    Table --> Schema
    Figure --> Schema
    Formula --> Schema
    Schema --> Manifest["Local manifest and hashed artifacts"]
```

Source regions preserve physical pages, printed folios, and coordinates. Numbered displays, tables, and figures use their own records. Continuations preserve a source region per contributing page. Public citations use physical pages and the printed table or figure number where applicable. Formula normalizations are data for later calculator design. The document pipeline runs independently of FastAPI. See [the extraction guide](docs/PDF_EXTRACTION.md).
