# DocIntel AI

DocIntel AI is an evidence-grounded multimodal PDF intelligence and question answering project for the NidusLab AI Software Engineer Intern Home Task. Phase 01 provides an offline extraction pipeline for the original reference book and retains the FastAPI health check.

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

`requirements.txt` includes planned later-phase dependencies. Install only `requirements-phase01.txt` after Windows setup when running the extractor. See `.env.example` for configuration placeholders. Store credentials in your local environment or an ignored `.env` file.

## Source documents

Place the originals at these paths before starting ingestion. Both paths are excluded from Git.

- `data/raw/Machine_Learning_Essentials.pdf` is the sole evidence source for chatbot answers.
- `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` defines the assignment.

## Extract the reference book

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase01.txt
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
```

The manifest points to the page inventory, structured records, tables, figure crops, and formula registry. Tables retain row and column relationships. Figures are rendered directly from the page to retain vector graphics. Calculation records distinguish printed expressions and examples from their normalized forms. The extractor uses the verified book edition, and one figure has overlapping labels in the original. Figure descriptions and chatbot answers are pending later phases.

See [the extraction guide](docs/PDF_EXTRACTION.md), [the Phase 01 report](docs/PHASE_01_REPORT.md), and [the handoff](docs/PHASE_01_HANDOFF.md).
