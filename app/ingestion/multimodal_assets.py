"""Load and verify curated Phase 02 multimodal descriptions, decision trees, and audits."""

from hashlib import sha256
from pathlib import Path
from typing import Any

from app.ingestion.phase02_schemas import (
    AuditCorrectionsRegistry,
    DecisionTreeCollection,
    DecisionTreeSpec,
    FigureDescription,
    FigureDescriptionCollection,
)
from app.schemas import DocumentRecord, TableContent

DEFAULT_VERIFIED_DIR = Path("data/verified")


def load_figure_descriptions(path: Path = DEFAULT_VERIFIED_DIR / "figure_descriptions.json") -> FigureDescriptionCollection:
    if not path.is_file():
        raise FileNotFoundError(f"Verified figure descriptions file not found: {path}")
    return FigureDescriptionCollection.model_validate_json(path.read_bytes())


def load_decision_trees(path: Path = DEFAULT_VERIFIED_DIR / "decision_trees.json") -> DecisionTreeCollection:
    if not path.is_file():
        raise FileNotFoundError(f"Verified decision trees file not found: {path}")
    return DecisionTreeCollection.model_validate_json(path.read_bytes())


def load_audit_corrections(path: Path = DEFAULT_VERIFIED_DIR / "audit_corrections.json") -> AuditCorrectionsRegistry:
    if not path.is_file():
        raise FileNotFoundError(f"Audit corrections registry not found: {path}")
    return AuditCorrectionsRegistry.model_validate_json(path.read_bytes())


def verify_figure_crop_hashes(
    descriptions: FigureDescriptionCollection,
    data_root: Path,
    records: list[DocumentRecord],
) -> None:
    """Ensure every figure description matches its Phase 01 record and on-disk PNG crop SHA-256."""
    figure_records = {r.content_id: r for r in records if r.type == "figure"}
    desc_by_id = {f.figure_id: f for f in descriptions.figures}
    if set(figure_records) != set(desc_by_id):
        missing = sorted(set(figure_records) - set(desc_by_id))
        extra = sorted(set(desc_by_id) - set(figure_records))
        raise ValueError(f"Figure inventory mismatch: missing={missing}, extra={extra}")

    for fig_id, rec in figure_records.items():
        desc = desc_by_id[fig_id]
        if desc.figure_label != rec.label:
            raise ValueError(f"Figure label mismatch for {fig_id}: {desc.figure_label} != {rec.label}")
        if desc.original_caption != rec.caption:
            raise ValueError(f"Figure caption mismatch for {fig_id}")
        if desc.page != rec.page or desc.section != rec.section or desc.chapter != rec.chapter:
            raise ValueError(f"Figure metadata mismatch for {fig_id}")
        if desc.crop_image_path != rec.content.image_path:
            raise ValueError(f"Figure crop path mismatch for {fig_id}")
        crop_path = data_root / desc.crop_image_path
        if not crop_path.is_file():
            raise FileNotFoundError(f"Referenced figure crop is missing: {crop_path}")
        actual_hash = sha256(crop_path.read_bytes()).hexdigest()
        if actual_hash != desc.crop_sha256:
            raise ValueError(
                f"Figure crop SHA-256 mismatch for {fig_id}: expected {desc.crop_sha256}, got {actual_hash}"
            )


def normalize_table_cell(table_label: str, raw_text: str, corrections: AuditCorrectionsRegistry) -> str:
    """Apply documented discretionary line-wrap normalizations without mutating Phase 01 tables."""
    for corr in corrections.table_wrap_corrections:
        if corr.table_label == table_label and corr.raw_text == raw_text:
            return corr.normalized_text
    # Preserve genuine hyphens/en-dashes across wraps (e.g., long-term, high-dimensional, expectation–maximisation)
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if not lines:
        return ""
    merged = lines[0]
    for nxt in lines[1:]:
        if merged.endswith(("-", "–")):
            merged = f"{merged}{nxt}"
        else:
            merged = f"{merged} {nxt}"
    return merged


def normalize_table_content(
    table_label: str,
    content: TableContent,
    corrections: AuditCorrectionsRegistry,
) -> tuple[list[str], list[list[str]]]:
    """Return normalized (headers, rows) suitable for clean lexical and semantic indexing."""
    headers = [normalize_table_cell(table_label, h, corrections) for h in content.headers]
    rows = [
        [normalize_table_cell(table_label, cell, corrections) for cell in row]
        for row in content.rows
    ]
    return headers, rows


def format_figure_searchable_text(desc: FigureDescription) -> str:
    """Build a structured, factual, retrieval-ready text representation for a verified figure."""
    lines = [
        f"{desc.figure_label}: {desc.original_caption}",
        f"Chapter: {desc.chapter} | Section: {desc.section} | PDF Page: {desc.page} (Printed page: {desc.printed_page})",
        f"Category: {desc.figure_category.replace('_', ' ')}",
        f"Visual description: {desc.factual_visual_description}",
    ]
    if desc.explicit_labels_and_annotations:
        lines.append("Labels and annotations: " + "; ".join(desc.explicit_labels_and_annotations) + ".")
    if desc.axes_and_units:
        axis_parts = []
        for ax in desc.axes_and_units:
            parts = [f"panel={ax.panel}"]
            if ax.x_label:
                parts.append(f"x={ax.x_label}" + (f" ({ax.x_unit})" if ax.x_unit else ""))
            if ax.x_ticks:
                parts.append(f"x_ticks=[{', '.join(ax.x_ticks)}]")
            if ax.y_label:
                parts.append(f"y={ax.y_label}" + (f" ({ax.y_unit})" if ax.y_unit else ""))
            if ax.y_ticks:
                parts.append(f"y_ticks=[{', '.join(ax.y_ticks)}]")
            if ax.colorbar_label:
                parts.append(f"colorbar={ax.colorbar_label}")
            axis_parts.append("; ".join(parts))
        lines.append("Axes and units: " + " | ".join(axis_parts) + ".")
    if desc.legend_entries:
        lines.append("Legend: " + "; ".join(desc.legend_entries) + ".")
    if desc.curves_and_relationships:
        lines.append("Relationships: " + " ".join(desc.curves_and_relationships))
    if desc.trends_and_comparisons:
        lines.append("Trends and comparisons: " + " ".join(desc.trends_and_comparisons))
    if desc.visible_numerical_values:
        nums = [f"{v.value} ({v.context}; {v.exactness})" for v in desc.visible_numerical_values]
        lines.append("Visible numerical values: " + "; ".join(nums) + ".")
    if desc.visual_only_facts:
        lines.append("Visual-only facts: " + " ".join(desc.visual_only_facts))
    if desc.ambiguities_and_limitations:
        lines.append("Limitations and ambiguities: " + " ".join(desc.ambiguities_and_limitations))
    return "\n".join(lines)


def evaluate_decision_tree(tree: DecisionTreeSpec, inputs: dict[str, Any]) -> dict[str, Any]:
    """Deterministically traverse a structured decision tree without inventing branches.

    Returns a trace dictionary containing outcome, visited_nodes, path_branches, and path_steps.
    Raises KeyError if a required input feature along the traversed branch is missing.
    """
    by_id = {node.node_id: node for node in tree.nodes}
    current = by_id[tree.root_node_id]
    visited_nodes: list[str] = []
    branches: list[str] = []
    steps: list[str] = []

    while True:
        visited_nodes.append(current.node_id)
        if current.node_type == "leaf":
            return {
                "tree_id": tree.tree_id,
                "figure_label": tree.figure_label,
                "page": tree.page,
                "section": tree.section,
                "outcome": current.outcome,
                "visited_nodes": visited_nodes,
                "branches": branches,
                "steps": steps,
            }

        cond = current.condition
        assert cond is not None
        if cond.feature not in inputs or inputs[cond.feature] is None:
            raise KeyError(
                f"Missing required feature '{cond.feature}' for decision node '{current.printed_text}'"
            )
        value = inputs[cond.feature]
        if cond.operator == ">":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Feature '{cond.feature}' must be numeric, got {type(value).__name__}")
            assert isinstance(cond.threshold, (int, float)) and not isinstance(cond.threshold, bool)
            is_yes = float(value) > float(cond.threshold)
        elif cond.operator == "==":
            if not isinstance(value, bool):
                raise TypeError(f"Feature '{cond.feature}' must be boolean, got {type(value).__name__}")
            is_yes = value is cond.threshold
        else:
            raise ValueError(f"Unsupported operator: {cond.operator}")

        branch = "yes" if is_yes else "no"
        branches.append(branch)
        steps.append(f"{current.printed_text} ({cond.feature}={value}) -> {branch}")
        next_id = current.yes_target if is_yes else current.no_target
        assert next_id is not None
        current = by_id[next_id]
