"""UI delivery, citation previews, and restricted artifact boundaries."""

from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.main import create_app
from app.retrieval.corpus import load_corpus


@pytest.fixture(scope="module")
def data():
    settings = Settings(_env_file=None)
    if not settings.corpus_manifest.is_file():
        pytest.skip("Regenerate the verified Phase 02 corpus for evidence integration tests.")
    return settings, load_corpus(settings.corpus_manifest, settings.data_root)[0]


def client_for(settings, corpus):
    return TestClient(create_app(settings, service_factory=lambda _: SimpleNamespace(
        retriever=SimpleNamespace(corpus=corpus),
    )))


def test_working_app_serves_frontend_with_csp():
    with TestClient(create_app()) as client:
        page = client.get("/")
        assert page.status_code == 200 and "Ask the reference book" in page.text
        assert "default-src 'self'" in page.headers["content-security-policy"]
        assert client.get("/static/style.css").status_code == 200
        js = client.get("/static/app.js")
        assert js.status_code == 200 and "textContent" in js.text
        assert client.get("/docs").status_code == 200
        assert client.get("/static/../.env").status_code == 404


def test_table_and_figure_are_verified_citation_previews(data):
    settings, corpus = data
    with client_for(settings, corpus) as client:
        table = client.get("/api/evidence", params={
            "section": "A.1 Algorithm Selection Guide", "page": 47, "type": "table", "label": "Table A.1.1",
        })
        assert table.status_code == 200 and table.headers["cache-control"] == "no-store"
        grid = table.json()["table"]
        assert len(grid["headers"]) == 5 and len(grid["rows"]) == 8
        assert grid["rows"][6][3] == "slow"
        figure = client.get("/api/evidence", params={
            "section": "7.1 Decision Trees", "page": 33, "type": "figure", "label": "Figure 7.1.1",
        })
        assert figure.status_code == 200
        description = figure.json()["figure"]
        assert description["image_id"] == "7.1.1"
        assert "40k" in description["description"]
        png = client.get("/api/evidence/figures/" + description["image_id"])
        assert png.status_code == 200 and png.headers["content-type"] == "image/png"
        assert png.content.startswith(b"\x89PNG\r\n\x1a\n")
        assert png.headers["x-content-type-options"] == "nosniff"
        assert "crop_image_path" not in figure.text


def test_text_formula_and_mismatched_citation(data):
    settings, corpus = data
    with client_for(settings, corpus) as client:
        text = client.get("/api/evidence", params={
            "section": "1.1 Defining Machine Learning", "page": 5, "type": "text",
        })
        assert text.status_code == 200
        assert any("Definition 1.1.1" in excerpt for excerpt in text.json()["excerpts"])
        formula = client.get("/api/evidence", params={
            "section": "3.2 Fitting by Least Squares", "page": 16, "type": "formula",
        })
        assert formula.status_code == 200
        assert any(item["units"]["result"] == "thousands of dollars" for item in formula.json()["formulas"])
        assert any("2.1 * area_m2" in item["normalized_expression"] for item in formula.json()["formulas"])
        invalid = {"section": "7.1 Decision Trees", "page": 34, "type": "figure", "label": "Figure 7.1.1"}
        assert client.get("/api/evidence", params=invalid).status_code == 404
        assert client.get("/api/evidence", params={**invalid, "page": 49}).status_code == 422
        assert client.get("/api/evidence", params={**invalid, "label": "../../.env"}).status_code == 422
        assert client.get("/api/evidence/figures/%2e%2e%2f.env").status_code == 404


@pytest.mark.parametrize("invalid_asset", ["../private.png", "missing.png", "corrupt.png"])
def test_image_preview_fails_closed(data, tmp_path, invalid_asset):
    settings, corpus = data
    target = tmp_path / "data"
    target.mkdir()
    (tmp_path / "private.png").write_bytes(b"private")
    (target / "corrupt.png").write_bytes(b"corrupt")
    entries = [
        figure.model_copy(update={"crop_image_path": invalid_asset})
        if figure.figure_label == "Figure 7.1.1" else figure
        for figure in corpus.figure_descriptions
    ]
    with client_for(settings.model_copy(update={"data_root": target}),
                    corpus.model_copy(update={"figure_descriptions": entries})) as client:
        response = client.get("/api/evidence/figures/7.1.1")
        assert response.status_code == 404
        assert response.json() == {"detail": "The verified figure crop is unavailable."}
        assert str(Path(target)) not in response.text
