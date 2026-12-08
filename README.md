# DocIntel AI

DocIntel AI is an evidence-grounded multimodal PDF intelligence and question answering project for the NidusLab AI Software Engineer Intern Home Task. Phase 00.1 restores the foundation and verifies its FastAPI health check on Windows.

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

`requirements.txt` includes planned later-phase dependencies. See `.env.example` for configuration placeholders. Store credentials in your local environment or an ignored `.env` file.

## Source documents

Place the originals at these paths before starting ingestion. Both paths are excluded from Git.

- `data/raw/Machine_Learning_Essentials.pdf` is the sole evidence source for chatbot answers.
- `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` defines the assignment.

See [the Phase 00.1 recovery report](docs/PHASE_00_RECOVERY_REPORT.md) for verification details.
