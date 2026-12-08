# Phase 01 extraction

## Run on Windows

From the repository root in PowerShell, use the existing Python 3.13 virtual environment. For a fresh checkout, run `.\scripts\setup.ps1` first. Obtain the original reference through the authorized task materials and place it at `data/raw/Machine_Learning_Essentials.pdf`.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-phase01.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 -m app.ingestion.pdf_parser --input data/raw/Machine_Learning_Essentials.pdf --output-dir data --dpi 250
.\.venv\Scripts\python.exe -X utf8 -m pytest -v
```

`--input` selects a path to the exact reference edition. An identical copy may have a different filename or live outside the repository. The extractor checks readability, password protection, repair status, page count, and SHA-256 before applying the edition-specific layout. Other PDFs require a separate profile and are excluded from this corpus. Missing, damaged, or unsupported inputs produce a JSON error and exit code 1. The task PDF provides acceptance requirements and never enters the extractor. The command runs locally and needs no API credentials.

## Extraction methods

- **Text.** PyMuPDF supplies positioned blocks, fonts, superscripts, and page labels. Sorting uses the top coordinate and then the left edge within each page. Chapter bookmarks and styled inline section headings establish the reading context. Page margins remove the repeated running furniture. Known sentence continuations, the split chapter 6 summary, and the appendix checklist retain source boxes on both physical pages. Definition and box labels survive. Raw visual lines retain wraps and a small reviewed list corrects discretionary hyphens in the readable text. Floating table, figure, and numbered equation regions are assigned to their own records.
- **Tables.** pdfplumber supplies the book's three horizontal rules and positioned glyphs. The profile defines column and interior row boundaries because most tables lack vertical rules. Cells are kept as strings with embedded newlines. Blank header stubs remain blank. The confusion matrix uses a separate grid and reads its printed spanning and rotated axis labels. The area column's displayed superscript is restored as `m²`.
- **Figures.** A caption identifies the correct float, and a verified top boundary defines the crop. PyMuPDF renders the full-width strip through the bottom of the caption. The 250 DPI default retains vector lines, labels, legends, titles, and captions. DPI may vary from 200 to 300. The figure record stores the PNG path and size alongside its caption and source region.
- **Formulas.** The registry anchors each item to the numbered display, printed inline calculation, table cell, or prose where it occurs. The original expression or wording is separate from its normalized computational representation. Explicit numbers and units come from source. Operational restrictions describe when the normalization is valid. The normalized strings are declarative documentation and must never be passed to `eval`.

Each `sources` item uses one-based physical page numbers and PDF-point boxes in top-left coordinates. The cover has viewer label `i` and no printed folio. Front matter continues `ii`–`iv`; physical page 5 starts printed page 1. Public citations use the physical page and cite the numbered table or figure label. Public text and formula labels are empty, while their internal labels support auditing. Figures and tables use the section identified by their caption number, including figures that float into the following page or section.

## Output layout

`<run>` depends on the book fingerprint, profile version, DPI and recorded dependency versions. The observed Windows run is `7a4021f0172eb239`.

| Path under the output directory | Contents |
| --- | --- |
| `processed/phase01/<run>/manifest.json` | Fingerprint, settings, counts, and SHA-256 for every payload |
| `processed/phase01/<run>/records.json` | Typed records with evidence links and citations |
| `processed/phase01/<run>/inventory.json` and `inventory.md` | All 48 pages, content indexes, and warnings |
| `tables/phase01/<run>/table-*.json` and `table-*.md` | Structured and readable tables |
| `figures/phase01/<run>/figure-*.png` and `figure-*.json` | Rendered crops and their source metadata |
| `formulas/phase01/<run>/registry.json` | Source-linked calculation rules |

The pipeline validates the full record set before writing. It atomically replaces each changed file and publishes the manifest last. A run with the same settings reuses paths and leaves byte-identical files untouched. Consumers should use the manifest as the entry point and verify its hashes. Use the default `data` directory or an authorized local output path outside Git. Original PDFs, normalized source text, table copies, figure images, and formula excerpts are all retained locally. Reviewers can reproduce artifacts from authorized source access. Sharing the originals or reproduced artifacts requires permission.
