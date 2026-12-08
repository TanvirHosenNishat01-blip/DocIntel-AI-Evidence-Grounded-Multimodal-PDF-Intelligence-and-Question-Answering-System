# Phase 00.1 repository recovery

Verified on 8 December 2026 (Asia/Dhaka).

## Repository and scaffold

- Checkout: `C:/Users/TANVIR HOSEN NISHAT/Projects/DocIntel-AI`, branch `main` tracking `origin/main`. Initial state was clean at `689bf33e1baaf19b67c2d4d6ba1b19f082d339dc`, with `LICENSE` as the sole tracked file.
- `origin` matches the [expected GitHub repository](https://github.com/TanvirHosenNishat01-blip/DocIntel-AI-Evidence-Grounded-Multimodal-PDF-Intelligence-and-Question-Answering-System). `git ls-remote --exit-code origin HEAD` returned the initial commit. Git Credential Manager supplied the stored credential, and authenticated requests to GitHub's user and repository APIs succeeded for `TanvirHosenNishat01-blip`.
- Recovered all 51 files from `Documents/Codex/2026-12-08/files-pasted-by-the-user-phase/outputs/DocIntel-AI-Phase-00.zip`. ZIP CRC checks passed. Files were created exclusively at missing paths, preserving the existing license and Git metadata. The recovered paths include `app/ingestion/`, `app/retrieval/`, `app/reasoning/`, `app/static/`, `data/`, `evaluation/`, `tests/`, `scripts/`, and `docs/`. Phase 00 reports are historical.
- Checkpoint message is `chore: complete Phase 00 repository recovery and environment verification`. Use `git log -1 --format=%H` on the checkpoint to obtain its full hash. No remote push was performed.

## Windows environment and execution

| Check | Actual result |
| --- | --- |
| Python | CPython 3.13.15 AMD64 from PATH. The `py` launcher reported no installed runtimes. |
| Virtual environment | Fresh `.venv` created with `python -m venv .venv`. Its interpreter reported a separate environment prefix. |
| Foundation | All eight direct pins installed using wheels from `requirements-foundation.txt`. `pip check` reported no broken requirements. |
| Windows setup | Both PowerShell and Command Prompt setup scripts completed against the new environment. |
| Tests | `test_health` passed. Pytest reported 1 passed in 0.47 seconds. |
| Running service | Both startup scripts served HTTP 200 at `http://127.0.0.1:8000/health` with `{"status":"ok","project":"DocIntel AI"}`. |

```powershell
git rev-parse --show-toplevel
git remote -v
git ls-remote --exit-code origin HEAD
git credential-manager github list
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-foundation.txt
.\.venv\Scripts\python.exe -m pip check
.\scripts\setup.ps1
cmd.exe /d /c scripts\setup.bat
.\.venv\Scripts\python.exe -m pytest -v
```

Launch verification used `pwsh.exe -NoProfile -File scripts/run.ps1` and `cmd.exe /d /c scripts\run.bat` in sequence, with an independent Python `urllib.request.urlopen` GET against each server. The restricted shell could not resolve PyPI or GitHub and the sandboxed test stalled. The successful network, test, and localhost checks used approved execution. No execution policy changes were made.

## Original PDFs

Both files were copied from the local Downloads folder. The source and destination SHA-256 hashes matched. Poppler `pdfinfo` parsed both unencrypted files, and `pdftoppm -scale-to 128` rendered all pages to the Windows null device with no reported errors.

| Local path | Pages | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `data/raw/Machine_Learning_Essentials.pdf` | 48 | 861571 | `0AD5B52FA4B2788CE6E1D288882EAB3B000BA5B307BE7E7D0881DE3834AB954E` |
| `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` | 4 | 196872 | `B43A38FB182BB211354C0FB972DE816E494524550DD426D6C74CEB325505DD04` |

## Security and readiness

`git check-ignore -v` confirmed exclusions for both source PDFs, other PDF files, `.venv/`, local environment files, and private key files. The tracked `.env.example` contains an empty `GEMINI_API_KEY`. Review of the staged file list and common credential patterns is part of the local checkpoint. The source PDFs and environment remain local.

The Phase 00 baseline and original inputs are ready for Phase 01. The ingestion modules remain placeholders. Later dependency compatibility was reviewed from published metadata. Full-stack resolution, installation, and runtime checks remain deferred.

| Dependency | Python 3.13 Windows compatibility and remaining checks |
| --- | --- |
| FAISS | The planned `faiss-cpu==1.16.1` has a CPython 3.13 Windows x64 wheel. Verify NumPy compatibility and index operations. [PyPI files](https://pypi.org/project/faiss-cpu/1.16.1/#files) |
| PyTorch | CPython 3.13 Windows x64 wheels exist. CPU versus CUDA wheel selection, driver compatibility, and the resolved version remain to be verified. [PyPI files](https://pypi.org/project/torch/#files) |
| Sentence Transformers | Project guidance includes Python 3.13 in its supported range. Validate its PyTorch, Transformers, and native transitive dependencies together. [PyPI](https://pypi.org/project/sentence-transformers/) |
| PyMuPDF | Published installation documentation covers Windows x64 and Python 3.13. Verify the planned pin's wheel and parser behavior on the local originals. [Installation documentation](https://pymupdf.readthedocs.io/en/latest/installation.html) |
| pdfplumber | The project tests Python 3.13. Verify transitive dependencies and the table extraction path on the reference PDF. [PyPI](https://pypi.org/project/pdfplumber/) |
