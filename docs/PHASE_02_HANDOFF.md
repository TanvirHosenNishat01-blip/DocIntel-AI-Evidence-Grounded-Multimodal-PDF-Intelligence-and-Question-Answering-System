# Phase 02 Handoff for Phase 03 (OpenAI Codex)

Phase 02 is complete, independently verified, and ready for **Phase 03: Hybrid Retrieval (BM25 + Local Embeddings/FAISS) and Grounded Evidence Assembly**.

## 1. Reproducing Phase 01 + Phase 02 Locally (Windows PowerShell)

From the repository root (`C:\Users\TANVIR HOSEN NISHAT\Projects\DocIntel-AI`) with the reference PDF placed at `data/raw/Machine_Learning_Essentials.pdf`:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.chunker --phase01-manifest data/processed/phase01/7a4021f0172eb239/manifest.json --data-root data --verified-dir data/verified --output-dir data
.\.venv\Scripts\python.exe -X utf8 -m pytest -v
```

## 2. Entry Points & Verified Data Contracts

1. **Manifest entry point:** `data/chunks/phase02/289bab1e0d429903/manifest.json`
   - Validate with `app.ingestion.phase02_schemas.Phase02Manifest.model_validate_json`.
   - Verify every file hash in `manifest.files` before loading `knowledge_corpus.json`.
2. **Corpus entry point:** `data/chunks/phase02/289bab1e0d429903/knowledge_corpus.json`
   - Validate with `app.ingestion.phase02_schemas.KnowledgeCorpus.model_validate_json`.
   - Contains `chunks` (176), `relationships` (163), `label_index` (129 exact-label lookup keys), `excluded_records` (11 `Contents` records), `figure_descriptions` (18), and `decision_trees` (1: Figure 7.1.1).
3. **Committed offline multimodal assets (`data/verified/`):**
   - `data/verified/figure_descriptions.json` — All 18 verified figure descriptions (no runtime vision API needed).
   - `data/verified/decision_trees.json` — Deterministic graph for Figure 7.1.1 (`app.ingestion.multimodal_assets.evaluate_decision_tree()` is ready for Phase 03/04 figure reasoning).
   - `data/verified/audit_corrections.json` — 16 table discretionary-wrap normalizations + 15 table audits + 29 formula audits.

## 3. Key Architectural Guidance for Phase 03

1. **Parent-Document Hybrid Indexing (Avoid BGE Truncation!):**
   - **157 of 176 chunks** have `embedding_truncation_risk == False` (`<= 450` estimated tokens). Embed these 157 chunks into FAISS using the chosen BGE model (`BAAI/bge-*`), and verify actual WordPiece token lengths with the real BGE tokenizer during index build.
   - **19 `atomic_parent` chunks** (`18` full `figure` descriptions + `Table A.1.1`, `476`–`870` est. tokens) have `embedding_truncation_risk == True`. Every single one of those 19 parents already has compact `linked_child` chunks (`figure_facts` and `table_rows`, all `<= 430` est. tokens) linked via `parent_chunk_id` and `parent_child` relationships.
   - **BM25 lexical index:** Index all 176 chunks (no 512-token limit).
   - **Parent expansion:** Whenever dense or lexical retrieval hits a `linked_child` (`table_rows` or `figure_facts`), expand via `parent_chunk_id` to retrieve the complete atomic parent record for downstream reasoning and citation.
2. **Exact-Label Fast Path:**
   - Use `app.ingestion.chunker.lookup_by_label(corpus, label)` (or regex detection of `Table X.Y.Z`, `Figure X.Y.Z`, `Equation X.Y.Z`, `Definition X.Y.Z`) to boost/fetch exact label matches alongside hybrid BM25 + FAISS scores.
3. **Public API Citation Contract:**
   - Generate public citation objects strictly from backend metadata via `chunk.citation()` (or `chunk.all_citations()` for the 23 cross-page chunks), which produces validated `app.schemas.Citation(section, page, type, label)` instances matching the NidusLab `POST /ask` contract (`page` is physical PDF page `1..48`; `label` is `"Table X.Y.Z"` / `"Figure X.Y.Z"` or `""`).
4. **Known Source Caveats to Preserve in Answers:**
   - **Figure 3.4.1 (PDF p. 18):** Original PDF has `sweet spot` overlapping `Expected test error`; report only visually supported qualitative curves without inventing exact complexity numbers.
   - **Figure 7.1.1 (PDF p. 33):** Strict phrasing `above 40k` and `above 0.45` (`>`); no currency unit printed on `40k`.
   - **Formula `r-squared` (PDF p. 19):** `explained_variation` can be negative (`total_variation - residual_variation`) when worse than mean baseline.
   - **Non-reference exclusion:** Never index `docs/task/NidusLab_AI_Software_Engineer_Intern_Task.pdf` or evaluator gold answers.
