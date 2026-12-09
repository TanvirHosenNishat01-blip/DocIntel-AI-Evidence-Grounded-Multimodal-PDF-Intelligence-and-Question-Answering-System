# DocIntel AI

An evidence-grounded PDF chatbot built for the NidusLab AI Software Engineer Intern Home Task. It answers questions about **Machine Learning Essentials**, cites the physical PDF page, and lets reviewers inspect the supporting text, tables, figures, and formulas.

![DocIntel AI homepage captured in Chrome](docs/screenshots/phase05-overview.png)

## What it does

Ordinary text search can separate table values from their headers, miss vector drawings, or return text where the answer needs arithmetic. DocIntel AI keeps those evidence types intact. It includes a lightweight book-grounded query understanding layer (for ML abbreviations, informal phrasings, and broad book/chapter overviews), structured tables, saved visual descriptions and real figure crops with zoom preview, and 29 Python formula handlers. The loan diagram runs as a verified decision tree. If the book lacks an answer, the service abstains with an empty source list.

**Stack:** Python 3.13, FastAPI and Pydantic, PyMuPDF and pdfplumber, Sentence Transformers with BAAI/bge-small-en-v1.5 on CPU, NumPy exact inner-product search, BM25, the Gemini SDK, and HTML/CSS/JavaScript. See [Architecture](ARCHITECTURE.md).

## Set up on Windows

1. Install 64-bit Python 3.13 with the Python launcher or `python.exe` available on PATH.
2. Put the original `Machine_Learning_Essentials.pdf` supplied with the task in `data/raw/`.
3. Double-click [Open DocIntel AI.bat](Open%20DocIntel%20AI.bat).

On the first run, the launcher creates `.venv`, installs the pinned packages, extracts the book, downloads the embedding model and builds the local index. These downloads require internet access. It opens the browser once the app is ready. The app uses loopback port 8000 or the next free port up to 8010. Double-click again to reopen the server started by the launcher for this checkout. The launcher logs are in `logs/`.

Local answers work without a Gemini key. The task PDF is optional and can be placed at `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` for local review. Only the reference book enters the index. Both PDFs and generated evidence stay out of Git.

### Manual setup

Run from the repository root in PowerShell:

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

After changing code or `.env`, stop the previous server before relaunching. For a foreground run, use `.\scripts\run.ps1`. It displays the checkout and refuses to start over an occupied port. Check `/ready` and `/api/status` on the new process.

Copy `.env.example` to the ignored `.env` if you need to override defaults. For synthesis, set an authorized `GEMINI_API_KEY` and a model available to your account. Phase 05.5 verified `GEMINI_MODEL=gemini-3.5-flash-lite`. Verify access before sending book evidence:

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
- **Math and synthesis:** Python computes from audited rules and checks inputs, units and domains. If the local parser misses a supported phrasing, Gemini can bind literal input passages to a structured plan. The backend checks evidence IDs, quotes, numeric claims and citations, and allows one corrective generation on a grounding rejection. These checks cannot prove that every paraphrase is entailed.

## Verification and limitations

The final release audit compares the protected a03969b launcher release with the experimental application tested at 89d22c0. Use 8774 for the protected instance and 8777 for the experiment. The multilingual layer is optional. [Final submission decision](docs/FINAL_MULTILINGUAL_RELEASE_REPORT.md)

The preceding multilingual experiment on 8776 restored the historical English result of 74/76 answers and citations, with 76/76 HTTP completion. The 32-question multilingual rerun and fresh 20-question check scored 29/32 and 18/20 for requested response language. These figures are the preceding experiment's results. [Final multilingual acceptance](docs/MULTILINGUAL_FINAL_ACCEPTANCE_REPORT.md)

The experimental multilingual branch accepts Bengali, common Banglish phrasing and a small set of English spelling variants. It uses the same English corpus and verified citations. The first experiment was verified on port 8775. Optional Gemini language calls are tracked separately from synthesis. [Multilingual support](docs/MULTILINGUAL_SUPPORT.md) · [Experimental results](docs/MULTILINGUAL_EVALUATION_REPORT.md)

Phase 05.5 restored **74/76 answers**, **74/76 citations** and **76/76 HTTP 200** on the historical regression with live Gemini. The frozen 12-question sanity check earned **7/12 strict answers**, **9/12 citations** and **10/12 HTTP 200**. Two requests failed at the provider, one incorrectly abstained on batch arithmetic, and two were incomplete. Automated verification passed 172 tests with one optional native FAISS skip. On the verification machine the selected release is on [port 8774](http://127.0.0.1:8774/), started with `.\scripts\run.ps1 -Port 8774`. [Phase 05.5 release report](docs/PHASE_05_5_FINAL_RELEASE_REPORT.md)

Phase 05.4 added book-backed deterministic deductions, targeted evidence coverage and safer startup diagnostics. The new untouched confirmation scored **12/20 answers** and **12/20 citations**. The internal targets remain unmet. [Phase 05.4 report](docs/PHASE_05_4_REPORT.md)

Phase 05.3 independently stress-tested the application across all nine chapters and the appendix. The first 60-case run earned **9/60** strict correctness with 42 HTTP failures, including 27 provider rate limits. The paced rerun after fixes earned **36/60** strict correctness. The distinct 20-case confirmation earned **14/20** strict correctness and **16/20** citation correctness. The historical 76-case regression held at **74/76** for both measures. New multi-step calculations, table comparisons, and clarification requests remain less reliable. [Generalisation report](docs/GENERALISATION_REPORT.md)

Phase 05.2 verified live Gemini through FastAPI. All **76/76** requests returned HTTP 200. The frozen scorer accepted **74/76** answers and **74/76** citation results. Both synthesis probes passed. Eleven requests used Gemini and one timeout recovered on retry. Median warm local HTTP latency was **66.73 ms**, and median provider latency was **2.19 s**. The automated suite passed **152 tests** with one optional native FAISS skip. [Release audit](docs/PHASE_05_2_REPORT.md) · [Test report](TEST_REPORT.md) · [Live Gemini verification](docs/LIVE_LLM_VERIFICATION.md)

Book-wide lists can be incomplete, and source-verified wording can differ from the frozen citation target. The hosted provider can take several seconds or time out. Earlier results remain in the Phase 05.1 archive. [Phase 05.1 report](docs/PHASE_05_1_REPORT.md)

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest -q -ra
.\.venv\Scripts\python.exe -X utf8 -m evaluation.evaluate --mode api --split release --base-url http://127.0.0.1:8000 --output evaluation/results/release_repeat.json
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
