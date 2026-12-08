"""Phase 02 automated verification: multimodal figures, decision trees, audits, and chunking."""

from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import shutil

from pydantic import ValidationError
import pytest

from app.ingestion.book_layout import BOOK_SHA256
from app.ingestion.chunker import (
    DEFAULT_DATA_DIR,
    DEFAULT_PHASE01_MANIFEST,
    build_phase02_corpus,
    estimate_tokens,
    lookup_by_label,
    main as chunker_main,
)
from app.ingestion.multimodal_assets import (
    DEFAULT_VERIFIED_DIR,
    evaluate_decision_tree,
    load_audit_corrections,
    load_decision_trees,
    load_figure_descriptions,
    normalize_table_content,
    verify_figure_crop_hashes,
)
from app.ingestion.phase02_schemas import (
    ChunkQualityReport,
    DiagnosticEvidenceReport,
    FigureDescription,
    KnowledgeCorpus,
    Phase02Manifest,
)
from app.schemas import RECORDS


@pytest.fixture(scope="module")
def phase02_build(tmp_path_factory):
    if not DEFAULT_PHASE01_MANIFEST.is_file():
        pytest.skip("Phase 01 extraction snapshot is required under data/processed/phase01/")
    out_root = tmp_path_factory.mktemp("phase02_out")
    manifest_path = build_phase02_corpus(
        phase01_manifest_path=DEFAULT_PHASE01_MANIFEST,
        data_root=DEFAULT_DATA_DIR,
        verified_dir=DEFAULT_VERIFIED_DIR,
        output_dir=out_root,
    )
    manifest = Phase02Manifest.model_validate_json(manifest_path.read_bytes())
    corpus = KnowledgeCorpus.model_validate_json((out_root / manifest.corpus_path).read_bytes())
    quality = ChunkQualityReport.model_validate_json((out_root / manifest.quality_report_path).read_bytes())
    diagnostic = DiagnosticEvidenceReport.model_validate_json((out_root / manifest.diagnostic_report_path).read_bytes())
    p1_manifest = json.loads(DEFAULT_PHASE01_MANIFEST.read_text(encoding="utf-8"))
    records = RECORDS.validate_json((DEFAULT_DATA_DIR / p1_manifest["records"]).read_bytes())
    return out_root, manifest_path, manifest, corpus, quality, diagnostic, records


def test_figure_description_schema_and_complete_inventory(phase02_build):
    _, _, _, corpus, _, _, records = phase02_build
    descriptions = load_figure_descriptions()
    assert descriptions.source_pdf_sha256 == BOOK_SHA256
    assert len(descriptions.figures) == 18
    verify_figure_crop_hashes(descriptions, DEFAULT_DATA_DIR, records)

    # Confirm all 18 figures are visually verified (Figure 3.4.1 explicitly flags source overlap).
    by_label = {f.figure_label: f for f in descriptions.figures}
    assert all(f.verification_status != "unverified" for f in descriptions.figures)
    assert by_label["Figure 3.4.1"].verification_status == "visually_verified_with_source_ambiguity"
    assert any("sweet spot" in note and "Expected test error" in note for note in by_label["Figure 3.4.1"].ambiguities_and_limitations)
    assert any("1.91x + 3.43" in v.value for v in by_label["Figure 3.2.1"].visible_numerical_values)
    assert any("0.95" in v.value for v in by_label["Figure 5.3.1"].visible_numerical_values)
    assert len(corpus.figure_descriptions) == 18

    # Schema rejects malformed figure label or hash.
    sample = descriptions.figures[0].model_dump(mode="json")
    sample["crop_sha256"] = "not-a-sha256"
    with pytest.raises(ValidationError):
        FigureDescription.model_validate(sample)


def test_figure_to_crop_hash_integrity_detects_tampering(phase02_build, tmp_path):
    _, _, _, _, _, _, records = phase02_build
    descriptions = load_figure_descriptions()
    fake_data = tmp_path / "data"
    first_rel = descriptions.figures[0].crop_image_path
    target = fake_data / first_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"corrupted-png-bytes")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_figure_crop_hashes(descriptions, fake_data, records)


def test_decision_tree_figure_711_consistency_and_boundaries():
    trees = load_decision_trees()
    assert len(trees.trees) == 1
    tree = trees.trees[0]
    assert tree.figure_label == "Figure 7.1.1"
    assert tree.page == 33
    assert len(tree.nodes) == 7
    assert len(tree.root_to_leaf_paths) == 4

    # Official task example: income above 40k, debt ratio 0.5 -> Reject
    task_case = evaluate_decision_tree(tree, {"income_k": 55, "debt_ratio": 0.5})
    assert task_case["outcome"] == "Reject"
    assert task_case["branches"] == ["yes", "yes"]

    # High income, debt ratio below or equal to 0.45 -> Approve
    assert evaluate_decision_tree(tree, {"income_k": 40.01, "debt_ratio": 0.45})["outcome"] == "Approve"
    assert evaluate_decision_tree(tree, {"income_k": 80, "debt_ratio": 0.30})["outcome"] == "Approve"
    # High income, debt ratio just above 0.45 -> Reject
    assert evaluate_decision_tree(tree, {"income_k": 40.01, "debt_ratio": 0.4501})["outcome"] == "Reject"

    # Low/boundary income (<= 40k) with and without guarantor
    assert evaluate_decision_tree(tree, {"income_k": 40.0, "has_guarantor": True})["outcome"] == "Approve"
    assert evaluate_decision_tree(tree, {"income_k": 40.0, "has_guarantor": False})["outcome"] == "Reject"
    assert evaluate_decision_tree(tree, {"income_k": 25.0, "has_guarantor": True})["outcome"] == "Approve"
    assert evaluate_decision_tree(tree, {"income_k": 25.0, "has_guarantor": False})["outcome"] == "Reject"

    # Missing required branch feature raises KeyError rather than inventing a branch.
    with pytest.raises(KeyError, match="debt_ratio"):
        evaluate_decision_tree(tree, {"income_k": 60})
    with pytest.raises(KeyError, match="has_guarantor"):
        evaluate_decision_tree(tree, {"income_k": 30})


def test_table_audit_and_row_column_preservation(phase02_build):
    _, _, _, corpus, _, _, records = phase02_build
    corrections = load_audit_corrections()
    tables = {r.label: r for r in records if r.type == "table"}
    assert len(tables) == 15
    assert len(corrections.table_audits) == 15
    assert sum(a.semantic_errors_found for a in corrections.table_audits) == 0

    # Verify Table A.1.1 normalization fixes discretionary wraps while preserving compound hyphens.
    norm_headers, norm_rows = normalize_table_content("Table A.1.1", tables["Table A.1.1"].content, corrections)
    assert norm_headers == ["Algorithm", "Interpretability", "Needs scaling", "Scales to big data", "Best suited for"]
    algos_slow = {row[0] for row in norm_rows if row[3] == "slow"}
    assert algos_slow == {"k-nearest neighbours", "Kernel SVM"}
    assert any("high-dimensional" in row[4] for row in norm_rows)
    # Raw Phase 01 table stays untouched inside chunk metadata.
    a11_parent = next(c for c in corpus.chunks if c.chunk_id.endswith(":chunk:table:A.1.1"))
    assert a11_parent.metadata["raw_table"]["headers"][1] == "Interpret-\nability"
    assert a11_parent.metadata["normalized_table"]["headers"][1] == "Interpretability"

    # Verify Table 3.5.1 exact-zero weights row.
    t351 = next(c for c in corpus.chunks if c.chunk_id.endswith(":chunk:table:3.5.1"))
    assert "Sets weights exactly to zero -> Ordinary least squares = no; Ridge = no; Lasso = yes." in t351.searchable_text

    # Verify linked child row slices exist for Table A.1.1 and preserve headers.
    a11_children = [c for c in corpus.chunks if c.parent_chunk_id == a11_parent.chunk_id]
    assert len(a11_children) == 3
    for child in a11_children:
        assert child.content_type == "table_rows"
        assert "Interpretability" in child.searchable_text
        assert "Scales to big data" in child.searchable_text
        assert child.token_count <= 450


def test_formula_registry_integrity_and_house_price_checks(phase02_build):
    _, _, _, corpus, _, _, records = phase02_build
    corrections = load_audit_corrections()
    formulas = [r for r in records if r.type == "formula"]
    assert len(formulas) == 29
    assert len(corrections.formula_audits) == 29

    formula_chunks = [c for c in corpus.chunks if c.content_type == "formula"]
    assert len(formula_chunks) == 29
    assert all(c.atomic and c.public_citation_type == "formula" and c.public_label == "" for c in formula_chunks)

    # Verify house-price model formula and worked example with exact Decimal math.
    house_chunk = next(c for c in formula_chunks if c.chunk_id.endswith(":formula:house-price"))
    assert house_chunk.page == 16
    assert house_chunk.metadata["normalized_expression"] == "40 + 2.1 * area_m2 - 1.5 * age_years"
    assert house_chunk.metadata["units"]["result"] == "thousands of dollars"

    def house_price_dollars(area_m2: Decimal, age_years: Decimal) -> Decimal:
        return (Decimal("40") + Decimal("2.1") * area_m2 - Decimal("1.5") * age_years) * Decimal("1000")

    assert house_price_dollars(Decimal("100"), Decimal("20")) == Decimal("220000")
    assert house_price_dollars(Decimal("70"), Decimal("5")) == Decimal("179500")


def test_atomic_preservation_cross_page_and_metadata(phase02_build):
    _, _, _, corpus, quality, diagnostic, records = phase02_build
    assert all(quality.atomic_preservation.values())
    assert quality.duplicate_chunk_count == 0
    assert quality.missing_metadata_count == 0
    assert quality.unverified_chunk_count == 0
    assert quality.uncovered_source_record_ids == []
    assert diagnostic.all_passed is True

    # Verify all 10 worked examples are preserved intact as atomic chunks.
    examples = [c for c in corpus.chunks if c.content_type == "worked_example"]
    assert len(examples) == 10
    assert all(c.atomic and c.public_citation_type == "text" and c.public_label == "" for c in examples)

    # Verify cross-page chunks preserve every contributing page and valid public citations.
    cross_page = [c for c in corpus.chunks if c.is_cross_page]
    assert len(cross_page) >= 9
    ch6_summary = next(c for c in cross_page if c.pages == [31, 32])
    assert "Laplace smoothing" in ch6_summary.searchable_text
    assert [cit.page for cit in ch6_summary.all_citations()] == [31, 32]
    assert all(cit.type == "text" and cit.label == "" for cit in ch6_summary.all_citations())

    checklist = next(c for c in cross_page if c.pages == [47, 48])
    assert "10. After deployment" in checklist.searchable_text

    # Verify stable unique IDs and token counts match estimator.
    ids = [c.chunk_id for c in corpus.chunks]
    assert len(ids) == len(set(ids))
    for chunk in corpus.chunks:
        assert chunk.token_count == estimate_tokens(chunk.searchable_text)
        cit = chunk.citation()
        assert cit.page == chunk.page


def test_relationships_and_exact_label_lookup(phase02_build):
    _, _, _, corpus, _, _, records = phase02_build
    chunk_ids = {c.chunk_id for c in corpus.chunks}
    record_ids = {r.content_id for r in records}
    valid_nodes = chunk_ids | record_ids

    rel_types = {r.relationship_type for r in corpus.relationships}
    assert rel_types == {
        "table_explained_by",
        "figure_explained_by",
        "formula_grounded_in",
        "formula_applied_in",
        "definition_in_section",
        "parent_child",
    }
    for rel in corpus.relationships:
        assert rel.source_id in valid_nodes
        assert rel.target_id in valid_nodes

    # Exact-label lookup works case-insensitively for figures, tables, equations, definitions.
    assert any(c.page == 33 for c in lookup_by_label(corpus, "Figure 7.1.1"))
    assert any(c.page == 33 for c in lookup_by_label(corpus, "  figure   7.1.1 "))
    assert any(c.page == 47 for c in lookup_by_label(corpus, "Table A.1.1"))
    assert any(c.page == 11 for c in lookup_by_label(corpus, "Equation 2.2.1"))
    assert any(c.page == 5 for c in lookup_by_label(corpus, "Definition 1.1.1"))


def test_exclusion_of_non_reference_documents_and_contents_noise(phase02_build):
    _, _, _, corpus, quality, _, _ = phase02_build
    assert corpus.source_pdf_filename == "Machine_Learning_Essentials.pdf"
    assert corpus.source_pdf_sha256 == BOOK_SHA256
    assert quality.excluded_only_pages == [3, 4]
    assert all(e.section == "Contents" for e in corpus.excluded_records)

    # Confirm no internship task PDF text or Mr. X benchmark gold answers enter the serialized corpus.
    serialized = corpus.model_dump_json().casefold()
    assert "mr. x" not in serialized
    assert "niduslab_ai_software_engineer_intern_task" not in serialized
    assert "pdf disaster" not in serialized
    assert "179,500" not in serialized
    assert "debt ratio 0.5" not in serialized


def test_deterministic_chunk_generation_and_serialization(phase02_build, tmp_path):
    out_root, manifest_path, manifest, _, _, _, _ = phase02_build
    # Verify every file hash recorded in manifest.
    for rel, expected in manifest.files.items():
        assert sha256((out_root / rel).read_bytes()).hexdigest() == expected

    # Re-running into the same directory leaves manifest byte-identical and untouched.
    mtime_before = manifest_path.stat().st_mtime_ns
    second = build_phase02_corpus(
        phase01_manifest_path=DEFAULT_PHASE01_MANIFEST,
        data_root=DEFAULT_DATA_DIR,
        verified_dir=DEFAULT_VERIFIED_DIR,
        output_dir=out_root,
    )
    assert second == manifest_path
    assert manifest_path.stat().st_mtime_ns == mtime_before

    # Building into a clean separate directory produces byte-for-byte identical outputs.
    fresh = tmp_path / "fresh_phase02"
    fresh_manifest = build_phase02_corpus(
        phase01_manifest_path=DEFAULT_PHASE01_MANIFEST,
        data_root=DEFAULT_DATA_DIR,
        verified_dir=DEFAULT_VERIFIED_DIR,
        output_dir=fresh,
    )
    assert fresh_manifest.read_bytes() == manifest_path.read_bytes()
    for rel, expected in manifest.files.items():
        assert sha256((fresh / rel).read_bytes()).hexdigest() == expected


def test_missing_corrupted_and_non_reference_input_handling(tmp_path, monkeypatch, caplog):
    # 1. Missing Phase 01 manifest
    missing = tmp_path / "missing_manifest.json"
    out = tmp_path / "out_missing"
    monkeypatch.setattr(
        "sys.argv",
        ["chunker", "--phase01-manifest", str(missing), "--output-dir", str(out)],
    )
    assert chunker_main() == 1
    assert not out.exists()
    assert "not found" in json.loads(caplog.records[-1].getMessage())["error"].lower()

    # 2. Corrupt JSON manifest
    corrupt = tmp_path / "corrupt_manifest.json"
    corrupt.write_text("{not-valid-json", encoding="utf-8")
    with pytest.raises(ValueError, match="corrupt"):
        build_phase02_corpus(phase01_manifest_path=corrupt, output_dir=tmp_path / "out_corrupt")

    # 3. Non-reference document manifest rejected (e.g., task PDF)
    fake_task = tmp_path / "task_manifest.json"
    fake_task.write_text(
        json.dumps(
            {
                "source": {
                    "filename": "NidusLab_AI_Software_Engineer_Intern_Task.pdf",
                    "sha256": "b43a38fb182bb211354c0fb972de816e494524550dd426d6c74ceb325505dd04",
                    "pages": 4,
                },
                "files": {},
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="verified Machine Learning Essentials"):
        build_phase02_corpus(phase01_manifest_path=fake_task, output_dir=tmp_path / "out_task")

    # 4. Missing verified figure descriptions directory
    empty_verified = tmp_path / "empty_verified"
    empty_verified.mkdir()
    with pytest.raises(FileNotFoundError, match="figure descriptions"):
        build_phase02_corpus(
            phase01_manifest_path=DEFAULT_PHASE01_MANIFEST,
            data_root=DEFAULT_DATA_DIR,
            verified_dir=empty_verified,
            output_dir=tmp_path / "out_empty_verified",
        )
