# Phase 01 implementation and verification

Verified on 8 December 2026 in the existing Windows checkout on `main`, starting from `473b42b38bbfa240bb4adb1382c9a7fa957fc7da`. The original reference PDF and four-page task PDF were read locally. The task defined acceptance checks and the citation contract. Ingestion used the reference book alone.

## Results

| Check | Result |
| --- | --- |
| Physical page coverage | 48 of 48, including the cover, front matter, nine chapters, and appendix |
| Text extraction | 354 records including 49 numbered definitions, 9 chapter summaries, 35 exercises, and 10 complete boxed worked examples |
| Tables | 15 source-verified structured tables with 71 data rows, plus Markdown for each |
| Figures | 18 source-verified page crops at 250 DPI with PNG and JSON metadata |
| Formulas | 29 source-linked entries, including all four numbered displays, selected inline calculations, table expressions and prose rules |
| Schema and attribution | 416 unique records validated from serialized JSON. Every record has a source page and box. |
| Repeatability | The tests verified unchanged output paths and bytes on rerun, equal hashes from a separate output root, and identical results from a renamed copy of the source |
| Tests | 13 passed in 13.23 seconds, including the existing FastAPI health regression. A separate Uvicorn run on loopback port 8765 returned HTTP 200 with the expected JSON. |
| Security | The original files retained their Phase 00.1 hashes. Source artifacts, credentials, and the virtual environment stay out of the checkpoint. |

PyMuPDF 1.26.7 and pdfplumber 0.11.11 were installed as wheels in CPython 3.13.15 AMD64. Pillow 13.0.0 and pdfminer.six 20260107 were installed through pdfplumber. Schema validation used the existing Pydantic 2.14.4. The earlier planned PyMuPDF 2.2 was replaced with 1.26.7 after the installer showed that 2.2 would pull in ONNX Runtime and additional layout dependencies that this phase does not use.

## Verification against the originals

- Inspected the 48-page layout, all 15 original table regions and their extracted rows, all 18 rendered figure crops, and the four numbered equations. For Table 3.5.1 (PDF 18), the three cells concerning exact zero coefficients are no, no, and yes in OLS, ridge, and lasso order. For Table A.1.1 (PDF 47), the scaling column marks k-nearest neighbours and kernel SVM as slow. Both tables retain all rows and columns.
- Figure 7.1.1 (PDF 33, printed 29) retains the complete decision tree, values, branch labels, and leaves. The high-income branch with debt ratio above 0.45 ends at Reject.
- The original worked example on PDF 16 uses 100 m² and 20 years, producing $220,000 and a positive residual of $15,000 for an actual sale of $235,000. Applying the same fitted model to the task's 70 m² and 5 years produces $179,500. The pipeline keeps the printed example intact and records the supported model and units as a formula.
- Automated checks reconciled table and figure labels with source captions, decoded and pixel-compared each crop against a fresh source render, validated record metadata, and checked representative cells, section attribution, example bodies and formula integrity. A separate audit assigned 417 body blocks to exactly one text record each. The 276 remaining blocks were in table, figure, or numbered equation regions. Manual review checked the visual crop boundaries and the table layouts, including the two-axis confusion matrix.

## Limits and fixes

- Figure 3.4.1 has overlapping legend and annotation text in the original. The crop preserves that source overlap and the page inventory flags it.
- The layout profile is tied to one SHA-256. Other editions and unfamiliar table layouts need their own profiles and verification.
- The formula registry covers selected book-supported calculations and stores normalized expressions as documentation. Raw visual lines may retain line-end hyphens. Table cell line breaks are preserved.
- An early test exposed an unhelpful low-level error on truncated input. The CLI now identifies the input as potentially corrupt and returns an error before writing artifacts. When verifying the extraction, the matrix's rotated row axis and the housing table's superscript required explicit handling.
- Figure descriptions, retrieval, chunking, and answer generation are later-phase work. No model weights or embedding packages were installed.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase01.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m pytest -v
```

See [the document inventory](DOCUMENT_INVENTORY.md), [the extractor guide](PDF_EXTRACTION.md), and [the Phase 02 handoff](PHASE_01_HANDOFF.md). The local Git checkpoint uses the message `feat: implement structure-aware PDF extraction and document inventory`.
