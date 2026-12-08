"""Validated Pydantic schemas for Phase 02 multimodal intelligence and chunking."""

from typing import Literal, Self

from pydantic import Field, model_validator

from app.schemas import Citation, ContentType, PageNumber, StrictModel

FigureCategory = Literal[
    "workflow_diagram",
    "probability_plot",
    "optimisation_plot",
    "regression_plot",
    "tradeoff_curve",
    "classification_plot",
    "cross_validation_diagram",
    "roc_curve",
    "learning_curve",
    "decision_boundary_plot",
    "decision_tree",
    "impurity_curve",
    "svm_plot",
    "network_diagram",
    "activation_plot",
    "clustering_plot",
    "pca_plot",
]

VisualVerificationStatus = Literal["visually_verified", "visually_verified_with_source_ambiguity", "unverified"]
AuditStatus = Literal["verified", "verified_with_normalization", "verified_with_nuance"]
FormulaOrigin = Literal["explicitly_stated", "equivalently_derived"]
ChunkContentType = Literal["text", "table", "figure", "formula", "worked_example", "figure_facts", "table_rows"]
ChunkRole = Literal["atomic_parent", "linked_child", "semantic_chunk"]
RelationshipType = Literal[
    "table_explained_by",
    "figure_explained_by",
    "formula_grounded_in",
    "formula_applied_in",
    "definition_in_section",
    "parent_child",
]


class AxisSpec(StrictModel):
    panel: str = "main"
    x_label: str | None = None
    x_ticks: list[str] = Field(default_factory=list)
    x_unit: str | None = None
    y_label: str | None = None
    y_ticks: list[str] = Field(default_factory=list)
    y_unit: str | None = None
    colorbar_label: str | None = None
    colorbar_ticks: list[str] = Field(default_factory=list)


class VisibleNumber(StrictModel):
    value: str = Field(min_length=1)
    context: str = Field(min_length=1)
    exactness: Literal["exact_printed", "approximate_visual"]


class FigureDescription(StrictModel):
    figure_id: str = Field(min_length=1)
    figure_label: str = Field(pattern=r"^Figure [A1-9]\.\d+\.\d+$")
    original_caption: str = Field(min_length=1)
    chapter: str = Field(min_length=1)
    section: str = Field(min_length=1)
    page: PageNumber
    printed_page: str = Field(min_length=1)
    figure_category: FigureCategory
    crop_image_path: str = Field(pattern=r"^figures/phase01/[a-f0-9]+/figure-[A1-9]\.\d+\.\d+\.png$")
    crop_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    factual_visual_description: str = Field(min_length=20)
    explicit_labels_and_annotations: list[str] = Field(min_length=1)
    axes_and_units: list[AxisSpec] = Field(default_factory=list)
    legend_entries: list[str] = Field(default_factory=list)
    curves_and_relationships: list[str] = Field(default_factory=list)
    trends_and_comparisons: list[str] = Field(default_factory=list)
    visible_numerical_values: list[VisibleNumber] = Field(default_factory=list)
    visual_only_facts: list[str] = Field(default_factory=list)
    ambiguities_and_limitations: list[str] = Field(default_factory=list)
    verification_method: str = Field(min_length=1)
    verification_status: VisualVerificationStatus


class FigureDescriptionCollection(StrictModel):
    schema_version: str = "1.0"
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    phase01_run_id: str = Field(min_length=1)
    figures: list[FigureDescription] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_figures(self) -> Self:
        ids = [f.figure_id for f in self.figures]
        labels = [f.figure_label for f in self.figures]
        if len(ids) != len(set(ids)) or len(labels) != len(set(labels)):
            raise ValueError("figure_id and figure_label must be unique")
        return self


class DecisionCondition(StrictModel):
    feature: str = Field(min_length=1)
    operator: Literal[">", "=="]
    threshold: float | bool
    unit: str | None = None
    printed_question: str = Field(min_length=1)
    boundary_note: str = Field(min_length=1)


class DecisionTreeNode(StrictModel):
    node_id: str = Field(min_length=1)
    node_type: Literal["root", "internal", "leaf"]
    printed_text: str = Field(min_length=1)
    condition: DecisionCondition | None = None
    yes_target: str | None = None
    no_target: str | None = None
    outcome: str | None = None

    @model_validator(mode="after")
    def validate_node_kind(self) -> Self:
        if self.node_type == "leaf":
            if self.outcome is None or self.condition is not None or self.yes_target or self.no_target:
                raise ValueError("leaf nodes must specify outcome and omit condition/branches")
        else:
            if self.condition is None or not self.yes_target or not self.no_target or self.outcome is not None:
                raise ValueError("decision nodes must specify condition, yes_target, and no_target")
        return self


class DecisionPath(StrictModel):
    path_id: str = Field(min_length=1)
    conditions: list[str] = Field(min_length=1)
    branches: list[Literal["yes", "no"]] = Field(min_length=1)
    outcome: str = Field(min_length=1)
    readable_rule: str = Field(min_length=1)


class DecisionTreeSpec(StrictModel):
    tree_id: str = Field(min_length=1)
    figure_id: str = Field(min_length=1)
    figure_label: str = Field(pattern=r"^Figure [A1-9]\.\d+\.\d+$")
    section: str = Field(min_length=1)
    page: PageNumber
    printed_page: str = Field(min_length=1)
    crop_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    root_node_id: str = Field(min_length=1)
    nodes: list[DecisionTreeNode] = Field(min_length=1)
    root_to_leaf_paths: list[DecisionPath] = Field(min_length=1)
    ambiguities_and_limitations: list[str] = Field(default_factory=list)
    verification_status: VisualVerificationStatus

    @model_validator(mode="after")
    def validate_tree_graph(self) -> Self:
        by_id = {node.node_id: node for node in self.nodes}
        if len(by_id) != len(self.nodes):
            raise ValueError("decision tree node_ids must be unique")
        if self.root_node_id not in by_id or by_id[self.root_node_id].node_type != "root":
            raise ValueError("root_node_id must reference a root node")
        for node in self.nodes:
            if node.node_type != "leaf":
                if node.yes_target not in by_id or node.no_target not in by_id:
                    raise ValueError(f"node {node.node_id} points to unknown target")
        return self


class DecisionTreeCollection(StrictModel):
    schema_version: str = "1.0"
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    trees: list[DecisionTreeSpec] = Field(min_length=1)


class TableCellWrapCorrection(StrictModel):
    table_label: str = Field(pattern=r"^Table [A1-9]\.\d+\.\d+$")
    page: PageNumber
    location: str = Field(min_length=1)
    raw_text: str = Field(min_length=1)
    normalized_text: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class TableAuditRecord(StrictModel):
    table_label: str = Field(pattern=r"^Table [A1-9]\.\d+\.\d+$")
    content_id: str = Field(min_length=1)
    page: PageNumber
    printed_page: str = Field(min_length=1)
    row_count: int = Field(ge=1)
    column_count: int = Field(ge=2)
    audit_status: AuditStatus
    semantic_errors_found: int = Field(ge=0)
    notes: str = Field(min_length=1)


class FormulaAuditRecord(StrictModel):
    formula_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    page: PageNumber
    printed_page: str = Field(min_length=1)
    source_form: Literal["numbered_equation", "inline_calculation", "table_expression", "prose_rule"]
    origin: FormulaOrigin
    audit_status: AuditStatus
    additional_related_content_ids: list[str] = Field(default_factory=list)
    notes: str = Field(min_length=1)


class AuditCorrectionsRegistry(StrictModel):
    schema_version: str = "1.0"
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    phase01_run_id: str = Field(min_length=1)
    table_wrap_corrections: list[TableCellWrapCorrection] = Field(default_factory=list)
    table_audits: list[TableAuditRecord] = Field(min_length=1)
    formula_audits: list[FormulaAuditRecord] = Field(min_length=1)


class KnowledgeChunk(StrictModel):
    chunk_id: str = Field(min_length=1)
    parent_record_id: str = Field(min_length=1)
    parent_chunk_id: str | None = None
    contributing_record_ids: list[str] = Field(min_length=1)
    content_type: ChunkContentType
    public_citation_type: ContentType
    chunk_role: ChunkRole
    chapter: str = Field(min_length=1)
    section: str = Field(min_length=1)
    subsection: str | None = None
    page: PageNumber
    pages: list[PageNumber] = Field(min_length=1)
    printed_pages: list[str | None] = Field(min_length=1)
    source_label: str = ""
    public_label: str = ""
    caption: str = ""
    searchable_text: str = Field(min_length=1)
    verification_status: str = Field(min_length=1)
    content_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    token_count: int = Field(ge=1)
    token_count_method: str = Field(min_length=1)
    word_count: int = Field(ge=1)
    char_count: int = Field(ge=1)
    atomic: bool = False
    is_cross_page: bool = False
    embedding_truncation_risk: bool = False
    related_record_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, object] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_chunk(self) -> Self:
        if self.page != self.pages[0]:
            raise ValueError("primary page must match pages[0]")
        if self.pages != sorted(set(self.pages)):
            raise ValueError("pages must be unique and sorted")
        if len(self.pages) != len(self.printed_pages):
            raise ValueError("pages and printed_pages must have equal length")
        if self.is_cross_page != (len(self.pages) > 1):
            raise ValueError("is_cross_page must reflect len(pages) > 1")
        self.citation()
        return self

    def citation(self, page: int | None = None) -> Citation:
        selected = self.page if page is None else page
        if selected not in self.pages:
            raise ValueError("citation page is outside the chunk's contributing pages")
        return Citation(
            section=self.section,
            page=selected,
            type=self.public_citation_type,
            label=self.public_label,
        )

    def all_citations(self) -> list[Citation]:
        return [self.citation(p) for p in self.pages]


class EvidenceRelationship(StrictModel):
    relationship_id: str = Field(min_length=1)
    relationship_type: RelationshipType
    source_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class ExcludedSourceRecord(StrictModel):
    content_id: str = Field(min_length=1)
    type: ContentType
    page: PageNumber
    section: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class KnowledgeCorpus(StrictModel):
    schema_version: str = "1.0"
    source_pdf_filename: str = Field(min_length=1)
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    phase01_run_id: str = Field(min_length=1)
    phase02_run_id: str = Field(min_length=1)
    token_count_method: str = Field(min_length=1)
    chunking_config: dict[str, object]
    chunks: list[KnowledgeChunk] = Field(min_length=1)
    relationships: list[EvidenceRelationship] = Field(min_length=1)
    label_index: dict[str, list[str]] = Field(min_length=1)
    excluded_records: list[ExcludedSourceRecord] = Field(default_factory=list)
    figure_descriptions: list[FigureDescription] = Field(min_length=1)
    decision_trees: list[DecisionTreeSpec] = Field(min_length=1)


class ChunkLengthStats(StrictModel):
    count: int = Field(ge=0)
    min_tokens: int = Field(ge=0)
    median_tokens: float = Field(ge=0)
    mean_tokens: float = Field(ge=0)
    max_tokens: int = Field(ge=0)


class ChunkQualityReport(StrictModel):
    phase02_run_id: str = Field(min_length=1)
    token_count_method: str = Field(min_length=1)
    bge_safe_token_budget: int = Field(ge=1)
    total_chunks: int = Field(ge=1)
    chunk_counts_by_type: dict[str, int]
    chunk_counts_by_role: dict[str, int]
    overall_length_stats: ChunkLengthStats
    length_stats_by_type: dict[str, ChunkLengthStats]
    length_distribution_buckets: dict[str, int]
    total_source_pages: int = Field(ge=1)
    indexed_source_pages: list[int]
    excluded_only_pages: list[int]
    total_source_records: int = Field(ge=1)
    covered_source_records: int = Field(ge=1)
    excluded_source_records: int = Field(ge=0)
    uncovered_source_record_ids: list[str]
    duplicate_chunk_count: int = Field(ge=0)
    missing_metadata_count: int = Field(ge=0)
    atomic_preservation: dict[str, bool]
    oversized_parent_chunks: list[dict[str, object]]
    embedding_truncation_risk_chunks: list[dict[str, object]]
    unverified_chunk_count: int = Field(ge=0)
    figure_verification_coverage: dict[str, object]
    table_verification_coverage: dict[str, object]
    formula_verification_coverage: dict[str, object]
    cross_page_chunk_count: int = Field(ge=0)
    relationship_counts_by_type: dict[str, int]


class DiagnosticCheckResult(StrictModel):
    example_id: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    required_labels_or_pages: list[str] = Field(min_length=1)
    matched_chunk_ids: list[str] = Field(min_length=1)
    matched_parent_record_ids: list[str] = Field(min_length=1)
    evidence_verified: bool
    notes: str = Field(min_length=1)


class DiagnosticEvidenceReport(StrictModel):
    phase02_run_id: str = Field(min_length=1)
    all_passed: bool
    checks: list[DiagnosticCheckResult] = Field(min_length=1)


class Phase02Manifest(StrictModel):
    schema_version: str = "1.0"
    phase02_run_id: str = Field(min_length=1)
    source_pdf_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    phase01_manifest_path: str = Field(min_length=1)
    phase01_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    verified_inputs: dict[str, str] = Field(min_length=1)
    config: dict[str, object]
    counts: dict[str, int]
    corpus_path: str = Field(min_length=1)
    chunks_path: str = Field(min_length=1)
    quality_report_path: str = Field(min_length=1)
    diagnostic_report_path: str = Field(min_length=1)
    files: dict[str, str] = Field(min_length=1)
