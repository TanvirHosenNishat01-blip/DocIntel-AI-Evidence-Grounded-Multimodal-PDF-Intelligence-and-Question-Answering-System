"""Extract the exact edition's tables from vector rules and positioned glyphs."""

from collections.abc import Sequence

import pdfplumber
from pdfplumber.utils import extract_text
import pymupdf

from app.ingestion.book_layout import TABLE_GRIDS
from app.schemas import TableContent


def _cell(chars, left, top, right, bottom) -> str:
    glyphs = [
        char for char in chars
        if left <= (char["x0"] + char["x1"]) / 2 < right
        and top <= (char["top"] + char["bottom"]) / 2 < bottom
    ]
    return extract_text(glyphs, x_tolerance=1.5, y_tolerance=3).strip()


def _grid(chars, xs, ys) -> list[list[str]]:
    return [
        [_cell(chars, left, top, right, bottom) for left, right in zip(xs, xs[1:])]
        for top, bottom in zip(ys, ys[1:])
    ]


def read_table(page: pdfplumber.page.Page, number: str, caption_y: float):
    expected_page, columns, rows = TABLE_GRIDS[number]
    if page.page_number != expected_page:
        raise ValueError(f"Table {number} appeared on unexpected page {page.page_number}")
    if number == "5.3.1":
        # The confusion matrix uses a rotated row axis and spanning column
        # header. Read those labels separately from its four data cells.
        header, *body = _grid(page.chars, (144, 197, 291, 382), (569, 582.6, 595, 609))
        axis_chars = page.crop((127, 583, 143, 616)).chars
        row_axis = "".join(char["text"] for char in sorted(axis_chars, key=lambda char: -char["top"]))
        if row_axis != "Actual":
            raise ValueError("Could not locate the confusion matrix row axis")
        column_axis = _cell(page.chars, 250, 556, 326, 570)
        if not column_axis:
            raise ValueError("Could not locate the confusion matrix column axis")
        return TableContent(
            headers=header, rows=body, row_group=row_axis, column_group=column_axis,
        ), pymupdf.Rect(126, 555, 385, 617), "pdfplumber glyph grid with explicit matrix axes"

    horizontal = sorted(
        (line["top"], line["x0"], line["x1"]) for line in page.lines
        if line["width"] > 80 and line["height"] < 0.5 and caption_y < line["top"] < caption_y + 250
    )
    if len(horizontal) < 3:
        raise ValueError(f"Table {number} is missing one of its three horizontal rules")
    (top, left, right), (header_end, _, _), (bottom, _, _) = horizontal[:3]
    xs = (left - 1, *columns, right + 1)
    # Row guides were measured near the top of each following printed line.
    ys = (top, header_end, *rows, bottom)
    if sorted(xs) != list(xs) or sorted(ys) != list(ys):
        raise ValueError(f"Table {number} has inconsistent row or column guides")
    header, *body = _grid(page.chars, xs, ys)
    if not any(header) or any(not all(row) for row in body):
        raise ValueError(f"Table {number} contains an unexpectedly empty row or cell")

    # pdfminer omits the exponent placement. Preserve the visible glyph.
    if number == "1.2.1":
        if header[1].replace("\n", " ") != "Area (m 2 )" and "2" not in header[1]:
            raise ValueError("Housing table area header lost its superscript glyph")
        header[1] = "Area (m²)"
    return TableContent(headers=header, rows=body), pymupdf.Rect(xs[0], top, xs[-1], bottom), (
        "pdfplumber horizontal rules with edition-specific column and row guides"
    )


def _markdown_cell(text: str) -> str:
    return text.replace("|", r"\|").replace("\n", "<br>")


def to_markdown(label: str, caption: str, content: TableContent) -> str:
    def line(cells: Sequence[str]) -> str:
        return "| " + " | ".join(_markdown_cell(cell) for cell in cells) + " |"

    lines = [f"# {label}", "", caption, ""]
    if content.row_group:
        lines.extend([f"Rows are {content.row_group}. Columns are {content.column_group}.", ""])
    lines.extend([line(content.headers), line(["---"] * len(content.headers))])
    lines.extend(line(row) for row in content.rows)
    return "\n".join(lines) + "\n"
