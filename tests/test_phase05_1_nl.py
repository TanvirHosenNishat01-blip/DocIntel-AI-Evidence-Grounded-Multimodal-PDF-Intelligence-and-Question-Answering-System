"""Phase 05.1 tests: NL query understanding, video regressions, overviews, and status API."""
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.main import create_app
from app.reasoning.answer_generator import AnswerService
from app.reasoning.grounding import UNKNOWN
from app.retrieval.corpus import load_corpus
from app.retrieval.embeddings import Embedder
from app.retrieval.hybrid_search import HybridRetriever
from app.retrieval.query_understanding import analyze_query, expand_abbreviations
from app.retrieval.vector_store import load_index, select_backend

ROOT = Path("data")


@pytest.fixture(scope="module")
def settings():
    cfg = Settings(_env_file=None, gemini_api_key="", gemini_model="")
    manifest = cfg.vector_index_path / "manifest.json"
    if manifest.is_file():
        cfg.vector_backend = json.loads(manifest.read_bytes())["backend"]
    return cfg


@pytest.fixture(scope="module")
def runtime(settings):
    data, checksum = load_corpus(settings.corpus_manifest, ROOT)
    embedder = Embedder(settings, local_only=True)
    store = load_index(settings.vector_index_path, data, checksum, embedder, select_backend(settings.vector_backend))
    return HybridRetriever(data, embedder, store, settings)


@pytest.fixture
def api(settings, runtime):
    with TestClient(create_app(settings, service_factory=lambda _: AnswerService(runtime))) as client:
        yield client


def test_query_understanding_expands_book_abbreviations_safely():
    expanded, applied = expand_abbreviations("Compare ML, KNN, SVM, PCA, SGD, MSE, RMSE, MAE, and ROC")
    for abbr in ("ML", "KNN", "SVM", "PCA", "SGD", "MSE", "RMSE", "MAE", "ROC"):
        assert abbr in applied
    assert "machine learning" in expanded
    assert "k-nearest neighbours" in expanded
    assert "support vector machine" in expanded
    assert "principal component analysis" in expanded

    # Ambiguous abbreviation "CV" must NOT be blindly expanded.
    cv_expanded, cv_applied = expand_abbreviations("What is CV?")
    assert cv_applied == {}
    assert cv_expanded == "What is CV?"
    assert expand_abbreviations("Compare nested CV and stratified CV")[0] == (
        "Compare nested cross-validation and stratified cross-validation"
    )

    assert analyze_query("Talk about the book.").intent == "book_overview"
    assert analyze_query("What is this book about?").intent == "book_overview"
    assert analyze_query("Summarize Chapter 3.").intent == "chapter_summary"
    assert analyze_query("Summarize Chapter 3.").chapter_target == 3
    assert analyze_query("What does the appendix cover?").chapter_target == "A"


def test_compound_table_request_does_not_return_a_fragment(api):
    response = api.post("/ask", json={
        "question": "In Table 5.5.1 compare low and high validation error, and give a reason for each diagnosis.",
    })
    assert response.status_code == 503
    assert response.headers["X-DocIntel-Route"] == "provider_unconfigured"


def test_video_failure_a_what_is_ml_regression(api):
    resp = api.post("/ask", json={"question": "What is ML?"})
    assert resp.status_code == 200
    body = resp.json()
    assert "Definition 1.1.1" in body["answer"]
    assert "learning from data" in body["answer"].lower()
    assert any(s["page"] == 5 and s["section"] == "1.1 Defining Machine Learning" for s in body["sources"])

    # Informal bare acronym without question mark also resolves cleanly.
    short = api.post("/ask", json={"question": "ml"})
    assert short.status_code == 200
    assert "learning from data" in short.json()["answer"].lower()


def test_video_failure_b_talk_about_the_book_regression(api):
    for prompt in (
        "Talk about the book.",
        "What is this book about?",
        "Summarize the reference document",
        "What topics does this book cover?",
        "What will I learn from this book?",
    ):
        resp = api.post("/ask", json={"question": prompt})
        assert resp.status_code == 200, prompt
        body = resp.json()
        assert "Machine Learning Essentials" in body["answer"]
        assert "Chapter 1" in body["answer"]
        assert any(s["section"] == "Preface" and s["page"] == 2 for s in body["sources"])


def test_chapter_summaries_and_plural_section_no_false_abstention(api, runtime):
    ch3 = api.post("/ask", json={"question": "Summarize Chapter 3."})
    assert ch3.status_code == 200
    assert "Linear regression" in ch3.json()["answer"]
    assert any(s["page"] == 19 for s in ch3.json()["sources"])

    app_resp = api.post("/ask", json={"question": "What does the appendix cover?"})
    assert app_resp.status_code == 200
    assert "Algorithm Selection Guide" in app_resp.json()["answer"]

    # Plural exact section matching ("Sections 5.1 and 5.2") must match both
    # sections and NEVER falsely abstain on P05-SYN-01.
    exact = runtime.exact_matches("Using Sections 5.1 and 5.2, explain cross-validation.")
    assert any("5-1-splitting-the-data" in cid for cid in exact)
    assert any("5-2-cross-validation" in cid for cid in exact)

    syn = api.post(
        "/ask",
        json={"question": "Using Sections 5.1 and 5.2, explain how cross-validation helps choose a model and why the final test set must stay separate."},
    )
    assert syn.status_code == 503
    assert "configured Gemini" in syn.json()["detail"]


def test_abbreviation_table_and_formula_preservation(api):
    # Abbreviation "KNN" works on Table A.1.1 while "Kernel SVM" is not broken by SVM expansion.
    knn_tbl = api.post("/ask", json={"question": "In Table A.1.1, does KNN need feature scaling?"})
    assert knn_tbl.status_code == 200 and "yes" in knn_tbl.json()["answer"].lower()
    svm_tbl = api.post("/ask", json={"question": "In Table A.1.1, what is the interpretability of Kernel SVM?"})
    assert svm_tbl.status_code == 200 and "low" in svm_tbl.json()["answer"].lower()

    # Unsupported questions still abstain cleanly.
    for q in ("Who discovered penicillin?", "Who won the 2024 FIFA World Cup?"):
        r = api.post("/ask", json={"question": q})
        assert r.status_code == 200 and r.json() == {"answer": UNKNOWN, "sources": []}


def test_runtime_status_capabilities_and_ui_elements(api):
    for endpoint in ("/ready", "/api/status"):
        res = api.get(endpoint)
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ready"
        assert data["provider"] == "unconfigured"
        assert data["capabilities"]["local_reasoning"] is True
        assert data["capabilities"]["llm_synthesis"] is False
        assert data["capabilities"]["llm_model"] is None

    html = api.get("/").text
    assert "Talk about the book." in html
    assert "What is ML?" in html
    assert "lightbox" in html
