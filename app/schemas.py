"""Validated records shared by extraction and future citation consumers."""

import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, TypeAdapter, model_validator

ContentType = Literal["text", "table", "figure", "formula"]
Status = Literal["extracted", "source_verified"]
PageNumber = Annotated[int, Field(ge=1, le=48)]
Box = tuple[FiniteFloat, FiniteFloat, FiniteFloat, FiniteFloat]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceRegion(StrictModel):
    page: PageNumber
    printed_page: str | None
    bbox: Box

    @model_validator(mode="after")
    def positive_area(self) -> Self:
        x0, y0, x1, y1 = self.bbox
        if not (0 <= x0 < x1 and 0 <= y0 < y1):
            raise ValueError("bbox must describe a positive area within top-left coordinates")
        return self


class Citation(StrictModel):
    section: str = Field(min_length=1)
    page: PageNumber
    type: ContentType
    label: str = ""

    @model_validator(mode="after")
    def public_label(self) -> Self:
        if self.type in {"table", "figure"}:
            if not re.fullmatch(rf"{self.type.title()} [A1-9]\.\d+\.\d+", self.label):
                raise ValueError("use the original table or figure label")
        elif self.label:
            raise ValueError("public text and formula labels must be empty")
        return self


class AskResponse(StrictModel):
    answer: str = Field(min_length=1)
    sources: list[Citation]


class Record(StrictModel):
    content_id: str = Field(min_length=1)
    type: ContentType
    chapter: str = Field(min_length=1)
    section: str = Field(min_length=1)
    subsection: str | None = None
    page: PageNumber
    printed_page: str | None
    label: str = ""
    caption: str = ""
    sources: list[SourceRegion] = Field(min_length=1)
    extraction_method: str = Field(min_length=1)
    verification_status: Status = "extracted"

    @model_validator(mode="after")
    def validate_sources(self) -> Self:
        first = self.sources[0]
        if (self.page, self.printed_page) != (first.page, first.printed_page):
            raise ValueError("primary page must match the first source region")
        if [s.page for s in self.sources] != sorted({s.page for s in self.sources}):
            raise ValueError("source regions must use unique pages in reading order")
        self.citation()
        return self

    def citation(self, page: int | None = None) -> Citation:
        selected = self.page if page is None else page
        if selected not in {source.page for source in self.sources}:
            raise ValueError("citation page is outside the record's source regions")
        return Citation(
            section=self.section, page=selected, type=self.type,
            label=self.label if self.type in {"figure", "table"} else "",
        )


class TextContent(StrictModel):
    kind: Literal["heading", "paragraph", "definition", "key_idea", "worked_example",
                  "chapter_summary", "exercise", "checklist", "callout"]
    text: str = Field(min_length=1)
    source_lines: list[str] = Field(min_length=1)


class TextRecord(Record):
    type: Literal["text"] = "text"
    content: TextContent


class TableContent(StrictModel):
    headers: list[str] = Field(min_length=2)
    rows: list[list[str]] = Field(min_length=1)
    column_group: str | None = None
    row_group: str | None = None

    @model_validator(mode="after")
    def rectangular(self) -> Self:
        width = len(self.headers)
        if any(len(row) != width for row in self.rows):
            raise ValueError("every table row must align with the header columns")
        return self


class TableRecord(Record):
    type: Literal["table"] = "table"
    content: TableContent


class FigureContent(StrictModel):
    image_path: str = Field(pattern=r"^figures/phase01/[a-f0-9]+/figure-[A1-9]\.\d+\.\d+\.png$")
    dpi: int = Field(ge=200, le=300)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


class FigureRecord(Record):
    type: Literal["figure"] = "figure"
    content: FigureContent


class FormulaContent(StrictModel):
    name: str = Field(min_length=1)
    source_form: Literal["numbered_equation", "inline_calculation", "table_expression", "prose_rule"]
    original_expression: str = Field(min_length=1)
    normalized_expression: str = Field(min_length=1)
    variable_definitions: dict[str, str] = Field(min_length=1)
    required_inputs: list[str] = Field(min_length=1)
    units: dict[str, str] = Field(min_length=1)
    restrictions: str = Field(min_length=1)
    source_excerpt: str = Field(min_length=1)
    equation_number: str | None = None
    related_content_ids: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_formula(self) -> Self:
        if not set(self.required_inputs).issubset(self.variable_definitions):
            raise ValueError("required inputs must have variable definitions")
        if (self.source_form == "numbered_equation") != (self.equation_number is not None):
            raise ValueError("numbered equations must carry the printed equation number")
        return self


class FormulaRecord(Record):
    type: Literal["formula"] = "formula"
    content: FormulaContent


DocumentRecord = Annotated[
    TextRecord | TableRecord | FigureRecord | FormulaRecord,
    Field(discriminator="type"),
]
RECORDS = TypeAdapter(list[DocumentRecord])
