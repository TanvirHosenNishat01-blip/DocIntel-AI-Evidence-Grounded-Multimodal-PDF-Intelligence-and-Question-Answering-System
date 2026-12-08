"""Extract source-order paragraphs and the book's heading hierarchy."""

from dataclasses import dataclass
import re

import pymupdf

from app.ingestion.book_layout import CONTINUED_PARAGRAPHS, DISCRETIONARY_WRAPS
from app.schemas import SourceRegion, TextContent, TextRecord

SECTION = re.compile(r"^[1-9A]\.\d+(?:\.\d+)?\s+")
CAPTION = re.compile(r"^(Figure|Table) ([1-9A]\.\d+\.\d+)\.\s+(.+)")
DEFINITION = re.compile(r"^Definition ([1-9A]\.\d+\.\d+)\b")
PRINTED_SUPERSCRIPT = str.maketrans("0123456789−-+z", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁻⁺ᶻ")


@dataclass
class Block:
    bbox: pymupdf.Rect
    lines: list[str]
    size: float

    @property
    def text(self) -> str:
        text = self.lines[0]
        for line in self.lines[1:]:
            tail = re.search(r"[A-Za-z]+-$", text)
            head = re.match(r"[A-Za-z]+", line)
            if tail and head and (tail[0] + head[0]).lower() in DISCRETIONARY_WRAPS:
                text = text[:-1] + line
                continue
            text += ("" if text.endswith("-") else " ") + line
        return text.replace("MachineLearning Essentials", "Machine Learning Essentials")


def page_blocks(page: pymupdf.Page) -> list[Block]:
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    blocks = []
    seen = set()
    for item in page.get_text("dict", flags=flags)["blocks"]:
        lines = []
        sizes = []
        for line in item["lines"]:
            spans = []
            for span in line["spans"]:
                value = span["text"]
                if span["flags"] & pymupdf.TEXT_FONT_SUPERSCRIPT:
                    value = value.translate(PRINTED_SUPERSCRIPT)
                spans.append(value)
                sizes.append(span["size"])
            value = "".join(spans).strip()
            if value:
                lines.append(value)
        bbox = pymupdf.Rect(item["bbox"])
        if not lines or bbox.y1 < 39 or bbox.y0 > 680:
            continue
        key = (tuple(round(v, 1) for v in bbox), tuple(lines))
        if key not in seen:
            seen.add(key)
            blocks.append(Block(bbox, lines, max(sizes)))
    return sorted(blocks, key=lambda item: (item.bbox.y0, item.bbox.x0))


def printed_page(page: pymupdf.Page) -> str | None:
    # The cover has a viewer label but no physically printed page number.
    return None if page.number == 0 else page.get_label()


def source_region(page: pymupdf.Page, box: pymupdf.Rect) -> SourceRegion:
    return SourceRegion(
        page=page.number + 1, printed_page=printed_page(page),
        bbox=tuple(round(v, 3) for v in box),
    )


def read_headings(doc: pymupdf.Document, layouts: list[list[Block]]) -> tuple[dict, dict]:
    chapters = {page: title for level, title, page in doc.get_toc() if level == 1}
    sections = {}
    for page in layouts[4:]:
        for block in page:
            match = SECTION.match(block.text)
            if match and 13 < block.size < 17:
                number = match.group().strip()
                sections[number] = block.text
    return chapters, sections


def inside_region(block: Block, regions: list[pymupdf.Rect]) -> bool:
    return any((block.bbox & box).get_area() >= 0.85 * block.bbox.get_area()
               for box in regions)


def extract_text(doc, layouts, regions, chapters, prefix):
    records: list[TextRecord] = []
    chapter = "Front matter"
    section = "Cover"
    subsection = None
    for page, blocks, excluded in zip(doc, layouts, regions, strict=True):
        number = page.number + 1
        if number in chapters:
            chapter = section = chapters[number]
            subsection = None
        if number in {2, 3}:
            section = {2: "Preface", 3: "Contents"}[number]

        visible = [block for block in blocks if not inside_region(block, excluded)]
        position = 0
        while position < len(visible):
            block = visible[position]
            body = block.text
            label = ""
            kind = "paragraph"
            if number <= 3 and body in {"Preface", "Contents"}:
                kind = "heading"
            elif number >= 5 and SECTION.match(body) and 13 < block.size < 17:
                section = body
                subsection = None
                kind = "heading"
            elif body == "Exercises" and block.size > 13:
                subsection = "Exercises"
                kind = "heading"
            elif body == "Chapter Summary":
                subsection = "Chapter Summary"
                kind = "chapter_summary"
            elif body.startswith("Worked Example:"):
                kind = "worked_example"
                label = body
            elif match := DEFINITION.match(body):
                kind = "definition"
                label = f"Definition {match[1]}"
            elif body.startswith("Key Idea"):
                kind = "key_idea"
            elif body.startswith("Avoid data leakage"):
                kind = "callout"
            elif subsection == "Exercises":
                kind = "exercise"
            elif section.startswith("A.2 ") and re.match(r"^\d+\. ", body):
                kind = "checklist"
            elif block.size > 17:
                kind = "heading"

            group = [block]
            start = position
            if kind == "worked_example":
                # The printed example boxes have a title and a single
                # body text block within the same framed panel.
                group.append(visible[position + 1])
                position += 1
            if kind == "chapter_summary" or (number == 32 and position == 0):
                while position + 1 < len(visible) and visible[position + 1].text.startswith("•"):
                    position += 1
                    group.append(visible[position])
            if kind == "checklist":
                while position + 1 < len(visible) and re.match(r"^\d+\. ", visible[position + 1].text):
                    position += 1
                    group.append(visible[position])

            # Contents entries retain their row layout. Body prose joins
            # wrapped lines, while original visual lines remain available.
            text = "\n".join("\n".join(item.lines) if section == "Contents" else item.text
                             for item in group)
            box = pymupdf.Rect(group[0].bbox)
            for item in group[1:]:
                box |= item.bbox
            source = source_region(page, box)
            joins_previous = start == 0 and (
                number - 1 in CONTINUED_PARAGRAPHS or number in {32, 48}
            )
            if joins_previous:
                previous = records[-1]
                separator = "\n" if number == 48 else " "
                previous.content.text += separator + text
                previous.content.source_lines.extend(line for item in group for line in item.lines)
                previous.sources.append(source)
            else:
                records.append(TextRecord(
                    content_id=f"{prefix}:text:{number:02d}:{start + 1:02d}",
                    chapter=chapter, section=chapter if subsection else section,
                    subsection=subsection, page=number,
                    printed_page=source.printed_page, label=label, sources=[source],
                    extraction_method="PyMuPDF typography, text blocks, and verified page joins",
                    content=TextContent(kind=kind, text=text,
                                        source_lines=[line for item in group for line in item.lines]),
                ))
            position += 1
    return records
