# DocIntel AI

DocIntel AI is an evidence-grounded multimodal PDF intelligence and question answering project for the NidusLab AI Software Engineer Intern Home Task. Phase 01 extracts structured text, tables, vector figure crops, and formulas from the 48-page reference book; Phase 02 adds independently audited tables and formulas, offline visually verified descriptions for all 18 figures (including a deterministic JSON decision tree for Figure 7.1.1), and a structure-aware retrieval-ready knowledge corpus.

## Run locally on Windows

Use Python 3.13 on PATH and open a terminal at the repository root.

PowerShell:

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1
```

Command Prompt:

```bat
scripts\setup.bat
scripts\run.bat
```

The setup scripts create or reuse the Python 3.13 virtual environment and install the packages in `requirements-foundation.txt`. The run scripts use the virtual environment directly and listen on localhost. Use the Command Prompt scripts if your PowerShell policy prevents script execution.

From a second PowerShell or Command Prompt window:

```text
curl.exe --fail http://127.0.0.1:8000/health
.\.venv\Scripts\python.exe -m pytest -v
```

The health check returns HTTP 200 with `{"status":"ok","project":"DocIntel AI"}`. It runs without an API key, a local `.env` file, or PDFs. Stop the server with Ctrl+C.

`requirements.txt` includes planned later-phase dependencies (FAISS, Sentence Transformers, BM25, SymPy, Gemini SDK). Install only `requirements-phase01.txt` after Windows setup when running Phase 01 extraction and Phase 02 chunking. See `.env.example` for configuration placeholders. Store credentials in your local environment or an ignored `.env` file.

## Source documents

Place the originals at these paths before starting ingestion. Both paths are excluded from Git.

- `data/raw/Machine_Learning_Essentials.pdf` is the sole evidence source for chatbot answers.
- `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` defines the assignment and is never indexed.

## Phase 01 extraction & Phase 02 multimodal chunking

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase01.txt
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.chunker --phase01-manifest data/processed/phase01/7a4021f0172eb239/manifest.json --data-root data --verified-dir data/verified --output-dir data
.\.venv\Scripts\python.exe -X utf8 -m pytest -v
```

### Main design choices (Tables, Figures, Formulas, Chunking)

- **Tables (15 tables, 71 rows):** Extracted via pdfplumber horizontal rules and verified column/row guides to preserve exact row-column meaning. Phase 02 independently audited all 15 tables against the PDF (0 semantic errors) and added a reproducible cell-normalization layer in `data/verified/audit_corrections.json` that rejoins 16 discretionary line-wrap hyphens (e.g., `k-nearest neigh-\nbours`, `Interpret-\nability`) for clean search without altering raw Phase 01 JSON/Markdown. Complete tables stay intact as atomic parents, and large tables (> 300 est. tokens) also emit header-preserving linked `table_rows` child chunks.
- **Figures (18 figures):** Rendered from vector PDF pages at 250 DPI so vector plots, diagrams, and decision trees remain crisp. Every crop and original PDF page was directly visually inspected in Phase 02, and structured searchable descriptions are committed offline in `data/verified/figure_descriptions.json` (linked by `content_id` and PNG crop SHA-256) so the app runs without a runtime vision-model API. Figure 7.1.1 (loan decision tree, PDF p. 33) is additionally encoded as a deterministic JSON tree in `data/verified/decision_trees.json`. Figure 3.4.1 explicitly flags the original PDF's overlapping `sweet spot` / `Expected test error` text.
- **Formulas & Worked Examples (29 formulas, 10 worked examples):** Each formula is kept atomic alongside its printed expression, normalized expression, variables, units, restrictions, and surrounding explanation. All 10 worked examples remain indivisible atomic chunks linked to their corresponding formulas.
- **Structure-Aware Chunking:** Ordinary prose and definitions are packed within section boundaries (~250–380 est. tokens, ~40–60 token intra-section sentence overlap), cross-page records retain every contributing physical PDF page, dot-leader `Contents` pages (pp. 3–4) are excluded from the retrieval corpus, and oversized atomic parents (> 450 est. tokens) are paired with compact linked retrieval children for safe BGE embedding in Phase 03.

### What is not implemented yet

Hybrid retrieval (BM25 + FAISS/BGE embeddings), runtime LLM answer generation, the Python mathematical reasoning engine, `POST /ask`, and the web UI are scheduled for Phases 03–05.

### Documentation

- [Extraction guide](docs/PDF_EXTRACTION.md) & [Document inventory](docs/DOCUMENT_INVENTORY.md)
- [Phase 01 report](docs/PHASE_01_REPORT.md) & [Phase 01 handoff](docs/PHASE_01_HANDOFF.md)
- [Independent extraction audit](docs/EXTRACTION_AUDIT.md), [Figure analysis](docs/FIGURE_ANALYSIS.md), [Formula audit](docs/FORMULA_AUDIT.md), & [Chunking report](docs/CHUNKING_REPORT.md)
- [Phase 02 report](docs/PHASE_02_REPORT.md) & [Phase 02 handoff](docs/PHASE_02_HANDOFF.md)
