from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.reasoning.answer_generator import AnswerService
from app.reasoning.language import (
    BN_FALLBACK, BN_UNKNOWN, LanguageError, LanguageIntent, NormalizedQuestion,
    TranslationReview, detect_language, localize_answer, normalize_locally, prepare_query,
)
from app.reasoning.llm_provider import ProviderFailure, ProviderMetrics
from app.schemas import AskResponse, Citation


@pytest.mark.parametrize(("question", "detected", "response", "expected"), [
    ("What are machine learning?", "en", "en", "What is machine learning?"),
    ("How knn works explain me", "en", "en", "How does knn work?"),
    ("explan overfitng", "en", "en", "explain overfitting"),
    ("Machine learning ki?", "banglish", "bn", "What is Machine learning?"),
    ("KNN kebabe kaj kore?", "banglish", "bn", "How does KNN work?"),
    ("Overfitting ar underfitting er moddhe difference ki?", "banglish", "bn",
     "What is the difference between Overfitting and underfitting?"),
    ("গ্রেডিয়েন্ট ডিসেন্ট কীভাবে কাজ করে?", "bn", "bn", "How does gradient descent work?"),
    ("Gradient Descent কীভাবে কাজ করে?", "mixed", "bn", "How does Gradient Descent work?"),
    ("Explain KNN in Bangla.", "en", "bn", "Explain KNN"),
    ("মেশিন লার্নিং কী? Answer in English.", "bn", "en", "What is machine learning?"),
    ("৭০ বর্গমিটার আয়তন এবং পাঁচ বছর পুরোনো বাড়ির আনুমানিক দাম কত?", "bn", "bn",
     "House price: 70 square metres 5 years old?"),
    ("সিগময়েড z = ঋণাত্মক ২.৫ এর মান কত?", "mixed", "bn", "What is sigmoid at -2.5?"),
    ("What is KI in this expression?", "en", "en", "What is KI in this expression?"),
    ("PCA", "ambiguous", "en", "PCA"),
    ("P(y | x) = 0.35 for Formula 2.3.2?", "en", "en", "P(y | x) = 0.35 for Formula 2.3.2?"),
])
def test_intent_and_conservative_normalization(question, detected, response, expected):
    intent = detect_language(question)
    assert (intent.detected, intent.response) == (detected, response)
    assert normalize_locally(intent) == expected


class LanguageProvider:
    def __init__(self, *drafts):
        self.drafts = iter(drafts)
        self.calls = []

    def language_json(self, system, schema, payload, *, metrics):
        self.calls.append(schema)
        metrics.generations += 1
        metrics.attempts += 1
        value = next(self.drafts)
        if isinstance(value, Exception):
            raise value
        return schema.model_validate(value)


def test_model_normalizer_cannot_change_reference_or_route_math():
    provider = LanguageProvider({
        "detected_language": "mixed", "response_language": "bn",
        "normalized_query": "How do the two methods in Table 7.2.2 differ?", "ambiguous": False,
    })
    source = LanguageIntent("mixed", "bn", "Table 7.2.1-এর পদ্ধতি দুটির পার্থক্য কী?")
    with pytest.raises(LanguageError):
        prepare_query(source, provider, ProviderMetrics())
    assert provider.calls == [NormalizedQuestion]
    assert prepare_query(LanguageIntent("bn", "bn", "অচেনা হিসাবটি ২ এবং ৩ দিয়ে করি কীভাবে?"),
                         provider, ProviderMetrics()) is None
    assert provider.calls == [NormalizedQuestion]


def test_localization_checks_metadata_numbers_and_independent_semantic_review():
    original = AskResponse(answer="Table 3.5.1 cites two methods and gives a rate of 10%.",
                           sources=[Citation(section="3.5 Regularisation", page=18, type="table", label="Table 3.5.1")])
    wrong = LanguageProvider({"answer": "Table 3.5.1 এ হার 11%।"})
    fallback, status = localize_answer(original, "provider", wrong, ProviderMetrics())
    assert status == "fallback" and fallback.answer == BN_FALLBACK + original.answer
    assert fallback.sources == original.sources and len(wrong.calls) == 1
    mistranslation = "Table 3.5.1 এ বলা হয়েছে গতি বাড়ে এবং হার 10%।"
    denied = LanguageProvider({"answer": mistranslation}, {"equivalent": False})
    assert localize_answer(original, "provider", denied, ProviderMetrics())[1] == "fallback"
    assert denied.calls[-1] is TranslationReview
    correct = LanguageProvider({"answer": "Table 3.5.1 এ দুটি পদ্ধতি উল্লেখ করা হয়েছে এবং হার 10%।"},
                               {"equivalent": True})
    verified, status = localize_answer(original, "provider", correct, ProviderMetrics())
    assert status == "verified" and verified.sources == original.sources
    assert verified.answer.endswith("10%।")


def test_public_api_preserves_sources_and_preserves_error_status(monkeypatch):
    service = AnswerService(SimpleNamespace(corpus=SimpleNamespace(chunks=[], decision_trees=[], figure_descriptions=[])))
    source = Citation(section="3.2 Fitting a Line", page=16, type="formula", label="")
    calculation = "Price = 40 + 2.1 × 70 − 1.5 × 5 = 179.5 thousand dollars, or $179,500.00."
    seen = []

    def answer(question, profile):
        seen.append(question)
        if "House price" in question:
            profile["route"] = "calculation"
            return AskResponse(answer=calculation, sources=[source])
        if "planet" in question:
            from app.reasoning.grounding import UNKNOWN
            profile["route"] = "abstention"
            return AskResponse(answer=UNKNOWN, sources=[])
        raise ProviderFailure("provider_timeout")

    monkeypatch.setattr(service, "_answer_english", answer)
    with TestClient(create_app(service_factory=lambda _: service)) as client:
        result = client.post("/ask", json={"question": "৭০ বর্গমিটার আয়তন ও ৫ বছর পুরোনো বাড়ির দাম কত?"})
        assert result.status_code == 200
        assert set(result.json()) == {"answer", "sources"}
        assert result.json()["sources"] == [source.model_dump()]
        assert "40 + 2.1 × 70 − 1.5 × 5 = 179.5" in result.json()["answer"]
        assert "$179,500.00" in result.json()["answer"]
        assert result.headers["x-docintel-language-calls"] == "0"

        unsupported = client.post("/ask", json={"question": "Answer in Bangla" + "?"})
        assert unsupported.status_code == 504
        result = client.post("/ask", json={"question": "What is the planet? Answer in Bangla."})
        assert result.json() == {"answer": BN_UNKNOWN, "sources": []}
        timeout = client.post("/ask", json={"question": "KNN kebabe kaj kore?"})
        assert timeout.status_code == 504 and "সময়ের" in timeout.json()["detail"]
        assert seen[-1] == "How does KNN work?"
