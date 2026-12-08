"""Command-line ingestion of the original Machine Learning Essentials PDF."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import importlib.metadata
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

import pdfplumber
import pymupdf
from pydantic import ValidationError

from app.ingestion.book_layout import BOOK_SHA256, FIGURE_WINDOWS, PAGE_COUNT, PROFILE_VERSION, TABLE_GRIDS
from app.ingestion.figure_extractor import render_figure
from app.ingestion.formula_extractor import RULES, equation_bounds, extract_formulas
from app.ingestion.table_extractor import read_table, to_markdown
from app.ingestion.text_extractor import CAPTION, extract_text, page_blocks, printed_page, read_headings, source_region
from app.schemas import FigureRecord, RECORDS, TableRecord

DEFAULT_INPUT = Path("data/raw/Machine_Learning_Essentials.pdf")
LOG = logging.getLogger(__name__)


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _publish(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Repeated runs leave existing byte-identical files untouched.
    if path.is_file() and path.read_bytes() == data:
        return
    with NamedTemporaryFile(dir=path.parent, prefix=".write-", suffix=".tmp", delete=False) as temporary:
        temp_path = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.close()
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)


def _read_visuals(doc, plumber, layouts, chapters, sections, prefix, dpi, run_id):
    figures = []
    tables = []
    excluded = [[] for _ in layouts]
    artifacts = {}
    chapter = ""
    for page, pdf_page, blocks in zip(doc, plumber.pages, layouts, strict=True):
        chapter = chapters.get(page.number + 1, chapter)
        for block in blocks:
            match = CAPTION.match(block.text)
            if not match:
                continue
            kind, number, caption = match.groups()
            section = sections[number.rsplit(".", 1)[0]]
            item_id = f"{kind.lower()}-{number}"
            values = dict(
                content_id=f"{prefix}:{item_id}", chapter=chapter, section=section,
                page=page.number + 1, printed_page=printed_page(page),
                label=f"{kind} {number}", caption=caption, verification_status="source_verified",
            )
            if kind == "Table":
                content, box, method = read_table(pdf_page, number, block.bbox.y0)
                folder = f"tables/phase01/{run_id}/{item_id}"
                box |= block.bbox
                record = TableRecord(content=content, sources=[source_region(page, box)],
                                     extraction_method=method, **values)
                tables.append(record)
                artifacts[f"{folder}.json"] = _json(record.model_dump(mode="json")).encode("utf-8")
                artifacts[f"{folder}.md"] = to_markdown(record.label, caption, content).encode("utf-8")
            else:
                content, box, png = render_figure(page, number, block, dpi, run_id)
                record = FigureRecord(
                    content=content, sources=[source_region(page, box)],
                    extraction_method="PyMuPDF clipped page rendering with verified bounds", **values,
                )
                figures.append(record)
                artifacts[content.image_path] = png
                artifacts[content.image_path.removesuffix(".png") + ".json"] = (
                    _json(record.model_dump(mode="json")).encode("utf-8")
                )
            excluded[page.number].append(box)
    for kind, records, expected in (("Table", tables, TABLE_GRIDS), ("Figure", figures, FIGURE_WINDOWS)):
        found = Counter(record.label.split()[-1] for record in records)
        if found != Counter(expected.keys()):
            raise ValueError(f"{kind} label reconciliation failed: {dict(found)}")
    return tables, figures, excluded, artifacts


def _inventory(doc, records):
    pages = []
    for page in doc:
        number = page.number + 1
        local = [r for r in records if any(region.page == number for region in r.sources)]
        text = [r for r in local if r.type == "text"]
        warnings = []
        if not text:
            warnings.append("No text records on this page")
        if any("\ufffd" in r.content.text for r in text):
            warnings.append("Replacement glyph in extracted text. Check the original page.")
        if any(r.label == "Figure 3.4.1" for r in local):
            warnings.append("Figure 3.4.1 contains overlapping legend and annotation text in the source.")
        pages.append(dict(
            page=number, printed_page=printed_page(page), pdf_page_label=page.get_label(),
            chapter=local[0].chapter if local else "Unresolved",
            sections=list(dict.fromkeys(r.section for r in local)),
            subsections=list(dict.fromkeys(r.subsection for r in local if r.subsection)),
            text_blocks=[r.content_id for r in text],
            definitions=[r.label for r in text if r.content.kind == "definition"],
            tables=[r.label for r in local if r.type == "table"],
            figures=[r.label for r in local if r.type == "figure"],
            equations=[r.content.equation_number or r.content.name for r in local if r.type == "formula"],
            worked_examples=[r.label.removeprefix("Worked Example: ") for r in text
                             if r.content.kind == "worked_example"],
            warnings=warnings,
        ))
    return pages


def _inventory_markdown(pages: list[dict]) -> str:
    lines = [
        "# Machine Learning Essentials page inventory", "",
        "| PDF | Printed | Chapter | Sections and subsections | Text blocks | Definitions | Tables | Figures | Equations and formulas | Worked examples | Warnings |",
        "| ---: | --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for p in pages:
        fields = [str(p["page"]), p["printed_page"] or "Unprinted", p["chapter"],
                  "; ".join(p["sections"] + p["subsections"]), str(len(p["text_blocks"]))]
        fields.extend("; ".join(p[key]) or "—" for key in (
            "definitions", "tables", "figures", "equations", "worked_examples", "warnings",
        ))
        lines.append("| " + " | ".join(field.replace("|", r"\|") for field in fields) + " |")
    return "\n".join(lines) + "\n"


def extract_document(input_path: Path, output_dir: Path, dpi: int = 250) -> Path:
    """Build and validate a snapshot before publishing its manifest."""
    if not 200 <= dpi <= 300:
        raise ValueError("Figure DPI must be between 200 and 300")
    if not input_path.is_file():
        raise FileNotFoundError(f"Input PDF does not exist or is not a file: {input_path}")
    source = input_path.read_bytes()
    fingerprint = sha256(source).hexdigest()
    try:
        doc = pymupdf.open(stream=source, filetype="pdf")
    except pymupdf.FileDataError as exc:
        raise ValueError(f"Cannot open input PDF; it may be corrupt: {input_path}") from exc
    with doc:
        if not doc.is_pdf or doc.is_repaired or doc.needs_pass or doc.page_count == 0:
            raise ValueError("Input must be a readable, unrepaired, unencrypted PDF with pages")
        if fingerprint != BOOK_SHA256 or doc.page_count != PAGE_COUNT:
            raise ValueError("Input is not the verified Machine Learning Essentials edition (SHA-256 differs)")

        versions = {name: importlib.metadata.version(name) for name in (
            "PyMuPDF", "pdfplumber", "Pillow", "pdfminer.six", "pydantic",
        )}
        config = dict(profile_version=PROFILE_VERSION, figure_dpi=dpi, dependencies=versions)
        run_id = sha256(_json([fingerprint, config]).encode("utf-8")).hexdigest()[:16]
        prefix = fingerprint[:12]
        layouts = [page_blocks(page) for page in doc]
        chapters, sections = read_headings(doc, layouts)
        with pdfplumber.open(BytesIO(source)) as plumber:
            tables, figures, excluded, artifacts = _read_visuals(
                doc, plumber, layouts, chapters, sections, prefix, dpi, run_id,
            )
        for rule in RULES:
            if rule.equation:
                page_index = rule.page - 1
                excluded[page_index].append(equation_bounds(doc[page_index], rule.equation))
        texts = extract_text(doc, layouts, excluded, chapters, prefix)
        formulas = extract_formulas(doc, texts, tables, prefix)
        records = sorted(
            [*texts, *tables, *figures, *formulas],
            key=lambda record: (record.page, record.sources[0].bbox[1], record.content_id),
        )
        if len({r.content_id for r in records}) != len(records):
            raise ValueError("Duplicate content ID")
        encoded = RECORDS.dump_json(records, indent=2)
        RECORDS.validate_json(encoded)
        pages = _inventory(doc, records)

    processed = f"processed/phase01/{run_id}"
    files = {**artifacts, f"{processed}/records.json": encoded + b"\n"}
    files[f"{processed}/inventory.json"] = _json(pages).encode("utf-8")
    files[f"{processed}/inventory.md"] = _inventory_markdown(pages).encode("utf-8")
    files[f"formulas/phase01/{run_id}/registry.json"] = (
        _json([f.model_dump(mode="json") for f in formulas]).encode("utf-8")
    )
    counts = dict(Counter(record.type for record in records))
    counts["worked_examples"] = sum(r.content.kind == "worked_example" for r in texts)
    manifest = dict(
        source=dict(filename=DEFAULT_INPUT.name, sha256=fingerprint, bytes=len(source), pages=len(pages)),
        config=config,
        counts=counts,
        records=f"{processed}/records.json",
        inventory=f"{processed}/inventory.json",
        files={key: sha256(value).hexdigest() for key, value in sorted(files.items())},
    )
    for key, value in files.items():
        _publish(output_dir / key, value)
    destination = output_dir / processed / "manifest.json"
    _publish(destination, _json(manifest).encode("utf-8"))
    LOG.info(json.dumps(dict(event="extraction_complete", manifest=str(destination), **counts),
                        ensure_ascii=False))
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument("--dpi", type=int, default=250)
    options = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        extract_document(options.input, options.output_dir, options.dpi)
    except (OSError, ValueError, ValidationError, pymupdf.FileDataError) as exc:
        LOG.error(json.dumps({"event": "extraction_failed", "error": str(exc)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
