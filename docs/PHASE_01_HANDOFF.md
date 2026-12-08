# Phase 01 handoff

Phase 02 can start from the validated figure artifacts. From the repository root, verify that the reference PDF is at `data/raw/Machine_Learning_Essentials.pdf` and regenerate the snapshot if it is unavailable locally.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase01.txt
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m pytest -v
```

1. Use the printed manifest path, currently `data/processed/phase01/7a4021f0172eb239/manifest.json`. Validate its hashes and load `records.json` with `app.schemas.RECORDS.validate_json`.
2. Read the 18 figure records and open each PNG via its relative `content.image_path`. Link any description to the existing figure `content_id`, caption, section, physical page, and crop hash. Track description review independently of the crop's `source_verified` status.
3. Verify diagram branch conditions, legend associations, axes, and legible numeric labels against each image. Start with Figure 7.1.1 (PDF 33) to exercise multi-step branch tracing. Keep unsupported readings out of the descriptions. Flag the source overlap on Figure 3.4.1 during review.
4. Keep future chunks for whole tables, formulas, and worked examples intact. Generate public source objects with `record.citation()`, choosing a contributing page explicitly for cross-page prose. For example, the decision tree source must use section `7.1 Decision Trees`, page `33`, type `figure`, and label `Figure 7.1.1`.
5. Keep the artifacts local. If a later visual-analysis workflow uses an external provider, confirm authorization for the content transfer first. The task PDF supplies requirements and never enters the future knowledge base.

The extraction pipeline does not require provider credentials. Later stages are governed by their own acceptance requirements. See [the extraction guide](PDF_EXTRACTION.md) for the format contract and [the inventory](DOCUMENT_INVENTORY.md) for source locations.
