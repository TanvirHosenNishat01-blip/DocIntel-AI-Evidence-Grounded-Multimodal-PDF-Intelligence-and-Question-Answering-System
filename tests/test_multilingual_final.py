from types import SimpleNamespace

from google.genai import errors
from httpx2 import ReadTimeout
import pytest

from app.config import Settings
from app.reasoning.language import (
    BN_FALLBACK, LanguageCache, detect_language, localize_answer, normalize_locally,
)
from app.reasoning.llm_provider import GeminiProvider, ProviderFailure, ProviderMetrics
from app.reasoning.table_reasoner import table_answer
from app.reasoning.terminology import locked_translation, preserves_markers, restore_translation
from app.schemas import AskResponse, Citation


def test_locked_translation_preserves_divergence_qualification_and_numeric_operators():
    source = "At a large learning rate the weights may oscillate or diverge. At x > 2 loss increases."
    masked, slots = locked_translation(source)
    assert "may oscillate or diverge" not in masked
    assert restore_translation("মান ভিন্ন হতে পারে।", slots) is None
    candidate = restore_translation("ওজন [[D0]]। x > 2 হলে ক্ষতি বাড়ে।", slots)
    assert "অভিসারিত না হয়ে বিচ্যুত হতে পারে" in candidate
    assert preserves_markers(source, masked, candidate)
    assert not preserves_markers(source, masked, candidate.replace(">", "<").replace("বাড়ে", "কমে"))
    assert not preserves_markers("Without scaling.", "Without scaling.", "স্কেলিং প্রয়োজন।")
    assert not preserves_markers("A feature increases.", "A feature increases.", "একটি বৈশিষ্ট্য কমে।")


def test_localization_caches_only_validated_prose_and_preserves_citations():
    class Provider:
        def __init__(self):
            self.replies = iter([{"answer": "ওজন ভিন্ন হতে পারে।"},
                                 {"answer": "ওজন [[D0]]।"}, {"equivalent": True}])

        def language_json(self, system, schema, payload, *, metrics):
            metrics.generations += 1
            return schema.model_validate(next(self.replies))

    original = AskResponse(answer="The weights may diverge.",
                           sources=[Citation(section="2.3 Optimisation", page=13, type="text", label="")])
    cache = LanguageCache(SimpleNamespace(source_pdf_sha256="source", phase02_run_id="corpus"))
    provider, metrics = Provider(), ProviderMetrics()
    failed, outcome = localize_answer(original, "provider", provider, metrics, cache=cache)
    assert outcome == "fallback" and failed.answer.startswith(BN_FALLBACK)
    assert not cache.entries
    answer, outcome = localize_answer(original, "provider", provider, metrics, cache=cache)
    assert outcome == "verified" and "অভিসারিত না হয়ে বিচ্যুত হতে পারে" in answer.answer
    assert answer.sources == original.sources
    warm, outcome = localize_answer(original, "provider", provider, metrics, cache=cache)
    assert warm == answer and outcome == "cached"
    assert metrics.generations == 3 and metrics.cache_hits == 1


def test_local_figure_uses_decision_and_thresholds_without_a_model():
    source = Citation(section="7.1 Decision Trees", page=33, type="figure", label="Figure 7.1.1")
    result = AskResponse(answer="Reject. Income above 40k? Yes (income stated as above 42k). "
                               "Debt ratio above 0.45? Yes (debt ratio 0.52).", sources=[source])
    response, outcome = localize_answer(result, "figure", None, ProviderMetrics())
    assert outcome == "local" and response.sources == [source]
    for literal in ("প্রত্যাখ্যান", "40k", "42k", "0.45", "0.52"):
        assert literal in response.answer


@pytest.mark.parametrize(("question", "expected"), [
    ("Machine learning bolte ki bujhay?", "What does Machine learning mean?"),
    ("Overfitting komanor upay ki?", "How can Overfitting be reduced?"),
    ("Gradient descent keno use kora hoy?", "Why is Gradient descent used?"),
    ("৮৫ বর্গমিটারের ৭ বছর পুরোনো বাড়ির দাম কত?", "House price: 85 square metres 7 years old?"),
    ("Sigmoid er input minus 1.25 hole output koto?", "What is sigmoid at -1.25?"),
    ("নিউটনের জন্ম কবে?", "When was নিউটন born?"),
    ("Why does the SVM margin matter?", "Why does the SVM margin matter?"),
])
def test_normalization_preserves_values_and_query_meaning(question, expected):
    assert normalize_locally(detect_language(question)) == expected


def test_comparison_comes_from_distinct_table_columns():
    chunk = SimpleNamespace(metadata={"normalized_table": {
        "headers": ["Property", "First method", "Second method", "Third method"],
        "rows": [["Penalty", "sum of squares", "sum of absolute values", "none"],
                 ["Sets weights exactly to zero", "no", "yes", "no"]],
    }})
    answer = table_answer("What is the difference between First method and Second method?", chunk)
    assert "First method: sum of squares" in answer and "Second method: yes" in answer
    assert "Third method" not in answer
    assert table_answer("What is the difference between First method and Unknown method?", chunk) is None


class FakeClock:
    now = 10.0

    def time(self):
        return self.now

    def wait(self, seconds):
        self.now += seconds


def test_structured_truncation_gets_exactly_one_repair():
    replies = iter([
        SimpleNamespace(text='{"status":', candidates=[SimpleNamespace(finish_reason="MAX_TOKENS")]),
        SimpleNamespace(text='{"status":"insufficient"}', candidates=[SimpleNamespace(finish_reason="STOP")]),
    ])
    provider = GeminiProvider(Settings(), client=SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **_: next(replies))),
    )
    metrics = ProviderMetrics()
    with provider.request_budget():
        assert provider.generate("{}", metrics=metrics).status == "insufficient"
    assert metrics.generations == 2 and metrics.attempts == 2 and metrics.schema_repairs == 1
    assert metrics.finish_reasons == ["MAX_TOKENS", "STOP"]
    assert metrics.validation_failures == ["truncated"]


def test_quota_retry_after_gates_language_and_synthesis():
    clock = FakeClock()
    attempts = []

    def call(**kwargs):
        attempts.append(kwargs)
        raise errors.ClientError(429, {"error": {"message": "test"}},
                                 response=SimpleNamespace(headers={"retry-after": "8"}))

    provider = GeminiProvider(Settings(), client=SimpleNamespace(models=SimpleNamespace(generate_content=call)),
                              pause=clock.wait, clock=clock.time)
    metrics = ProviderMetrics()
    with provider.request_budget():
        with pytest.raises(ProviderFailure, match="provider_rate_limited"):
            provider.generate("{}", metrics=metrics)
        with pytest.raises(ProviderFailure, match="provider_rate_limited"):
            provider.generate("{}", metrics=metrics)
    assert metrics.attempts == len(attempts) == 1
    assert clock.now == 10


def test_transport_timeout_retains_one_retry_with_shared_deadline():
    clock = FakeClock()
    timeouts = []

    def call(**kwargs):
        timeouts.append(kwargs["config"].http_options.timeout)
        clock.wait(3)
        raise ReadTimeout("test")

    provider = GeminiProvider(Settings(llm_timeout_seconds=3, llm_max_retries=1),
                              client=SimpleNamespace(models=SimpleNamespace(generate_content=call)),
                              pause=clock.wait, clock=clock.time)
    metrics = ProviderMetrics()
    with provider.request_budget():
        with pytest.raises(ProviderFailure, match="provider_timeout"):
            provider.generate("{}", metrics=metrics)
    assert timeouts == [3000, 3000]
    assert metrics.errors == ["provider_timeout", "provider_timeout"]
