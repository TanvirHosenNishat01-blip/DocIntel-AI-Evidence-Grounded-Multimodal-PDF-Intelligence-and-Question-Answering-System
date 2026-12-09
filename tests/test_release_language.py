from types import SimpleNamespace

from fastapi.testclient import TestClient
from httpx2 import ReadTimeout
import pytest

from app.config import Settings
from app.main import create_app
from app.reasoning.answer_generator import AnswerService
from app.reasoning.language import CLARIFY_REFERENT, LocalizedAnswer, detect_language, missing_referent
from app.reasoning.llm_provider import GeminiProvider, ProviderFailure, ProviderMetrics
from app.reasoning.terminology import bengali_prose, localize_table_text


@pytest.mark.parametrize(("question", "language"), [
    ("eta kivabe kaj kore?", "bn"),
    ("etar formula ki?", "bn"),
    ("oita keno use kore?", "bn"),
    ("Eta kon model bolo?", "bn"),
    ("সেটার সূত্র কী?", "bn"),
    ("which one is better?", "en"),
    ("how does it work?", "en"),
    ("etar formula ki? Answer in English.", "en"),
    ("How does that method work? Answer in Bangla.", "bn"),
])
def test_stateless_ambiguity_clarifies_before_retrieval(question, language):
    corpus = SimpleNamespace(chunks=[], decision_trees=[], figure_descriptions=[])
    service = AnswerService(SimpleNamespace(corpus=corpus))
    with TestClient(create_app(service_factory=lambda _: service)) as client:
        r = client.post("/ask", json={"question": question})
    assert r.status_code == 200
    assert r.json() == {"answer": CLARIFY_REFERENT[language], "sources": []}
    assert r.headers["x-docintel-route"] == "clarification"
    assert r.headers["x-docintel-language-calls"] == "0"


@pytest.mark.parametrize("question", [
    "Which one is better for KNN, Euclidean or Manhattan?",
    "How does PCA work?",
    "এটার সূত্র কী, linear regression এর কথা বলছি",
    "etar formula ki for SVM?",
    "What is the capital of Mars?",
    "Calculate precision when tp = 5.",
])
def test_referent_guard_keeps_specific_or_numerical_requests(question):
    assert not missing_referent(detect_language(question).question)


def test_prose_guard_rejects_bengali_preface_followed_by_english_answer():
    assert not bengali_prose("উত্তর। Information gain computes a size weighted average of the child groups.")
    assert not bengali_prose("উত্তর নিচে।\n\nThe calculated response is a weighted difference for each of the supplied groups.")
    assert bengali_prose("Table 3.5.1 অনুযায়ী Ridge ও Lasso ভিন্ন পেনাল্টি ব্যবহার করে।")
    assert bengali_prose("ল্যাসো ওজনকে ঠিক শূন্য করে।")


def test_local_table_renderer_keeps_values_with_their_live_column():
    first = "Penalty on weights — Ridge: sum of squares. Lasso: sum of absolute values."
    second = "Sets weights exactly to zero — Lasso: yes. Ridge: no."
    answer = localize_table_text(first + "\n" + second)
    assert "Ridge: বর্গের যোগফল" in answer
    assert "Lasso: পরম মানের যোগফল" in answer
    assert "Lasso: হ্যাঁ। Ridge: না" in answer
    assert localize_table_text("Some unrecognized field — Ridge: high. Lasso: low.") is None


class Clock:
    now = 10.0

    def time(self):
        return self.now

    def wait(self, seconds):
        self.now += seconds


def test_language_stages_share_at_most_one_transport_retry():
    clock = Clock()
    calls = []
    replies = iter([ReadTimeout("temporary"), SimpleNamespace(text='{"answer":"verified"}'), ReadTimeout("again")])

    def send(**kwargs):
        calls.append(kwargs["contents"])
        response = next(replies)
        if isinstance(response, Exception):
            raise response
        return response

    provider = GeminiProvider(Settings(), client=SimpleNamespace(models=SimpleNamespace(generate_content=send)),
                              pause=clock.wait, clock=clock.time)
    metrics = ProviderMetrics()
    with provider.request_budget():
        assert provider.language_json("translate", LocalizedAnswer, "draft", metrics=metrics).answer == "verified"
        with pytest.raises(ProviderFailure, match="provider_timeout"):
            provider.language_json("review", LocalizedAnswer, "review", metrics=metrics)
    assert calls == ["draft", "draft", "review"]
    assert metrics.language_transport_retries == 1
    assert metrics.generations == 2 and metrics.attempts == 3
