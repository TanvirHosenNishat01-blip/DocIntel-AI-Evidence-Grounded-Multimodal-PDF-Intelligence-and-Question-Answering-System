# Phase 00 setup and verification

## Workspace and repository

The local scaffold was prepared in the Codex workspace at `work/DocIntel-AI`. The intended checkout path is `C:/Users/TANVIR HOSEN NISHAT/Documents/Codex/DocIntel-AI`.

The workspace is outside a Git repository. The clone reached GitHub but failed at credential retrieval. Windows denied access to the credential store and blocked Git Bash startup. Origin, branch, and GitHub repository visibility therefore remain unverified. Staging and the requested local commit are pending an authenticated checkout. No remote changes were made.

## Python and dependencies

The Windows Python launcher reported no installed interpreters, and `py -3.12` failed. The `python` command resolved to Python 3.13.15. A working `.venv` was created with that interpreter. Its bootstrap tools are pip 26.3, setuptools 84.2.1, and wheel 0.48.0.

| Foundation dependency | Installed version |
| --- | --- |
| FastAPI | 0.165.2 |
| Uvicorn | 0.56.0 |
| Pydantic | 2.14.4 |
| pydantic-settings | 2.16.4 |
| python-dotenv | 1.2.4 |
| HTTPX | 0.29.0 |
| pytest | 9.2.0 |
| pytest-cov | 7.1.0 |

PyPI metadata and wheel tags confirmed Windows x64 wheels compatible with CPython 3.12 and 3.13 for the selected direct dependencies. Phase 00 installed and tested the foundation on 3.13 only. The remaining packages are pinned for later phases. Full-stack installation and runtime compatibility remain unverified, and embedding model downloads are deferred.

## Scaffold and document intake

The scaffold includes the application packages and static placeholders, data directories, evaluation placeholders, tests, scripts, dependency and environment configuration, and documentation. The source archive contains `.gitkeep` markers for empty directories and was checked for excluded files and common credential patterns before packaging.

The original PDFs were unavailable in the workspace. Place them locally at these paths.

- `data/raw/Machine_Learning_Essentials.pdf`
- `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf`

The Machine Learning Essentials PDF is the sole permitted evidence source for chatbot answers. Both PDF paths are covered by the ignore rules.

## Verification and handoff

The live health endpoint returned HTTP 200 with the expected body. Pytest reported 1 passed, and pip reported no broken requirements. See TEST_REPORT.md for details and README.md for Git Bash and PowerShell startup commands.

The local service is ready for the next development phase. The Phase 00 repository checkpoint remains open, and the original PDFs are needed before ingestion begins.
