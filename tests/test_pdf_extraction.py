"""Integration checks against the original local reference edition."""

from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image, ImageChops
import pymupdf
import pytest
from pydantic import ValidationError

from app.ingestion.book_layout import BOOK_SHA256
from app.ingestion.pdf_parser import DEFAULT_INPUT, extract_document, main
from app.schemas import Citation, RECORDS, SourceRegion, TableContent


@pytest.fixture(scope="module")
def extraction(tmp_path_factory):
    if not DEFAULT_INPUT.is_file():
        pytest.skip("Original reference PDF is required at data/raw/Machine_Learning_Essentials.pdf")
    root = tmp_path_factory.mktemp("phase01")
    manifest_path = extract_document(DEFAULT_INPUT, root)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = RECORDS.validate_json((root / manifest["records"]).read_bytes())
    inventory = json.loads((root / manifest["inventory"]).read_text(encoding="utf-8"))
    return root, manifest_path, manifest, records, inventory


@pytest.fixture(scope="module")
def original(extraction):
    with pymupdf.open(DEFAULT_INPUT) as doc:
        yield doc


def test_pdf_readability_and_page_inventory(extraction, original):
    _, _, manifest, records, inventory = extraction
    assert sha256(DEFAULT_INPUT.read_bytes()).hexdigest() == manifest["source"]["sha256"] == BOOK_SHA256
    assert not original.is_repaired and not original.needs_pass
    assert len(original) == len(inventory) == 48
    assert [item["page"] for item in inventory] == list(range(1, len(original) + 1))
    by_id = {record.content_id: record for record in records}
    for page, item in zip(original, inventory, strict=True):
        assert page.get_text().strip()
        assert item["pdf_page_label"] == page.get_label()
        assert item["printed_page"] == (None if page.number == 0 else page.get_label())
        assert item["text_blocks"]
        for content_id in item["text_blocks"]:
            record = by_id[content_id]
            assert record.type == "text"
            assert item["page"] in {source.page for source in record.sources}


@pytest.mark.parametrize("payload, error", [(None, "does not exist"), (b"%PDF-1.7\ntruncated", "corrupt")])
def test_missing_and_corrupt_input(tmp_path, monkeypatch, caplog, payload, error):
    source = tmp_path / "bad.pdf"
    output = tmp_path / "output"
    if payload is not None:
        source.write_bytes(payload)
    monkeypatch.setattr("sys.argv", ["pdf_parser", "--input", str(source), "--output-dir", str(output)])
    assert main() == 1
    assert not output.exists()
    event = json.loads(caplog.records[-1].getMessage())
    assert event["event"] == "extraction_failed"
    assert error in event["error"].lower()
    if payload is None:
        with pytest.raises(FileNotFoundError, match=error):
            extract_document(source, output)
    else:
        with pytest.raises(ValueError, match=error):
            extract_document(source, output)


def test_valid_pdf_with_wrong_fingerprint_is_rejected(tmp_path):
    source = tmp_path / "other.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_text((50, 50), "Another PDF")
        doc.save(source)
    with pytest.raises(ValueError, match="SHA-256"):
        extract_document(source, tmp_path / "output")


@pytest.mark.parametrize("label, kind, count", [("Table", "table", 15), ("Figure", "figure", 18)])
def test_visual_inventory_matches_printed_captions(extraction, original, label, kind, count):
    _, _, _, records, inventory = extraction
    rx = re.compile(rf"(?m)^({label} [1-9A]\.\d+\.\d+)\. ")
    source_captions = {
        (page.number + 1, label_match)
        for page in original for label_match in rx.findall(page.get_text())
    }
    records_for_kind = [r for r in records if r.type == kind]
    from_inventory = {(p["page"], value) for p in inventory for value in p[f"{kind}s"]}
    assert len(records_for_kind) == len(source_captions) == count
    assert {(rec.page, rec.label) for rec in records_for_kind} == from_inventory == source_captions


def test_table_relationships_and_markdown(extraction):
    root, _, manifest, records, _ = extraction
    tables = {r.label: r for r in records if r.type == "table"}
    assert sum(len(t.content.rows) for t in tables.values()) == 71
    comparison = tables["Table 3.5.1"]
    assert comparison.content.headers == ["", "Ordinary least squares", "Ridge", "Lasso"]
    row = next(row for row in comparison.content.rows if row[0] == "Sets weights exactly to zero")
    assert dict(zip(comparison.content.headers[1:], row[1:])) == {
        "Ordinary least squares": "no", "Ridge": "no", "Lasso": "yes",
    }
    appendix = tables["Table A.1.1"].content
    scale = appendix.headers.index("Scales to\nbig data")
    assert {row[0].replace("-\n", "") for row in appendix.rows if row[scale] == "slow"} == {
        "k-nearest neighbours", "Kernel SVM",
    }
    assert appendix.rows[-1][-1] == "images, audio, text, very\nlarge data"
    matrix = tables["Table 5.3.1"].content
    assert (matrix.row_group, matrix.column_group) == ("Actual", "Predicted")
    assert matrix.rows == [
        ["Positive", "True positive (TP)", "False negative (FN)"],
        ["Negative", "False positive (FP)", "True negative (TN)"],
    ]
    markdown_files = [path for path in manifest["files"] if path.startswith("tables/") and path.endswith(".md")]
    assert len(markdown_files) == len(tables)
    for path in markdown_files:
        markdown = (root / path).read_text(encoding="utf-8")
        table = tables["Table " + Path(path).stem.removeprefix("table-")]
        assert f"# {table.label}" in markdown
        assert len([line for line in markdown.splitlines() if line.startswith("|")]) == len(table.content.rows) + 2


def test_figure_crops_decode_and_match_the_original(extraction, original):
    root, _, _, records, _ = extraction
    for figure in (r for r in records if r.type == "figure"):
        page = original[figure.page - 1]
        clip = pymupdf.Rect(figure.sources[0].bbox)
        assert page.rect.contains(clip)
        pix = page.get_pixmap(dpi=figure.content.dpi, clip=clip)
        reference = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        with Image.open(root / figure.content.image_path) as crop:
            crop.load()
            assert crop.format == "PNG"
            assert crop.size == (figure.content.width, figure.content.height)
            assert min(crop.size) > 300
            assert ImageChops.difference(crop, reference).getbbox() is None
            assert ImageChops.difference(crop, Image.new("RGB", crop.size, "white")).getbbox()
        assert figure.verification_status == "source_verified"
    loan = next(r for r in records if r.label == "Figure 7.1.1")
    words = original[32].get_text(clip=pymupdf.Rect(loan.sources[0].bbox))
    assert "Income above 40k?" in words and "Debt ratio above 0.45?" in words
    assert words.count("Approve") == words.count("Reject") == 2
    assert loan.citation().model_dump() == {
        "section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1",
    }


def test_sections_reading_order_and_multipage_records(extraction, original):
    _, _, _, records, inventory = extraction
    refs = {r.label: r for r in records if r.type in {"table", "figure"}}
    for item in refs.values():
        expected_prefix = item.label.split(" ")[1].rsplit(".", 1)[0]
        assert item.section.startswith(expected_prefix + " ")
    assert refs["Table 3.5.1"].section == "3.5 Regularisation"
    assert refs["Table A.1.1"].section == "A.1 Algorithm Selection Guide"
    assert refs["Figure 3.4.1"].section.startswith("3.4 ")
    assert refs["Figure 5.3.1"].section.startswith("5.3 ")
    assert refs["Figure 8.1.1"].section.startswith("8.1 ")
    random_search = next(r for r in records if r.type == "text" and r.content.text.startswith("Random search."))
    assert [s.page for s in random_search.sources] == [26, 27]
    assert random_search.citation(27).label == ""
    assert "only a few hyperparameters really matter" in random_search.content.text
    assert random_search.content_id in inventory[26]["text_blocks"]
    summary = next(r for r in records if r.type == "text" and r.page == 31
                   and r.content.kind == "chapter_summary")
    assert "Laplace smoothing" in summary.content.text
    assert [s.page for s in summary.sources] == [31, 32]
    for r in records:
        for s in r.sources:
            assert original[s.page - 1].rect.contains(pymupdf.Rect(s.bbox))


def test_formula_integrity_and_complete_worked_examples(extraction, original):
    _, _, _, records, inventory = extraction
    by_id = {r.content_id: r for r in records}
    formulas = {r.content_id.split(":")[-1]: r for r in records if r.type == "formula"}
    equation_ids = {r.content.equation_number for r in formulas.values() if r.content.equation_number}
    assert equation_ids == {"2.2.1", "2.3.1", "3.1.1", "4.1.1"}
    for text in (r.content.text for r in records if r.type == "text"):
        assert all(f"({number})" not in text for number in equation_ids)
    for formula in formulas.values():
        assert formula.content.original_expression
        assert all(link in by_id for link in formula.content.related_content_ids)
        if formula.content.equation_number:
            page = original[formula.page - 1]
            assert f"({formula.content.equation_number})" in page.get_text(
                clip=pymupdf.Rect(formula.sources[0].bbox)
            )
        assert formula.citation().label == ""
    assert formulas["euclidean-distance"].content.source_form == "prose_rule"
    assert formulas["precision"].content.original_expression == "TP / (TP + FP)"
    assert "P(evidence)" in formulas["bayes-theorem"].content.original_expression
    house = formulas["house-price"]
    example = by_id[house.content.related_content_ids[0]]
    assert example.page == house.page == 16
    assert example.content.kind == "worked_example"
    assert "100 m² house aged 20 years" in example.content.text
    assert "235, the residual is +15." in example.content.text
    assert house.content.normalized_expression == "40 + 2.1 * area_m2 - 1.5 * age_years"
    def price(area, age):
        return (Decimal("40") + Decimal("2.1") * area - Decimal("1.5") * age) * 1000
    assert price(100, 20) == 220000
    assert price(70, 5) == 179500
    assert house.content.units["result"] == "thousands of dollars"
    example_titles = {
        (p.number + 1, title.strip())
        for p in original for title in re.findall(r"(?m)^Worked Example: (.+)$", p.get_text())
    }
    assert {(p["page"], title) for p in inventory for title in p["worked_examples"]} == example_titles


def test_schema_rejects_invalid_metadata():
    with pytest.raises(ValidationError, match="table or figure label"):
        Citation(section="7.1 Decision Trees", page=33, type="figure", label="7.1.1")
    with pytest.raises(ValidationError):
        Citation(section="Preface", page=0, type="text")
    with pytest.raises(ValidationError, match="positive area"):
        SourceRegion(page=1, printed_page=None, bbox=(5, 0, 2, 20))
    with pytest.raises(ValidationError, match="align"):
        TableContent(headers=["A", "B"], rows=[["x"]])


def test_repeatability_no_duplicates_and_hash_manifest(extraction, tmp_path):
    root, manifest_path, manifest, records, _ = extraction
    expected = {*manifest["files"], manifest_path.relative_to(root).as_posix()}
    ids = [r.content_id for r in records]
    assert len(ids) == len(set(ids))
    text_regions = [(item.page, item.bbox) for r in records if r.type == "text" for item in r.sources]
    assert len(text_regions) == len(set(text_regions))
    input_copy = tmp_path / "reference copy.pdf"
    input_copy.write_bytes(DEFAULT_INPUT.read_bytes())
    last_write = manifest_path.stat().st_mtime_ns
    assert extract_document(input_copy, root) == manifest_path
    assert manifest_path.stat().st_mtime_ns == last_write
    assert {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} == expected
    for path, expected_hash in manifest["files"].items():
        assert sha256((root / path).read_bytes()).hexdigest() == expected_hash
    fresh = tmp_path / "second output"
    regenerated = extract_document(input_copy, fresh)
    assert regenerated.read_bytes() == manifest_path.read_bytes()
    for path, expected_hash in manifest["files"].items():
        assert sha256((fresh / path).read_bytes()).hexdigest() == expected_hash
