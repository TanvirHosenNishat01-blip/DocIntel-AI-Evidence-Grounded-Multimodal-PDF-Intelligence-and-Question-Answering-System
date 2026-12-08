"""Structure-aware semantic chunking and retrieval-ready knowledge corpus builder (Phase 02)."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
import logging
from pathlib import Path
import re
from statistics import mean, median
from tempfile import NamedTemporaryFile

from pydantic import ValidationError

from app.ingestion.book_layout import BOOK_SHA256, PAGE_COUNT
from app.ingestion.multimodal_assets import (
    DEFAULT_VERIFIED_DIR,
    evaluate_decision_tree,
    format_figure_searchable_text,
    load_audit_corrections,
    load_decision_trees,
    load_figure_descriptions,
    normalize_table_content,
    verify_figure_crop_hashes,
)
from app.ingestion.phase02_schemas import (
    AuditCorrectionsRegistry,
    ChunkLengthStats,
    ChunkQualityReport,
    DecisionTreeSpec,
    DiagnosticCheckResult,
    DiagnosticEvidenceReport,
    EvidenceRelationship,
    ExcludedSourceRecord,
    FigureDescription,
    KnowledgeChunk,
    KnowledgeCorpus,
    Phase02Manifest,
)
from app.schemas import DocumentRecord, FigureRecord, FormulaRecord, RECORDS, TableRecord, TextRecord

LOG = logging.getLogger(__name__)

DEFAULT_PHASE01_MANIFEST = Path("data/processed/phase01/7a4021f0172eb239/manifest.json")
DEFAULT_DATA_DIR = Path("data")
TOKEN_COUNT_METHOD = "deterministic_subword_estimate_v1"
BGE_SAFE_TOKEN_BUDGET = 450

_TOKEN_RX = re.compile(r"[A-Za-z]+|\d+(?:\.\d+)?|[^\sA-Za-z0-9]")
_SENTENCE_SPLIT_RX = re.compile(r"(?<=[.!?])\s+")
_LABEL_REF_RX = re.compile(r"\b(Table|Figure)\s+([1-9A]\.\d+\.\d+)\b")


@dataclass(frozen=True)
class ChunkingConfig:
    target_min_tokens: int = 250
    target_max_tokens: int = 380
    hard_max_tokens: int = 430
    overlap_target_tokens: int = 50
    table_child_split_threshold: int = 300
    table_child_rows_per_chunk: int = 3
    figure_child_split_threshold: int = 420
    bge_safe_token_budget: int = BGE_SAFE_TOKEN_BUDGET

    def as_dict(self) -> dict[str, object]:
        return {
            "target_min_tokens": self.target_min_tokens,
            "target_max_tokens": self.target_max_tokens,
            "hard_max_tokens": self.hard_max_tokens,
            "overlap_target_tokens": self.overlap_target_tokens,
            "table_child_split_threshold": self.table_child_split_threshold,
            "table_child_rows_per_chunk": self.table_child_rows_per_chunk,
            "figure_child_split_threshold": self.figure_child_split_threshold,
            "bge_safe_token_budget": self.bge_safe_token_budget,
            "token_count_method": TOKEN_COUNT_METHOD,
        }


def estimate_tokens(text: str) -> int:
    """Deterministic subword-aware token estimator without requiring external model downloads.

    Counts alphabetic words, numbers, and individual punctuation/operator tokens, plus a
    transparent subword surcharge for long alphabetic words (> 8 characters) to approximate
    BGE WordPiece tokenization.
    """
    tokens = _TOKEN_RX.findall(text)
    total = 0
    for tok in tokens:
        total += 1
        if tok.isalpha() and len(tok) > 8:
            total += (len(tok) - 5) // 6
    return max(total, 1)


def _word_count(text: str) -> int:
    return max(len(text.split()), 1)


def _fingerprint(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return cleaned[:48] or "section"


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def _publish(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        return
    with NamedTemporaryFile(dir=path.parent, prefix=".write-", suffix=".tmp", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.close()
            tmp_path.replace(path)
        finally:
            tmp_path.unlink(missing_ok=True)


def _verify_phase01_manifest(manifest_path: Path, data_root: Path) -> tuple[dict, list[DocumentRecord], str]:
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Phase 01 manifest not found: {manifest_path}")
    manifest_bytes = manifest_path.read_bytes()
    manifest_hash = sha256(manifest_bytes).hexdigest()
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Phase 01 manifest is corrupt or unreadable: {manifest_path}") from exc

    source = manifest.get("source", {})
    if source.get("sha256") != BOOK_SHA256 or source.get("pages") != PAGE_COUNT:
        raise ValueError("Phase 01 manifest does not match the verified Machine Learning Essentials edition")
    if source.get("filename") != "Machine_Learning_Essentials.pdf":
        raise ValueError(f"Unsupported non-reference source filename in manifest: {source.get('filename')}")

    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("Phase 01 manifest is missing hashed file entries")
    for rel_path, expected_hash in files.items():
        target = data_root / rel_path
        if not target.is_file():
            raise FileNotFoundError(f"Phase 01 artifact missing: {target}")
        actual_hash = sha256(target.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f"Phase 01 artifact hash mismatch for {rel_path}")

    records_path = data_root / manifest["records"]
    records = RECORDS.validate_json(records_path.read_bytes())
    return manifest, records, manifest_hash


def _extract_overlap_tail(text: str, target_tokens: int) -> str:
    """Take trailing complete sentence(s) up to target_tokens for intra-section overlap."""
    if target_tokens <= 0:
        return ""
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RX.split(text.strip()) if s.strip()]
    if len(sentences) <= 1:
        return ""
    picked: list[str] = []
    running = 0
    for sentence in reversed(sentences):
        stoks = estimate_tokens(sentence)
        if picked and running + stoks > target_tokens + 15:
            break
        picked.append(sentence)
        running += stoks
        if running >= target_tokens:
            break
    picked.reverse()
    overlap = " ".join(picked)
    # Never copy nearly the entire previous chunk as overlap.
    if estimate_tokens(overlap) >= int(estimate_tokens(text) * 0.55):
        return sentences[-1] if estimate_tokens(sentences[-1]) <= target_tokens + 20 else ""
    return overlap


def _merge_pages(records: list[DocumentRecord]) -> tuple[list[int], list[str | None]]:
    page_map: dict[int, str | None] = {}
    for rec in records:
        for region in rec.sources:
            page_map[region.page] = region.printed_page
    pages = sorted(page_map)
    return pages, [page_map[p] for p in pages]


def _make_chunk(
    *,
    chunk_id: str,
    parent_record_id: str,
    parent_chunk_id: str | None,
    contributing_record_ids: list[str],
    content_type: str,
    public_citation_type: str,
    chunk_role: str,
    chapter: str,
    section: str,
    subsection: str | None,
    pages: list[int],
    printed_pages: list[str | None],
    source_label: str,
    public_label: str,
    caption: str,
    searchable_text: str,
    verification_status: str,
    atomic: bool,
    config: ChunkingConfig,
    related_record_ids: list[str] | None = None,
    metadata: dict[str, object] | None = None,
) -> KnowledgeChunk:
    toks = estimate_tokens(searchable_text)
    return KnowledgeChunk(
        chunk_id=chunk_id,
        parent_record_id=parent_record_id,
        parent_chunk_id=parent_chunk_id,
        contributing_record_ids=list(dict.fromkeys(contributing_record_ids)),
        content_type=content_type,  # type: ignore[arg-type]
        public_citation_type=public_citation_type,  # type: ignore[arg-type]
        chunk_role=chunk_role,  # type: ignore[arg-type]
        chapter=chapter,
        section=section,
        subsection=subsection,
        page=pages[0],
        pages=pages,
        printed_pages=printed_pages,
        source_label=source_label,
        public_label=public_label,
        caption=caption,
        searchable_text=searchable_text,
        verification_status=verification_status,
        content_fingerprint=_fingerprint(searchable_text),
        token_count=toks,
        token_count_method=TOKEN_COUNT_METHOD,
        word_count=_word_count(searchable_text),
        char_count=len(searchable_text),
        atomic=atomic,
        is_cross_page=len(pages) > 1,
        embedding_truncation_risk=toks > config.bge_safe_token_budget,
        related_record_ids=list(dict.fromkeys(related_record_ids or [])),
        metadata=metadata or {},
    )


def _format_table_markdown(
    headers: list[str],
    rows: list[list[str]],
    row_group: str | None,
    column_group: str | None,
) -> str:
    def row_line(cells: list[str]) -> str:
        return "| " + " | ".join(c.replace("|", r"\|") for c in cells) + " |"

    lines: list[str] = []
    if row_group or column_group:
        lines.append(f"Axes: Rows are {row_group}; Columns are {column_group}.")
    lines.append(row_line(headers))
    lines.append(row_line(["---"] * len(headers)))
    for row in rows:
        lines.append(row_line(row))
    return "\n".join(lines)


def _format_table_row_facts(
    headers: list[str],
    rows: list[list[str]],
    row_group: str | None,
    column_group: str | None,
) -> list[str]:
    facts: list[str] = []
    first_hdr = headers[0].strip()
    for row in rows:
        lead_key = first_hdr or (row_group or "Property")
        lead_val = row[0]
        pairs = []
        for h, val in zip(headers[1:], row[1:], strict=True):
            col_name = f"{column_group} {h}" if column_group else h
            pairs.append(f"{col_name} = {val}")
        facts.append(f"- {lead_key}: {lead_val} -> " + "; ".join(pairs) + ".")
    return facts


def _build_text_chunks(
    text_records: list[TextRecord],
    prefix: str,
    config: ChunkingConfig,
) -> tuple[list[KnowledgeChunk], list[ExcludedSourceRecord], list[TextRecord]]:
    """Build ordinary semantic text chunks and atomic worked-example chunks.

    Returns (chunks, excluded_records, deferred_headings) where deferred_headings are
    headings whose section contains no body text (e.g. A.1 Algorithm Selection Guide) so
    they can be linked to the section's table/figure records.
    """
    chunks: list[KnowledgeChunk] = []
    excluded: list[ExcludedSourceRecord] = []
    deferred_headings: list[TextRecord] = []

    # Separate Contents navigation furniture, worked examples, and body/heading records.
    worked_examples: list[TextRecord] = []
    section_groups: list[tuple[tuple[str, str, str | None], list[TextRecord]]] = []
    group_map: dict[tuple[str, str, str | None], list[TextRecord]] = {}

    for rec in text_records:
        if rec.section == "Contents":
            excluded.append(
                ExcludedSourceRecord(
                    content_id=rec.content_id,
                    type="text",
                    page=rec.page,
                    section=rec.section,
                    reason=(
                        "Excluded table-of-contents navigation furniture with dot-leaders and "
                        "printed page numbers to avoid lexical noise and printed-vs-PDF page confusion."
                    ),
                )
            )
            continue
        if rec.content.kind == "worked_example":
            worked_examples.append(rec)
            continue
        key = (rec.chapter, rec.section, rec.subsection)
        if key not in group_map:
            group_map[key] = []
            section_groups.append((key, group_map[key]))
        group_map[key].append(rec)

    # 1. Atomic worked example chunks (never split!)
    for rec in worked_examples:
        pages, printed = _merge_pages([rec])
        header = f"Chapter: {rec.chapter} | Section: {rec.section} | PDF Page: {rec.page}"
        searchable = f"{header}\n{rec.content.text}"
        slug_id = _slug(rec.label.removeprefix("Worked Example:").strip() or rec.content_id)
        chunks.append(
            _make_chunk(
                chunk_id=f"{prefix}:chunk:worked_example:{rec.page:02d}:{slug_id}",
                parent_record_id=rec.content_id,
                parent_chunk_id=None,
                contributing_record_ids=[rec.content_id],
                content_type="worked_example",
                public_citation_type="text",
                chunk_role="atomic_parent",
                chapter=rec.chapter,
                section=rec.section,
                subsection=rec.subsection,
                pages=pages,
                printed_pages=printed,
                source_label=rec.label,
                public_label="",
                caption="",
                searchable_text=searchable,
                verification_status=rec.verification_status,
                atomic=True,
                config=config,
                metadata={
                    "text_kind": "worked_example",
                    "worked_example_title": rec.label,
                },
            )
        )

    # 2. Section-scoped ordinary text, definitions, chapter summaries, checklists, exercises
    section_counter: Counter[str] = Counter()
    for (chapter, section, subsection), recs in section_groups:
        headings = [r for r in recs if r.content.kind == "heading"]
        body = [r for r in recs if r.content.kind != "heading"]
        if not body:
            deferred_headings.extend(headings)
            continue

        heading_ids = [h.content_id for h in headings]
        sec_slug = _slug(f"{section}-{subsection}" if subsection else section)
        context_prefix = f"Chapter: {chapter} | Section: {section}" + (
            f" | Subsection: {subsection}" if subsection else ""
        )

        # Keep chapter summaries, cover, and checklist cohesive and atomic.
        kinds = {r.content.kind for r in body}
        if section == "Cover" or kinds == {"chapter_summary"} or "checklist" in kinds:
            section_counter[sec_slug] += 1
            pages, printed = _merge_pages(headings + body)
            combined_body = "\n\n".join(r.content.text for r in body)
            searchable = f"{context_prefix}\n{combined_body}"
            labels = [r.label for r in body if r.label]
            is_atomic = "chapter_summary" in kinds or "checklist" in kinds
            chunks.append(
                _make_chunk(
                    chunk_id=f"{prefix}:chunk:text:{sec_slug}:{section_counter[sec_slug]:02d}",
                    parent_record_id=body[0].content_id,
                    parent_chunk_id=None,
                    contributing_record_ids=heading_ids + [r.content_id for r in body],
                    content_type="text",
                    public_citation_type="text",
                    chunk_role="atomic_parent" if is_atomic else "semantic_chunk",
                    chapter=chapter,
                    section=section,
                    subsection=subsection,
                    pages=pages,
                    printed_pages=printed,
                    source_label="; ".join(labels) if labels else (subsection or section),
                    public_label="",
                    caption="",
                    searchable_text=searchable,
                    verification_status="source_verified",
                    atomic=is_atomic,
                    config=config,
                    metadata={
                        "text_kinds": sorted(kinds),
                        "definition_labels": [r.label for r in body if r.content.kind == "definition"],
                    },
                )
            )
            continue

        # Pack semantic units within target window (250–380 tokens) with 40–60 token intra-section overlap.
        buckets: list[list[TextRecord]] = []
        current: list[TextRecord] = []
        prefix_tokens = estimate_tokens(context_prefix)
        current_tokens = prefix_tokens

        for rec in body:
            rec_tokens = estimate_tokens(rec.content.text)
            if current and current_tokens + rec_tokens > config.target_max_tokens:
                # Prefer flushing once we are above target_min_tokens, or if adding would exceed hard_max_tokens.
                if current_tokens >= config.target_min_tokens or current_tokens + rec_tokens > config.hard_max_tokens:
                    buckets.append(current)
                    current = [rec]
                    current_tokens = prefix_tokens + rec_tokens
                    continue
            current.append(rec)
            current_tokens += rec_tokens
        if current:
            buckets.append(current)

        # Merge a tiny trailing tail (< 90 tokens) back into previous bucket if it stays within hard_max_tokens.
        if len(buckets) >= 2:
            last_body_tokens = sum(estimate_tokens(r.content.text) for r in buckets[-1])
            prev_body_tokens = sum(estimate_tokens(r.content.text) for r in buckets[-2])
            if last_body_tokens < 90 and prefix_tokens + prev_body_tokens + last_body_tokens <= config.hard_max_tokens:
                buckets[-2].extend(buckets.pop())

        prev_body_text = ""
        for idx, bucket in enumerate(buckets):
            section_counter[sec_slug] += 1
            include_headings = heading_ids if idx == 0 else []
            contributing = include_headings + [r.content_id for r in bucket]
            source_recs: list[DocumentRecord] = (headings if idx == 0 else []) + list(bucket)
            pages, printed = _merge_pages(source_recs)
            body_text = "\n\n".join(r.content.text for r in bucket)
            overlap_text = ""
            if idx > 0 and subsection != "Exercises":
                candidate = _extract_overlap_tail(prev_body_text, config.overlap_target_tokens)
                if candidate and estimate_tokens(f"{context_prefix}\n{candidate}\n\n{body_text}") <= config.hard_max_tokens:
                    overlap_text = candidate
            if overlap_text:
                searchable = f"{context_prefix}\n[Context overlap] {overlap_text}\n\n{body_text}"
            else:
                searchable = f"{context_prefix}\n{body_text}"
            prev_body_text = body_text

            def_labels = [r.label for r in bucket if r.content.kind == "definition"]
            chunks.append(
                _make_chunk(
                    chunk_id=f"{prefix}:chunk:text:{sec_slug}:{section_counter[sec_slug]:02d}",
                    parent_record_id=bucket[0].content_id,
                    parent_chunk_id=None,
                    contributing_record_ids=contributing,
                    content_type="text",
                    public_citation_type="text",
                    chunk_role="semantic_chunk",
                    chapter=chapter,
                    section=section,
                    subsection=subsection,
                    pages=pages,
                    printed_pages=printed,
                    source_label="; ".join(def_labels) if def_labels else (subsection or section),
                    public_label="",
                    caption="",
                    searchable_text=searchable,
                    verification_status="source_verified",
                    atomic=False,
                    config=config,
                    metadata={
                        "text_kinds": sorted({r.content.kind for r in bucket}),
                        "definition_labels": def_labels,
                        "has_overlap": bool(overlap_text),
                        "overlap_tokens": estimate_tokens(overlap_text) if overlap_text else 0,
                    },
                )
            )

    return chunks, excluded, deferred_headings


def _build_table_chunks(
    table_records: list[TableRecord],
    corrections: AuditCorrectionsRegistry,
    prefix: str,
    config: ChunkingConfig,
    deferred_headings_by_section: dict[str, list[TextRecord]],
) -> tuple[list[KnowledgeChunk], list[EvidenceRelationship]]:
    chunks: list[KnowledgeChunk] = []
    relationships: list[EvidenceRelationship] = []
    audit_by_label = {a.table_label: a for a in corrections.table_audits}

    for rec in table_records:
        table_num = rec.label.split()[-1]
        norm_headers, norm_rows = normalize_table_content(rec.label, rec.content, corrections)
        audit = audit_by_label[rec.label]
        md_text = _format_table_markdown(norm_headers, norm_rows, rec.content.row_group, rec.content.column_group)
        row_facts = _format_table_row_facts(norm_headers, norm_rows, rec.content.row_group, rec.content.column_group)

        searchable = "\n".join(
            [
                f"{rec.label}: {rec.caption}",
                f"Chapter: {rec.chapter} | Section: {rec.section} | PDF Page: {rec.page} (Printed page: {rec.printed_page})",
                md_text,
                "Row-column summary:",
                *row_facts,
            ]
        )

        extra_headings = deferred_headings_by_section.pop(rec.section, [])
        contributing = [h.content_id for h in extra_headings] + [rec.content_id]
        pages, printed = _merge_pages([*extra_headings, rec])

        parent_chunk = _make_chunk(
            chunk_id=f"{prefix}:chunk:table:{table_num}",
            parent_record_id=rec.content_id,
            parent_chunk_id=None,
            contributing_record_ids=contributing,
            content_type="table",
            public_citation_type="table",
            chunk_role="atomic_parent",
            chapter=rec.chapter,
            section=rec.section,
            subsection=rec.subsection,
            pages=pages,
            printed_pages=printed,
            source_label=rec.label,
            public_label=rec.label,
            caption=rec.caption,
            searchable_text=searchable,
            verification_status=audit.audit_status,
            atomic=True,
            config=config,
            metadata={
                "row_count": len(rec.content.rows),
                "column_count": len(rec.content.headers),
                "raw_table": rec.content.model_dump(mode="json"),
                "normalized_table": {
                    "headers": norm_headers,
                    "rows": norm_rows,
                    "row_group": rec.content.row_group,
                    "column_group": rec.content.column_group,
                },
                "audit_notes": audit.notes,
            },
        )
        chunks.append(parent_chunk)

        # Create header-preserving linked row-group retrieval children when the complete table is large.
        if parent_chunk.token_count > config.table_child_split_threshold:
            step = config.table_child_rows_per_chunk
            for group_idx, start in enumerate(range(0, len(norm_rows), step), 1):
                sub_rows = norm_rows[start : start + step]
                sub_facts = row_facts[start : start + step]
                sub_md = _format_table_markdown(
                    norm_headers, sub_rows, rec.content.row_group, rec.content.column_group
                )
                child_text = "\n".join(
                    [
                        f"{rec.label} (rows {start + 1}–{start + len(sub_rows)} of {len(norm_rows)}): {rec.caption}",
                        f"Chapter: {rec.chapter} | Section: {rec.section} | PDF Page: {rec.page}",
                        sub_md,
                        *sub_facts,
                    ]
                )
                child_chunk = _make_chunk(
                    chunk_id=f"{prefix}:chunk:table_rows:{table_num}:{group_idx:02d}",
                    parent_record_id=rec.content_id,
                    parent_chunk_id=parent_chunk.chunk_id,
                    contributing_record_ids=[rec.content_id],
                    content_type="table_rows",
                    public_citation_type="table",
                    chunk_role="linked_child",
                    chapter=rec.chapter,
                    section=rec.section,
                    subsection=rec.subsection,
                    pages=[rec.page],
                    printed_pages=[rec.printed_page],
                    source_label=rec.label,
                    public_label=rec.label,
                    caption=rec.caption,
                    searchable_text=child_text,
                    verification_status=audit.audit_status,
                    atomic=False,
                    config=config,
                    related_record_ids=[rec.content_id],
                    metadata={
                        "row_indices_1based": list(range(start + 1, start + len(sub_rows) + 1)),
                        "total_parent_rows": len(norm_rows),
                        "headers": norm_headers,
                    },
                )
                chunks.append(child_chunk)
                relationships.append(
                    EvidenceRelationship(
                        relationship_id=f"rel:parent_child:{parent_chunk.chunk_id}->{child_chunk.chunk_id}",
                        relationship_type="parent_child",
                        source_id=parent_chunk.chunk_id,
                        target_id=child_chunk.chunk_id,
                        detail=f"Header-preserving retrieval slice (rows {start + 1}–{start + len(sub_rows)}) of atomic {rec.label}.",
                    )
                )

    return chunks, relationships


def _build_figure_chunks(
    figure_records: list[FigureRecord],
    descriptions: list[FigureDescription],
    decision_trees: list[DecisionTreeSpec],
    prefix: str,
    config: ChunkingConfig,
) -> tuple[list[KnowledgeChunk], list[EvidenceRelationship]]:
    chunks: list[KnowledgeChunk] = []
    relationships: list[EvidenceRelationship] = []
    desc_by_id = {d.figure_id: d for d in descriptions}
    tree_by_fig_id = {t.figure_id: t for t in decision_trees}

    for rec in figure_records:
        fig_num = rec.label.split()[-1]
        desc = desc_by_id[rec.content_id]
        searchable = format_figure_searchable_text(desc)
        parent_chunk = _make_chunk(
            chunk_id=f"{prefix}:chunk:figure:{fig_num}",
            parent_record_id=rec.content_id,
            parent_chunk_id=None,
            contributing_record_ids=[rec.content_id],
            content_type="figure",
            public_citation_type="figure",
            chunk_role="atomic_parent",
            chapter=rec.chapter,
            section=rec.section,
            subsection=rec.subsection,
            pages=[rec.page],
            printed_pages=[rec.printed_page],
            source_label=rec.label,
            public_label=rec.label,
            caption=rec.caption,
            searchable_text=searchable,
            verification_status=desc.verification_status,
            atomic=True,
            config=config,
            metadata={
                "figure_category": desc.figure_category,
                "crop_image_path": desc.crop_image_path,
                "crop_sha256": desc.crop_sha256,
                "explicit_labels_and_annotations": desc.explicit_labels_and_annotations,
                "visible_numerical_values": [v.model_dump(mode="json") for v in desc.visible_numerical_values],
                "visual_only_facts": desc.visual_only_facts,
                "ambiguities_and_limitations": desc.ambiguities_and_limitations,
                "has_decision_tree": rec.content_id in tree_by_fig_id,
            },
        )
        chunks.append(parent_chunk)

        # Emit compact linked structured visual-facts child chunk for decision trees or large figures.
        tree = tree_by_fig_id.get(rec.content_id)
        if tree is not None or parent_chunk.token_count > config.figure_child_split_threshold:
            fact_lines = [
                f"{rec.label} structured visual facts: {rec.caption}",
                f"Chapter: {rec.chapter} | Section: {rec.section} | PDF Page: {rec.page}",
            ]
            if desc.explicit_labels_and_annotations:
                fact_lines.append("Labels: " + "; ".join(desc.explicit_labels_and_annotations) + ".")
            if desc.visible_numerical_values:
                fact_lines.append(
                    "Numbers: "
                    + "; ".join(f"{v.value} ({v.context}; {v.exactness})" for v in desc.visible_numerical_values)
                    + "."
                )
            if desc.visual_only_facts:
                fact_lines.append("Visual-only facts: " + " ".join(desc.visual_only_facts))
            if tree is not None:
                fact_lines.append("Decision tree rules (root to leaf):")
                for path in tree.root_to_leaf_paths:
                    fact_lines.append(f"- {path.readable_rule}")
            if desc.ambiguities_and_limitations:
                fact_lines.append("Ambiguities: " + " ".join(desc.ambiguities_and_limitations))

            child_chunk = _make_chunk(
                chunk_id=f"{prefix}:chunk:figure_facts:{fig_num}",
                parent_record_id=rec.content_id,
                parent_chunk_id=parent_chunk.chunk_id,
                contributing_record_ids=[rec.content_id],
                content_type="figure_facts",
                public_citation_type="figure",
                chunk_role="linked_child",
                chapter=rec.chapter,
                section=rec.section,
                subsection=rec.subsection,
                pages=[rec.page],
                printed_pages=[rec.printed_page],
                source_label=rec.label,
                public_label=rec.label,
                caption=rec.caption,
                searchable_text="\n".join(fact_lines),
                verification_status=desc.verification_status,
                atomic=True,
                config=config,
                related_record_ids=[rec.content_id],
                metadata={
                    "crop_sha256": desc.crop_sha256,
                    "decision_tree_id": tree.tree_id if tree else None,
                    "visual_only_facts": desc.visual_only_facts,
                },
            )
            chunks.append(child_chunk)
            relationships.append(
                EvidenceRelationship(
                    relationship_id=f"rel:parent_child:{parent_chunk.chunk_id}->{child_chunk.chunk_id}",
                    relationship_type="parent_child",
                    source_id=parent_chunk.chunk_id,
                    target_id=child_chunk.chunk_id,
                    detail=f"Structured visual facts and rules linked to atomic {rec.label}.",
                )
            )

    return chunks, relationships


def _build_formula_chunks(
    formula_records: list[FormulaRecord],
    by_id: dict[str, DocumentRecord],
    corrections: AuditCorrectionsRegistry,
    prefix: str,
    config: ChunkingConfig,
) -> list[KnowledgeChunk]:
    chunks: list[KnowledgeChunk] = []
    audit_by_id = {a.formula_id: a for a in corrections.formula_audits}

    for rec in formula_records:
        key = rec.content_id.split(":")[-1]
        c = rec.content
        audit = audit_by_id[rec.content_id]
        anchor = by_id[c.related_content_ids[0]]

        if anchor.type == "text":
            context_excerpt = anchor.content.text
        elif anchor.type == "table":
            context_excerpt = f"{anchor.label} ({anchor.caption}): {c.source_excerpt}"
        else:
            context_excerpt = c.source_excerpt

        eq_str = f" (Equation {c.equation_number})" if c.equation_number else ""
        vars_str = "; ".join(f"{k}: {v}" for k, v in c.variable_definitions.items())
        units_str = "; ".join(f"{k}: {v}" for k, v in c.units.items())
        searchable = "\n".join(
            [
                f"Formula: {c.name}{eq_str}",
                f"Chapter: {rec.chapter} | Section: {rec.section} | PDF Page: {rec.page} (Printed page: {rec.printed_page})",
                f"Source form: {c.source_form} | Mathematical origin: {audit.origin}",
                f"Original expression: {c.original_expression}",
                f"Normalized expression: {c.normalized_expression}",
                f"Variables: {vars_str}.",
                f"Required inputs: {', '.join(c.required_inputs)}.",
                f"Units: {units_str}.",
                f"Restrictions: {c.restrictions}",
                f"Source context: {context_excerpt}",
            ]
        )

        related = list(dict.fromkeys([*c.related_content_ids, *audit.additional_related_content_ids]))
        chunks.append(
            _make_chunk(
                chunk_id=f"{prefix}:chunk:formula:{key}",
                parent_record_id=rec.content_id,
                parent_chunk_id=None,
                contributing_record_ids=[rec.content_id],
                content_type="formula",
                public_citation_type="formula",
                chunk_role="atomic_parent",
                chapter=rec.chapter,
                section=rec.section,
                subsection=rec.subsection,
                pages=[rec.page],
                printed_pages=[rec.printed_page],
                source_label=rec.label or c.name,
                public_label="",
                caption="",
                searchable_text=searchable,
                verification_status=audit.audit_status,
                atomic=True,
                config=config,
                related_record_ids=related,
                metadata={
                    "formula_name": c.name,
                    "equation_number": c.equation_number,
                    "source_form": c.source_form,
                    "origin": audit.origin,
                    "original_expression": c.original_expression,
                    "normalized_expression": c.normalized_expression,
                    "variable_definitions": c.variable_definitions,
                    "required_inputs": c.required_inputs,
                    "units": c.units,
                    "restrictions": c.restrictions,
                    "audit_notes": audit.notes,
                },
            )
        )

    return chunks


def _build_relationships_and_index(
    records: list[DocumentRecord],
    chunks: list[KnowledgeChunk],
    existing_relationships: list[EvidenceRelationship],
) -> tuple[list[EvidenceRelationship], dict[str, list[str]]]:
    relationships = list(existing_relationships)
    seen_rel: set[str] = {r.relationship_id for r in relationships}

    def add_rel(rel_type: str, source_id: str, target_id: str, detail: str) -> None:
        rid = f"rel:{rel_type}:{source_id}->{target_id}"
        if rid not in seen_rel:
            seen_rel.add(rid)
            relationships.append(
                EvidenceRelationship(
                    relationship_id=rid,
                    relationship_type=rel_type,  # type: ignore[arg-type]
                    source_id=source_id,
                    target_id=target_id,
                    detail=detail,
                )
            )

    by_id = {r.content_id: r for r in records}
    chunks_by_record: dict[str, list[KnowledgeChunk]] = defaultdict(list)
    text_chunks_by_section: dict[str, list[KnowledgeChunk]] = defaultdict(list)
    worked_example_chunks_by_record: dict[str, KnowledgeChunk] = {}

    for ch in chunks:
        for cid in ch.contributing_record_ids:
            chunks_by_record[cid].append(ch)
        if ch.content_type == "text":
            text_chunks_by_section[ch.section].append(ch)
        elif ch.content_type == "worked_example":
            worked_example_chunks_by_record[ch.parent_record_id] = ch

    # Map explicit mentions of Table/Figure labels inside text chunks.
    label_mentions: dict[str, list[KnowledgeChunk]] = defaultdict(list)
    for ch in chunks:
        if ch.content_type in {"text", "worked_example"}:
            for kind, num in _LABEL_REF_RX.findall(ch.searchable_text):
                label_mentions[f"{kind} {num}"].append(ch)

    # 1. Tables <-> surrounding explanations
    for ch in chunks:
        if ch.content_type == "table":
            targets = list(
                {t.chunk_id: t for t in [*label_mentions.get(ch.public_label, []), *text_chunks_by_section.get(ch.section, [])]}.values()
            )
            for tgt in targets:
                add_rel(
                    "table_explained_by",
                    ch.chunk_id,
                    tgt.chunk_id,
                    f"{ch.public_label} linked to explanatory text in {tgt.section} (p. {tgt.page}).",
                )

    # 2. Figures <-> surrounding explanations
    for ch in chunks:
        if ch.content_type == "figure":
            targets = list(
                {t.chunk_id: t for t in [*label_mentions.get(ch.public_label, []), *text_chunks_by_section.get(ch.section, [])]}.values()
            )
            for tgt in targets:
                add_rel(
                    "figure_explained_by",
                    ch.chunk_id,
                    tgt.chunk_id,
                    f"{ch.public_label} linked to explanatory text in {tgt.section} (p. {tgt.page}).",
                )

    # 3. Formulas <-> grounding records and worked examples
    for ch in chunks:
        if ch.content_type == "formula":
            formula_rec = by_id[ch.parent_record_id]
            assert isinstance(formula_rec, FormulaRecord)
            for rel_rec_id in formula_rec.content.related_content_ids:
                for tgt in chunks_by_record.get(rel_rec_id, []):
                    if tgt.chunk_role in {"atomic_parent", "semantic_chunk"}:
                        add_rel(
                            "formula_grounded_in",
                            ch.chunk_id,
                            tgt.chunk_id,
                            f"Formula '{formula_rec.content.name}' grounded in source record {rel_rec_id}.",
                        )
            for rel_rec_id in ch.related_record_ids:
                if rel_rec_id in worked_example_chunks_by_record:
                    ex_chunk = worked_example_chunks_by_record[rel_rec_id]
                    add_rel(
                        "formula_applied_in",
                        ch.chunk_id,
                        ex_chunk.chunk_id,
                        f"Formula '{formula_rec.content.name}' applied in {ex_chunk.source_label}.",
                    )

    # 4. Definitions <-> their section chunks
    for rec in records:
        if rec.type == "text" and rec.content.kind == "definition":
            for ch in chunks_by_record.get(rec.content_id, []):
                add_rel(
                    "definition_in_section",
                    rec.content_id,
                    ch.chunk_id,
                    f"{rec.label} preserved inside section chunk {ch.chunk_id} ({rec.section}).",
                )

    # 5. Exact-label lookup index (normalized lowercase keys + canonical keys)
    label_index: dict[str, list[str]] = defaultdict(list)

    def index_label(raw_label: str, chunk_id: str) -> None:
        key = " ".join(raw_label.strip().split())
        if not key:
            return
        if chunk_id not in label_index[key]:
            label_index[key].append(chunk_id)

    for ch in chunks:
        if ch.public_label:
            index_label(ch.public_label, ch.chunk_id)
        if ch.source_label and ch.content_type in {"formula", "worked_example"}:
            index_label(ch.source_label, ch.chunk_id)
            if ch.content_type == "formula":
                eq_num = ch.metadata.get("equation_number")
                if isinstance(eq_num, str) and eq_num:
                    index_label(f"Equation {eq_num}", ch.chunk_id)
                    index_label(f"({eq_num})", ch.chunk_id)
                fname = ch.metadata.get("formula_name")
                if isinstance(fname, str) and fname:
                    index_label(fname, ch.chunk_id)
        for def_label in ch.metadata.get("definition_labels", []):  # type: ignore[union-attr]
            if isinstance(def_label, str):
                index_label(def_label, ch.chunk_id)

    return relationships, dict(sorted(label_index.items()))


def lookup_by_label(corpus: KnowledgeCorpus, label: str) -> list[KnowledgeChunk]:
    """Exact case-insensitive, whitespace-normalized lookup for labels like 'Figure 7.1.1' or 'Table A.1.1'."""
    target = " ".join(label.strip().split()).casefold()
    by_chunk_id = {c.chunk_id: c for c in corpus.chunks}
    matched_ids: list[str] = []
    for key, ids in corpus.label_index.items():
        if key.casefold() == target:
            matched_ids.extend(ids)
    return [by_chunk_id[cid] for cid in dict.fromkeys(matched_ids)]


def _length_stats(values: list[int]) -> ChunkLengthStats:
    if not values:
        return ChunkLengthStats(count=0, min_tokens=0, median_tokens=0.0, mean_tokens=0.0, max_tokens=0)
    return ChunkLengthStats(
        count=len(values),
        min_tokens=min(values),
        median_tokens=round(float(median(values)), 2),
        mean_tokens=round(float(mean(values)), 2),
        max_tokens=max(values),
    )


def analyze_chunk_quality(
    corpus: KnowledgeCorpus,
    records: list[DocumentRecord],
    corrections: AuditCorrectionsRegistry,
    config: ChunkingConfig,
) -> ChunkQualityReport:
    token_lengths = [c.token_count for c in corpus.chunks]
    counts_by_type = dict(sorted(Counter(c.content_type for c in corpus.chunks).items()))
    counts_by_role = dict(sorted(Counter(c.chunk_role for c in corpus.chunks).items()))

    stats_by_type: dict[str, ChunkLengthStats] = {}
    for ctype in sorted(counts_by_type):
        vals = [c.token_count for c in corpus.chunks if c.content_type == ctype]
        stats_by_type[ctype] = _length_stats(vals)

    buckets = {"<=100": 0, "101-200": 0, "201-300": 0, "301-400": 0, "401-450": 0, ">450": 0}
    for n in token_lengths:
        if n <= 100:
            buckets["<=100"] += 1
        elif n <= 200:
            buckets["101-200"] += 1
        elif n <= 300:
            buckets["201-300"] += 1
        elif n <= 400:
            buckets["301-400"] += 1
        elif n <= 450:
            buckets["401-450"] += 1
        else:
            buckets[">450"] += 1

    indexed_pages = sorted({p for c in corpus.chunks for p in c.pages})
    excluded_only_pages = sorted(set(range(1, PAGE_COUNT + 1)) - set(indexed_pages))

    all_record_ids = {r.content_id for r in records}
    covered_ids = {cid for c in corpus.chunks for cid in c.contributing_record_ids}
    excluded_ids = {e.content_id for e in corpus.excluded_records}
    uncovered = sorted(all_record_ids - covered_ids - excluded_ids)

    fp_counts = Counter(c.content_fingerprint for c in corpus.chunks)
    duplicate_chunk_count = sum(v - 1 for v in fp_counts.values() if v > 1)

    missing_metadata_count = sum(
        1
        for c in corpus.chunks
        if not (c.chunk_id and c.parent_record_id and c.chapter and c.section and c.pages and c.searchable_text)
    )

    table_parents = [c for c in corpus.chunks if c.content_type == "table"]
    figure_parents = [c for c in corpus.chunks if c.content_type == "figure"]
    formula_parents = [c for c in corpus.chunks if c.content_type == "formula"]
    example_parents = [c for c in corpus.chunks if c.content_type == "worked_example"]

    atomic_preservation = {
        "tables_intact_15_of_15": len(table_parents) == 15 and all(c.atomic for c in table_parents),
        "figures_intact_18_of_18": len(figure_parents) == 18 and all(c.atomic for c in figure_parents),
        "formulas_intact_29_of_29": len(formula_parents) == 29 and all(c.atomic for c in formula_parents),
        "worked_examples_intact_10_of_10": len(example_parents) == 10 and all(c.atomic for c in example_parents),
    }

    oversized_parents = [
        {
            "chunk_id": c.chunk_id,
            "content_type": c.content_type,
            "label": c.public_label or c.source_label,
            "page": c.page,
            "token_count": c.token_count,
            "has_linked_children": any(child.parent_chunk_id == c.chunk_id for child in corpus.chunks),
        }
        for c in corpus.chunks
        if c.chunk_role == "atomic_parent" and c.token_count > config.bge_safe_token_budget
    ]
    risk_chunks = [
        {
            "chunk_id": c.chunk_id,
            "content_type": c.content_type,
            "chunk_role": c.chunk_role,
            "label": c.public_label or c.source_label,
            "page": c.page,
            "token_count": c.token_count,
        }
        for c in corpus.chunks
        if c.embedding_truncation_risk
    ]

    unverified = sum(1 for c in corpus.chunks if "unverified" in c.verification_status.casefold())
    fig_statuses = dict(Counter(f.verification_status for f in corpus.figure_descriptions))
    table_statuses = dict(Counter(a.audit_status for a in corrections.table_audits))
    formula_statuses = dict(Counter(a.audit_status for a in corrections.formula_audits))

    return ChunkQualityReport(
        phase02_run_id=corpus.phase02_run_id,
        token_count_method=TOKEN_COUNT_METHOD,
        bge_safe_token_budget=config.bge_safe_token_budget,
        total_chunks=len(corpus.chunks),
        chunk_counts_by_type=counts_by_type,
        chunk_counts_by_role=counts_by_role,
        overall_length_stats=_length_stats(token_lengths),
        length_stats_by_type=stats_by_type,
        length_distribution_buckets=buckets,
        total_source_pages=PAGE_COUNT,
        indexed_source_pages=indexed_pages,
        excluded_only_pages=excluded_only_pages,
        total_source_records=len(records),
        covered_source_records=len(covered_ids),
        excluded_source_records=len(excluded_ids),
        uncovered_source_record_ids=uncovered,
        duplicate_chunk_count=duplicate_chunk_count,
        missing_metadata_count=missing_metadata_count,
        atomic_preservation=atomic_preservation,
        oversized_parent_chunks=oversized_parents,
        embedding_truncation_risk_chunks=risk_chunks,
        unverified_chunk_count=unverified,
        figure_verification_coverage={
            "total_figures": len(corpus.figure_descriptions),
            "visually_verified_total": sum(
                1 for f in corpus.figure_descriptions if f.verification_status != "unverified"
            ),
            "by_status": fig_statuses,
        },
        table_verification_coverage={
            "total_tables": len(corrections.table_audits),
            "audited_total": len(corrections.table_audits),
            "semantic_errors_found": sum(a.semantic_errors_found for a in corrections.table_audits),
            "wrap_normalizations_documented": len(corrections.table_wrap_corrections),
            "by_status": table_statuses,
        },
        formula_verification_coverage={
            "total_formulas": len(corrections.formula_audits),
            "audited_total": len(corrections.formula_audits),
            "explicitly_stated": sum(1 for a in corrections.formula_audits if a.origin == "explicitly_stated"),
            "equivalently_derived": sum(1 for a in corrections.formula_audits if a.origin == "equivalently_derived"),
            "by_status": formula_statuses,
        },
        cross_page_chunk_count=sum(1 for c in corpus.chunks if c.is_cross_page),
        relationship_counts_by_type=dict(
            sorted(Counter(r.relationship_type for r in corpus.relationships).items())
        ),
    )


def verify_diagnostic_evidence(corpus: KnowledgeCorpus) -> DiagnosticEvidenceReport:
    """Verify corpus evidence availability for the four official task examples (no hardcoded answers)."""
    checks: list[DiagnosticCheckResult] = []

    # 1. Algorithms that scale poorly to big data (Table A.1.1, p. 47)
    t_a11 = lookup_by_label(corpus, "Table A.1.1")
    has_big_data_evidence = any(
        c.page == 47
        and "Scales to big data" in c.searchable_text
        and "k-nearest neighbours" in c.searchable_text
        and "Kernel SVM" in c.searchable_text
        and "slow" in c.searchable_text
        for c in t_a11
    )
    checks.append(
        DiagnosticCheckResult(
            example_id="task_example_1_table_scalability",
            topic="Algorithms that scale poorly to big data",
            required_labels_or_pages=["Table A.1.1", "PDF page 47"],
            matched_chunk_ids=[c.chunk_id for c in t_a11],
            matched_parent_record_ids=list(dict.fromkeys(c.parent_record_id for c in t_a11)),
            evidence_verified=has_big_data_evidence,
            notes="Verified Table A.1.1 atomic parent and header-preserving child chunks contain normalized 'k-nearest neighbours', 'Kernel SVM', and 'Scales to big data = slow' on PDF page 47.",
        )
    )

    # 2. Loan decision from Figure 7.1.1 (PDF p. 33) + deterministic decision tree traversal
    f_711 = lookup_by_label(corpus, "Figure 7.1.1")
    loan_tree = next(t for t in corpus.decision_trees if t.figure_label == "Figure 7.1.1")
    trace = evaluate_decision_tree(loan_tree, {"income_k": 45.0, "debt_ratio": 0.5})
    has_tree_evidence = (
        any(
            c.page == 33
            and "Income above 40k?" in c.searchable_text
            and "Debt ratio above 0.45?" in c.searchable_text
            and "Reject" in c.searchable_text
            for c in f_711
        )
        and trace["outcome"] == "Reject"
    )
    checks.append(
        DiagnosticCheckResult(
            example_id="task_example_2_figure_loan_tree",
            topic="Loan decision from Figure 7.1.1 (income > 40k, debt ratio 0.5)",
            required_labels_or_pages=["Figure 7.1.1", "PDF page 33"],
            matched_chunk_ids=[c.chunk_id for c in f_711],
            matched_parent_record_ids=list(dict.fromkeys(c.parent_record_id for c in f_711)),
            evidence_verified=has_tree_evidence,
            notes=f"Verified Figure 7.1.1 description, linked visual facts, and deterministic tree traversal ({' -> '.join(trace['steps'])} => {trace['outcome']}).",
        )
    )

    # 3. House-price calculation using the book's fitted model (PDF p. 16)
    house_formula_chunks = lookup_by_label(corpus, "Fitted house-price model")
    house_example_chunks = lookup_by_label(corpus, "Worked Example: Reading a fitted model")
    combined_house = [*house_formula_chunks, *house_example_chunks]
    has_house_evidence = any(
        c.page == 16 and "40 + 2.1 * area_m2 - 1.5 * age_years" in c.searchable_text
        for c in house_formula_chunks
    ) and any(
        c.page == 16 and "100 m² house aged 20 years" in c.searchable_text and "220 thousand" in c.searchable_text
        for c in house_example_chunks
    )
    checks.append(
        DiagnosticCheckResult(
            example_id="task_example_3_math_house_price",
            topic="House-price calculation using the book's model",
            required_labels_or_pages=["Worked Example: Reading a fitted model", "Fitted house-price model", "PDF page 16"],
            matched_chunk_ids=[c.chunk_id for c in combined_house],
            matched_parent_record_ids=list(dict.fromkeys(c.parent_record_id for c in combined_house)),
            evidence_verified=has_house_evidence,
            notes="Verified atomic formula chunk and atomic worked-example chunk on PDF page 16 preserve intercept 40, area weight 2.1/m², age weight -1.5/year, and thousands-of-dollars units.",
        )
    )

    # 4. Ridge versus lasso weight behavior (Table 3.5.1 + Section 3.5 prose, pp. 17–18)
    t_351 = lookup_by_label(corpus, "Table 3.5.1")
    sec_35_text = [c for c in corpus.chunks if c.content_type == "text" and c.section == "3.5 Regularisation"]
    combined_reg = [*t_351, *sec_35_text]
    has_reg_evidence = any(
        c.page == 18
        and "Sets weights exactly to zero" in c.searchable_text
        and "Ridge = no" in c.searchable_text
        and "Lasso = yes" in c.searchable_text
        for c in t_351
    ) and any(
        "rarely sets any weight exactly to zero" in c.searchable_text
        and "drive many weights to exactly zero" in c.searchable_text
        for c in sec_35_text
    )
    checks.append(
        DiagnosticCheckResult(
            example_id="task_example_4_ridge_vs_lasso",
            topic="Ridge versus lasso exact-zero weight behavior",
            required_labels_or_pages=["Table 3.5.1", "3.5 Regularisation", "PDF pages 17-18"],
            matched_chunk_ids=[c.chunk_id for c in combined_reg],
            matched_parent_record_ids=list(dict.fromkeys(c.parent_record_id for c in combined_reg)),
            evidence_verified=has_reg_evidence,
            notes="Verified Table 3.5.1 (PDF p. 18: Ridge=no, Lasso=yes) and Section 3.5 prose (PDF pp. 17–18) preserve exact-zero weight contrast without distortion.",
        )
    )

    return DiagnosticEvidenceReport(
        phase02_run_id=corpus.phase02_run_id,
        all_passed=all(c.evidence_verified for c in checks),
        checks=checks,
    )


def _quality_report_markdown(report: ChunkQualityReport) -> str:
    lines = [
        "# Phase 02 Chunk Quality Report",
        "",
        f"- **Phase 02 run ID:** `{report.phase02_run_id}`",
        f"- **Token-counting method:** `{report.token_count_method}`",
        f"- **Planned BGE safe token budget:** {report.bge_safe_token_budget} tokens (out of 512 WordPiece limit; exact tokenizer verified in Phase 03)",
        f"- **Total chunks:** {report.total_chunks}",
        f"- **Duplicate chunks (by content SHA-256):** {report.duplicate_chunk_count}",
        f"- **Missing required metadata count:** {report.missing_metadata_count}",
        f"- **Unverified chunks:** {report.unverified_chunk_count}",
        f"- **Cross-page chunks:** {report.cross_page_chunk_count}",
        "",
        "## Chunk counts and token lengths by content type",
        "",
        "| Content type | Chunks | Min tokens | Median tokens | Mean tokens | Max tokens |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ctype, st in report.length_stats_by_type.items():
        lines.append(
            f"| `{ctype}` | {st.count} | {st.min_tokens} | {st.median_tokens} | {st.mean_tokens} | {st.max_tokens} |"
        )
    o = report.overall_length_stats
    lines.append(
        f"| **Overall** | **{o.count}** | **{o.min_tokens}** | **{o.median_tokens}** | **{o.mean_tokens}** | **{o.max_tokens}** |"
    )
    lines.extend(["", "## Length distribution (estimated tokens)", "", "| Bucket | Chunks |", "| --- | ---: |"])
    for bucket, count in report.length_distribution_buckets.items():
        lines.append(f"| {bucket} | {count} |")
    lines.extend(
        [
            "",
            "## Source coverage and atomic preservation",
            "",
            f"- **Indexed physical PDF pages:** {len(report.indexed_source_pages)} / {report.total_source_pages} (excluded-only pages: {report.excluded_only_pages})",
            f"- **Source records accounted for:** {report.covered_source_records} covered + {report.excluded_source_records} explicitly excluded = {report.covered_source_records + report.excluded_source_records} / {report.total_source_records} (uncovered: {len(report.uncovered_source_record_ids)})",
            f"- **Atomic preservation:** {json.dumps(report.atomic_preservation)}",
            f"- **Oversized atomic parent chunks (> {report.bge_safe_token_budget} tokens):** {len(report.oversized_parent_chunks)}",
            f"- **Total chunks flagged for Phase 03 embedding truncation review:** {len(report.embedding_truncation_risk_chunks)}",
            "",
        ]
    )
    if report.embedding_truncation_risk_chunks:
        lines.extend(["### Flagged embedding truncation risks", "", "| Chunk ID | Type | Role | Label | Page | Est. tokens |", "| --- | --- | --- | --- | ---: | ---: |"])
        for item in report.embedding_truncation_risk_chunks:
            lines.append(
                f"| `{item['chunk_id']}` | `{item['content_type']}` | `{item['chunk_role']}` | {item['label']} | {item['page']} | {item['token_count']} |"
            )
    return "\n".join(lines) + "\n"


def build_phase02_corpus(
    phase01_manifest_path: Path = DEFAULT_PHASE01_MANIFEST,
    data_root: Path = DEFAULT_DATA_DIR,
    verified_dir: Path = DEFAULT_VERIFIED_DIR,
    output_dir: Path | None = None,
    config: ChunkingConfig | None = None,
) -> Path:
    """Build, validate, and publish the Phase 02 retrieval-ready knowledge corpus and manifest."""
    cfg = config or ChunkingConfig()
    out_root = output_dir or data_root

    phase01_manifest, records, phase01_manifest_hash = _verify_phase01_manifest(phase01_manifest_path, data_root)
    fig_path = verified_dir / "figure_descriptions.json"
    tree_path = verified_dir / "decision_trees.json"
    audit_path = verified_dir / "audit_corrections.json"

    figure_collection = load_figure_descriptions(fig_path)
    tree_collection = load_decision_trees(tree_path)
    audit_registry = load_audit_corrections(audit_path)

    if figure_collection.source_pdf_sha256 != BOOK_SHA256 or tree_collection.source_pdf_sha256 != BOOK_SHA256 or audit_registry.source_pdf_sha256 != BOOK_SHA256:
        raise ValueError("Verified Phase 02 input SHA-256 does not match the reference book")

    verify_figure_crop_hashes(figure_collection, data_root, records)

    # Verify table & formula audit registries cover 100% of extracted records.
    tables = [r for r in records if r.type == "table"]
    figures = [r for r in records if r.type == "figure"]
    formulas = [r for r in records if r.type == "formula"]
    texts = [r for r in records if r.type == "text"]

    if {t.label for t in tables} != {a.table_label for a in audit_registry.table_audits}:
        raise ValueError("Table audit registry does not match extracted table inventory")
    if {f.content_id for f in formulas} != {a.formula_id for a in audit_registry.formula_audits}:
        raise ValueError("Formula audit registry does not match extracted formula inventory")

    verified_hashes = {
        "figure_descriptions.json": sha256(fig_path.read_bytes()).hexdigest(),
        "decision_trees.json": sha256(tree_path.read_bytes()).hexdigest(),
        "audit_corrections.json": sha256(audit_path.read_bytes()).hexdigest(),
    }
    phase02_run_id = sha256(
        _json([phase01_manifest_hash, verified_hashes, cfg.as_dict()]).encode("utf-8")
    ).hexdigest()[:16]

    prefix = BOOK_SHA256[:12]
    by_id = {r.content_id: r for r in records}

    text_chunks, excluded_records, deferred_headings = _build_text_chunks(texts, prefix, cfg)
    deferred_by_section: dict[str, list[TextRecord]] = defaultdict(list)
    for h in deferred_headings:
        deferred_by_section[h.section].append(h)

    table_chunks, table_rels = _build_table_chunks(tables, audit_registry, prefix, cfg, deferred_by_section)
    figure_chunks, figure_rels = _build_figure_chunks(
        figures, figure_collection.figures, tree_collection.trees, prefix, cfg
    )
    formula_chunks = _build_formula_chunks(formulas, by_id, audit_registry, prefix, cfg)

    # Attach any remaining chapter-only headings (e.g. "A Practical Guide and Further Reading")
    # to the first chunk in that chapter so no non-Contents heading is left uncovered.
    all_chunks = [*text_chunks, *table_chunks, *figure_chunks, *formula_chunks]
    for remaining_headings in deferred_by_section.values():
        for h in remaining_headings:
            target = next((c for c in all_chunks if c.chapter == h.chapter), None)
            if target is not None and h.content_id not in target.contributing_record_ids:
                target.contributing_record_ids.insert(0, h.content_id)

    all_chunks.sort(key=lambda c: (c.page, c.chunk_role != "atomic_parent", c.content_type, c.chunk_id))
    if len({c.chunk_id for c in all_chunks}) != len(all_chunks):
        raise ValueError("Duplicate chunk_id generated")

    relationships, label_index = _build_relationships_and_index(
        records, all_chunks, [*table_rels, *figure_rels]
    )

    phase01_run_id = phase01_manifest_path.parent.name
    corpus = KnowledgeCorpus(
        source_pdf_filename=phase01_manifest["source"]["filename"],
        source_pdf_sha256=BOOK_SHA256,
        phase01_run_id=phase01_run_id,
        phase02_run_id=phase02_run_id,
        token_count_method=TOKEN_COUNT_METHOD,
        chunking_config=cfg.as_dict(),
        chunks=all_chunks,
        relationships=relationships,
        label_index=label_index,
        excluded_records=excluded_records,
        figure_descriptions=figure_collection.figures,
        decision_trees=tree_collection.trees,
    )
    # Round-trip validate serialized corpus JSON.
    corpus_bytes = (corpus.model_dump_json(indent=2) + "\n").encode("utf-8")
    KnowledgeCorpus.model_validate_json(corpus_bytes)

    chunks_bytes = _json([c.model_dump(mode="json") for c in corpus.chunks]).encode("utf-8")
    quality = analyze_chunk_quality(corpus, records, audit_registry, cfg)
    quality_json_bytes = (quality.model_dump_json(indent=2) + "\n").encode("utf-8")
    quality_md_bytes = _quality_report_markdown(quality).encode("utf-8")

    diagnostic = verify_diagnostic_evidence(corpus)
    diagnostic_bytes = (diagnostic.model_dump_json(indent=2) + "\n").encode("utf-8")

    rel_dir = f"chunks/phase02/{phase02_run_id}"
    payloads = {
        f"{rel_dir}/knowledge_corpus.json": corpus_bytes,
        f"{rel_dir}/chunks.json": chunks_bytes,
        f"{rel_dir}/quality_report.json": quality_json_bytes,
        f"{rel_dir}/quality_report.md": quality_md_bytes,
        f"{rel_dir}/diagnostic_evidence.json": diagnostic_bytes,
    }
    manifest = Phase02Manifest(
        phase02_run_id=phase02_run_id,
        source_pdf_sha256=BOOK_SHA256,
        phase01_manifest_path=phase01_manifest_path.as_posix(),
        phase01_manifest_sha256=phase01_manifest_hash,
        verified_inputs=verified_hashes,
        config=cfg.as_dict(),
        counts={
            "chunks": len(corpus.chunks),
            "relationships": len(corpus.relationships),
            "labels_indexed": len(corpus.label_index),
            "excluded_records": len(corpus.excluded_records),
            "figures_verified": len(corpus.figure_descriptions),
            "decision_trees": len(corpus.decision_trees),
        },
        corpus_path=f"{rel_dir}/knowledge_corpus.json",
        chunks_path=f"{rel_dir}/chunks.json",
        quality_report_path=f"{rel_dir}/quality_report.json",
        diagnostic_report_path=f"{rel_dir}/diagnostic_evidence.json",
        files={k: sha256(v).hexdigest() for k, v in sorted(payloads.items())},
    )

    for rel_key, data in payloads.items():
        _publish(out_root / rel_key, data)
    manifest_dest = out_root / rel_dir / "manifest.json"
    _publish(manifest_dest, (manifest.model_dump_json(indent=2) + "\n").encode("utf-8"))
    LOG.info(
        json.dumps(
            {
                "event": "phase02_chunking_complete",
                "manifest": str(manifest_dest),
                "phase02_run_id": phase02_run_id,
                **manifest.counts,
                "diagnostic_all_passed": diagnostic.all_passed,
            },
            ensure_ascii=False,
        )
    )
    return manifest_dest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase01-manifest", type=Path, default=DEFAULT_PHASE01_MANIFEST)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--verified-dir", type=Path, default=DEFAULT_VERIFIED_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DATA_DIR)
    options = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        build_phase02_corpus(
            phase01_manifest_path=options.phase01_manifest,
            data_root=options.data_root,
            verified_dir=options.verified_dir,
            output_dir=options.output_dir,
        )
    except (OSError, ValueError, ValidationError) as exc:
        LOG.error(json.dumps({"event": "phase02_chunking_failed", "error": str(exc)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
