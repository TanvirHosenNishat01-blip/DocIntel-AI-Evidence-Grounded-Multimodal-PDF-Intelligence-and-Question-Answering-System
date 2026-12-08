# Phase 00 test report

Verified on Windows 11 x64 with Python 3.13.15 in the local `.venv` on 8 December 2026.

| Check | Result |
| --- | --- |
| `python -m pip check` | Passed. No broken requirements found. |
| `python -m pytest -v` | 1 passed in 0.72 seconds. |
| Uvicorn on `127.0.0.1:8000` | Started successfully. |
| Live `GET /health` | HTTP 200 with `{"status":"ok","project":"DocIntel AI"}`. |
| Git Bash startup | Blocked by Windows error `0xC0000022` before either script could run. Tests used the virtual environment's interpreter from PowerShell. |

The automated smoke test verifies the status code and exact JSON using HTTPX's in-process ASGI transport. The live check sent an independent HTTP request to the running Uvicorn process.
