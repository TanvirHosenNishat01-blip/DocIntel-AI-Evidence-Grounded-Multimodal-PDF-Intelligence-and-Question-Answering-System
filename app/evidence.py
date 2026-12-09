"""Read-only source previews resolved against the verified knowledge corpus."""

from pydantic import Field

from app.ingestion.phase02_schemas import KnowledgeCorpus
from app.schemas import Citation, StrictModel, TableContent


class FormulaPreview(StrictModel):
    name: str
    expression: str
    normalized_expression: str
    units: dict[str, str]


class FigurePreview(StrictModel):
    caption: str
    description: str
    image_id: str


class EvidencePreview(StrictModel):
    source: Citation
    caption: str = ""
    excerpts: list[str] = Field(default_factory=list)
    table: TableContent | None = None
    figure: FigurePreview | None = None
    formulas: list[FormulaPreview] = Field(default_factory=list)


def preview(corpus: KnowledgeCorpus, source: Citation) -> EvidencePreview | None:
    matches = [
        chunk for chunk in corpus.chunks
        if not chunk.parent_chunk_id and source.page in chunk.pages
        and chunk.citation(source.page) == source
    ]
    if not matches:
        return None

    chunk = matches[0]
    result = EvidencePreview(source=source, caption=chunk.caption)
    if source.type == "table":
        result.table = TableContent.model_validate(chunk.metadata["raw_table"])
    elif source.type == "figure":
        figure = next(item for item in corpus.figure_descriptions if item.figure_id == chunk.parent_record_id)
        result.figure = FigurePreview(
            caption=figure.original_caption, description=figure.factual_visual_description,
            image_id=figure.figure_label.removeprefix("Figure "),
        )
    elif source.type == "formula":
        result.formulas = [
            FormulaPreview(
                name=str(item.metadata["formula_name"]),
                expression=str(item.metadata["original_expression"]),
                normalized_expression=str(item.metadata["normalized_expression"]),
                units=item.metadata["units"],
            )
            for item in matches
        ]
    else:
        # Public citations identify a page and section, so several text
        # chunks can legitimately share one citation. Keep them distinct.
        result.excerpts = [
            item.searchable_text.split("\n", 1)[-1] if item.searchable_text.startswith("Chapter: ")
            else item.searchable_text for item in matches
        ]
    return result
