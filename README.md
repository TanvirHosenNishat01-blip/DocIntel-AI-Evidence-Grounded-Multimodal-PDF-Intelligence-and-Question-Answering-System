# DocIntel AI

An evidence-grounded PDF chatbot built for the NidusLab AI Software Engineer Intern Home Task. It answers questions about **Machine Learning Essentials**, cites the physical PDF page, and lets reviewers inspect the supporting text, tables, figures, and formulas.

![DocIntel AI homepage captured in Chrome](docs/screenshots/phase05-overview.png)

## What it does

Ordinary text search can separate table values from their headers, miss vector drawings, or return text where the answer needs arithmetic. DocIntel AI keeps those evidence types intact. It includes a lightweight book-grounded query understanding layer (for ML abbreviations, informal phrasings, and broad book/chapter overviews), structured tables, saved visual descriptions and real figure crops with zoom preview, and 29 Python formula handlers. The loan diagram runs as a verified decision tree. If the book lacks an answer, the service abstains with an empty source list.

**Stack:** Python 3.13, FastAPI and Pydantic, PyMuPDF and pdfplumber, Sentence Transformers with BAAI/bge-small-en-v1.5 on CPU, NumPy exact inner-product search, BM25, the Gemini SDK, and HTML/CSS/JavaScript. See [Architecture](ARCHITECTURE.md).

## Set up on Windows

Use 64-bit Python 3.13 and PowerShell. The initial package and model downloads need internet access. Use the original PDF supplied with the task at `data/raw/Machine_Learning_Essentials.pdf`. The assignment PDF can be placed at `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` for local review. Only the reference book enters the index. Both PDFs and generated evidence stay out of Git.

Run from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check

.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.chunker --phase01-manifest data/processed/phase01/7a4021f0172eb239/manifest.json --data-root data --verified-dir data/verified --output-dir data
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store build
.\.venv\Scripts\python.exe -X utf8 -m app.retrieval.vector_store verify
.\scripts\run.ps1
```

The server binds to loopback. Open [the chat](http://127.0.0.1:8000/) or [Swagger UI](http://127.0.0.1:8000/docs). `GET /health` reports liveness. `GET /ready` loads and verifies the local model and index, so the first readiness request can take longer. A subsequent launch uses the local model cache.

### Configuration

Copy `.env.example` to the ignored `.env` if you need to override defaults. For synthesis, set an authorized `GEMINI_API_KEY` and supported `GEMINI_MODEL` available to your account. Verify access before sending book evidence:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode probe-gemini
```

Local definitions, matching table rows, saved figures, calculations, and abstention can work without credentials. A question that requires synthesis returns HTTP 503 if Gemini is unconfigured. The verified default `VECTOR_BACKEND=numpy` is exact search over 157 normalized vectors. Windows Application Control blocked the native FAISS DLL. FAISS remains optional on a permitted host and requires rebuilding the index with that backend. The backend binds to loopback because the evidence viewer can show local book excerpts and crops.

### Call the API

```powershell
$body = @{ question = 'Loan tree: income above 40k, debt ratio 0.5. Approve?' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType 'application/json' -Body $body
```

The successful response contains `answer` and `sources`. Each source carries `section`, `page`, `type` and `label`. For the loan, the source is `{"section":"7.1 Decision Trees","page":33,"type":"figure","label":"Figure 7.1.1"}`. Pages are one-based physical PDF pages. See [API reference](docs/API_REFERENCE.md).

## How the answers are grounded

- **Tables:** pdfplumber reconstructs cells using PDF geometry and verified row and column boundaries. The citation viewer displays the original structured headers and rows.
- **Figures:** PyMuPDF renders vector artwork to checksum-verified crops. Saved descriptions make figures searchable, and the decision tree uses explicit branches and thresholds. Figure 3.4.1 has overlapping labels in the original, so the app avoids inventing exact coordinates.
- **Retrieval:** BGE and BM25 rankings are fused with reciprocal rank fusion. Exact labels lead the ranking, and smaller retrieval children resolve to complete atomic evidence. The BGE tokenizer measured all candidates against the 512-token input limit.
- **Math and synthesis:** Allowlisted Python handlers validate units, variables, counts and domains. Gemini receives retrieved evidence and returns structured drafts. The backend validates evidence IDs, literal quotes, numeric claims and citations. These checks cannot prove that every paraphrase is entailed.

## Verification and limitations

The final Phase 05.1 regression reused the 30 development and 20 previously reviewed held-out cases, scoring **46/50** (92.0%) for answers and citations overall (**46/46** on completed HTTP 200; four provider-blocked `503` requests; `40/40` Retrieval Recall@6; `0/40` false abstentions; **42.43 ms p50** and **50.85 ms p95**). An additional 24-question independent natural-language challenge set (`evaluation/phase05_1_nl_challenge.json`) scored **19/24** overall and **19/19 (100%)** on completed HTTP 200 (`21/21` Retrieval Recall@6, `0/21` false abstentions, `5` provider-blocked `503`s), and the frozen synthesis probe false abstention (`P05-SYN-01`) dropped from `1/2` to **`0/2`**. The full test suite passed **151 passed, 1 skipped** (native FAISS skipped on Windows), and Chrome browser verification passed at `360 / 768 / 1024 / 1440 px`. Live Gemini remains **BLOCKED** pending local credentials. See [the test report](TEST_REPORT.md), [Phase 05.1 report](docs/PHASE_05_1_REPORT.md), [natural language audit](docs/NATURAL_LANGUAGE_AUDIT.md), [live LLM verification](docs/LIVE_LLM_VERIFICATION.md), [the compliance matrix](docs/FINAL_VERIFICATION_REPORT.md), and [the demo script](docs/DEMO_SCRIPT.md).

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split all --base-url http://127.0.0.1:8000 --output evaluation/results/phase05_1_regression_50.json
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split nl_challenge --base-url http://127.0.0.1:8000 --output evaluation/results/phase05_1_nl_challenge.json
```

## Project layout

| Path | Purpose |
| --- | --- |
| `app/ingestion/` | PDF extraction, audits, and chunking |
| `app/retrieval/` | Verified corpus, embeddings, persistent index, and hybrid search |
| `app/reasoning/` | Evidence selection, deterministic calculations, decision trees, and Gemini |
| `app/static/` | Browser chat and evidence panel |
| `data/verified/` | Tracked figure descriptions, decision-tree rules, and corrections |
| `evaluation/`, `tests/` | Frozen benchmarks, raw historical results, and automated checks |
| `docs/` | Verification, release checklist, AI disclosure references, and viva preparation |
