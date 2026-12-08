# DocIntel AI

DocIntel AI is an evidence-grounded PDF Q&A service for the NidusLab AI Software Engineer Intern Home Task. It retrieves from the 48-page reference book using local BGE embeddings, BM25, and exact labels. It answers structured questions with local definitions, tables, figure descriptions, decision trees, and Python calculations. Gemini handles evidence-grounded synthesis.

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

Install `requirements-phase01.txt` for extraction and corpus generation. For `/ask` install the Phase 03 runtime and build the index as described below. Store credentials in your local environment or an ignored `.env` file. See `.env.example` for supported settings.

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

## Phase 03 chatbot

After the Windows bootstrap and corpus generation above, run from the repo root:

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase03.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store build
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\scripts\run.ps1
```

The index build downloads the pinned public model to the ignored local cache on its first run. The API loads the cache and index on the first `/ready` or `/ask` request. Use the corpus manifest path printed by Phase 02 if it differs from the default. The supplied launcher binds to `127.0.0.1:8000`. Visit `/docs` for Swagger.

```powershell
$body = @{ question = 'Which algorithms are slow to scale to big data?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType 'application/json' -Body $body
.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase03_diagnostics --output data/indexes/phase03/diagnostics.json
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
```

For synthesis, configure both an authorized `GEMINI_API_KEY` and a supported `GEMINI_MODEL`. Run `.\.venv\Scripts\python.exe -X utf8 -m evaluation.phase03_diagnostics --probe-gemini` to check access. Provider-free routes use the same local corpus and API. The documented Windows run used NumPy exact search because Application Control blocked native FAISS. On a compatible host use `VECTOR_BACKEND=faiss` and `app.retrieval.vector_store rebuild`.

Live Gemini behavior and native FAISS persistence remain unverified on this host (`GEMINI_API_KEY` / `GEMINI_MODEL` unavailable; native FAISS DLL blocked by Windows Application Control).

## Phase 04 independent evaluation & reliability audit

Phase 04 built a 50-question source-verified benchmark frozen into a 30-question development split (`evaluation/dev_questions.json`) and a 20-question frozen held-out split (`evaluation/heldout_questions.json`), plus a reproducible evaluation runner (`evaluation/evaluate.py`):

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode ablation --split dev
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split dev --base-url http://127.0.0.1:8000
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split heldout --base-url http://127.0.0.1:8000
.\.venv\Scripts\python.exe -X utf8 -m pytest -v -ra
```

- **Development split (`n=30`):** Improved live HTTP accuracy from `17/30` (56.67%) overall / `17/21` (80.95%) completed to `28/30` (93.33%) overall / `28/28` (100.00%) completed (`2` legitimate prose-synthesis questions remain `503 provider_unconfigured`).
- **Frozen held-out split (`n=20`, evaluated once after code freeze):** `18/20` (90.00%) overall, `18/18` (100.00%) on completed HTTP 200, `18/18` (100.00%) citation accuracy, `0/16` (0.00%) false abstentions, retrieval `R@1 = 0.875 / R@3 = 1.000 / R@6 = 1.000 / MRR = 0.9375`.
- **Automated tests:** `139 passed, 1 skipped` (native FAISS test skipped on Windows).

### Documentation

- [Test & Evaluation Report](TEST_REPORT.md) & [Failure Analysis](docs/FAILURE_ANALYSIS.md)
- [Retrieval Evaluation](docs/RETRIEVAL_EVALUATION.md), [Hallucination Audit](docs/HALLUCINATION_AUDIT.md), [Mathematical Validation](docs/MATHEMATICAL_VALIDATION.md), [Security Audit](docs/SECURITY_AUDIT.md), & [Performance Report](docs/PERFORMANCE_REPORT.md)
- [Phase 04 Report](docs/PHASE_04_REPORT.md) & [Phase 04 Handoff](docs/PHASE_04_HANDOFF.md)
- [Extraction guide](docs/PDF_EXTRACTION.md) & [Document inventory](docs/DOCUMENT_INVENTORY.md)
- [Phase 01 report](docs/PHASE_01_REPORT.md) & [Phase 01 handoff](docs/PHASE_01_HANDOFF.md)
- [Independent extraction audit](docs/EXTRACTION_AUDIT.md), [Figure analysis](docs/FIGURE_ANALYSIS.md), [Formula audit](docs/FORMULA_AUDIT.md), & [Chunking report](docs/CHUNKING_REPORT.md)
- [Phase 02 report](docs/PHASE_02_REPORT.md) & [Phase 02 handoff](docs/PHASE_02_HANDOFF.md)
- [Phase 03 report](docs/PHASE_03_REPORT.md), [API reference](docs/API_REFERENCE.md), and [Phase 03 handoff](docs/PHASE_03_HANDOFF.md)
