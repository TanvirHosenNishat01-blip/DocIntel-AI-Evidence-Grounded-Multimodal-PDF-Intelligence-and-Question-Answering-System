"""FastAPI liveness, readiness and evidence-grounded question answering."""
import logging
from pathlib import Path
from threading import Lock
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ConfigDict, Field

from app.config import Settings
from app.evidence import EvidencePreview, preview
from app.schemas import AskResponse, Citation, StrictModel

LOG = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().with_name("static")
PREVIEW_HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


def verification_headers(profile: dict) -> dict[str, str]:
    headers = {"X-DocIntel-Route": profile.get("route", "unresolved"),
               "X-DocIntel-Provider-Calls": str(int("llm" in profile))}
    headers["X-DocIntel-Input-Language"] = profile.get("input_language", "en")
    headers["X-DocIntel-Response-Language"] = profile.get("response_language", "en")
    headers["X-DocIntel-Localization"] = profile.get("localization_outcome", "none")
    language = profile.get("language_metrics")
    headers["X-DocIntel-Language-Calls"] = str(language.generations if language else 0)
    headers["X-DocIntel-Language-Attempts"] = str(language.attempts if language else 0)
    headers["X-DocIntel-Language-Cache-Hits"] = str(language.cache_hits if language else 0)
    headers["X-DocIntel-Language-Transport-Retries"] = str(language.language_transport_retries if language else 0)
    if language and language.errors:
        headers["X-DocIntel-Language-Errors"] = ",".join(language.errors)
    if language and language.validation_failures:
        headers["X-DocIntel-Language-Validation"] = ",".join(language.validation_failures)
    if "llm" in profile:
        headers["Server-Timing"] = f"provider;dur={profile['llm']:.2f}"
    if (metrics := profile.get("provider_metrics")) is not None:
        headers["X-DocIntel-Provider-Generations"] = str(metrics.generations)
        headers["X-DocIntel-Provider-Attempts"] = str(metrics.attempts)
        headers["X-DocIntel-Provider-Responses"] = str(metrics.sdk_responses)
        headers["X-DocIntel-Provider-Schema-Repairs"] = str(metrics.schema_repairs)
        if metrics.finish_reasons:
            headers["X-DocIntel-Provider-Finish-Reasons"] = ",".join(metrics.finish_reasons)
        if metrics.validation_failures:
            headers["X-DocIntel-Provider-Validation"] = ",".join(metrics.validation_failures)
        headers["Server-Timing"] += (
            f", provider_sdk;dur={metrics.sdk_ms:.2f}, provider_validation;dur={metrics.validation_ms:.2f}"
        )
        for name, count in (("Input", metrics.input_tokens), ("Output", metrics.output_tokens),
                            ("Thought", metrics.thought_tokens)):
            if count is not None:
                headers[f"X-DocIntel-{name}-Tokens"] = str(count)
        if metrics.errors:
            headers["X-DocIntel-Provider-Errors"] = ",".join(metrics.errors)
    timings = [f"{key};dur={profile[key]:.2f}" for key in ("normalization", "localization") if key in profile]
    if timings:
        if "Server-Timing" in headers:
            timings.insert(0, headers["Server-Timing"])
        headers["Server-Timing"] = ", ".join(timings)
    return headers


class AskRequest(StrictModel):
    model_config = ConfigDict(str_strip_whitespace=True, strict=True)
    question: str = Field(min_length=1)


class AskBodyLimit:
    """Limit streamed and fixed-length bodies before JSON parsing."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] != "/ask" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return

        length = dict(scope["headers"]).get(b"content-length")
        if length is not None:
            if not length.isdigit():
                await JSONResponse({"detail": "Invalid Content-Length."}, 400)(scope, receive, send)
                return
            if int(length) > self.max_bytes:
                await JSONResponse({"detail": "Request body exceeds the configured limit."}, 413)(scope, receive, send)
                return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_bytes:
                await JSONResponse({"detail": "Request body exceeds the configured limit."}, 413)(scope, receive, send)
                return
            if not message.get("more_body", False):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            data, body = bytes(body), None
            return {"type": "http.request", "body": data, "more_body": False}

        await self.app(scope, replay, send)


def load_service(settings):
    from app.reasoning.answer_generator import AnswerService
    from app.reasoning.llm_provider import GeminiProvider
    from app.retrieval.corpus import load_corpus
    from app.retrieval.embeddings import Embedder
    from app.retrieval.hybrid_search import HybridRetriever
    from app.retrieval.vector_store import load_index, select_backend

    corpus, fingerprint = load_corpus(settings.corpus_manifest, settings.data_root)
    backend = select_backend(settings.vector_backend)
    embedder = Embedder(settings, local_only=True)
    store = load_index(settings.vector_index_path, corpus, fingerprint, embedder, backend)
    provider = None
    if settings.gemini_model.strip() and settings.gemini_api_key.get_secret_value().strip():
        provider = GeminiProvider(settings)
    return AnswerService(HybridRetriever(corpus, embedder, store, settings), provider)


def create_app(settings: Settings | None = None, *, service_factory=load_service) -> FastAPI:
    settings = settings or Settings()
    instance = FastAPI(title="DocIntel AI", version="0.5.0")
    instance.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    instance.add_middleware(AskBodyLimit, max_bytes=settings.max_request_bytes)
    lock = Lock()
    service = None

    def get_service():
        nonlocal service
        with lock:
            if service is None:
                try:
                    service = service_factory(settings)
                except Exception as exc:
                    LOG.error("Retrieval initialization failed (%s).", type(exc).__name__)
                    raise HTTPException(503, "Retrieval is unavailable. Verify the local corpus, model cache, and index.") from None
            return service

    @instance.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        # Avoid echoing arbitrary request bodies, secrets, or parser details.
        if any(item["type"] == "json_invalid" for item in error.errors()):
            return JSONResponse({"detail": "Malformed JSON request."}, 400)
        if request.url.path == "/api/evidence":
            return JSONResponse({"detail": "Provide a valid section, page, source type, and label."}, 422)
        return JSONResponse({"detail": "Provide a nonempty string question and no additional fields."}, 422)

    @instance.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "project": "DocIntel AI"}

    @instance.get("/", include_in_schema=False)
    def chat_ui():
        return FileResponse(STATIC_DIR / "index.html", headers={
            **PREVIEW_HEADERS,
            "Content-Security-Policy": (
                "default-src 'self'; img-src 'self' data:; object-src 'none'; "
                "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
            ),
        })

    def runtime_status_payload():
        engine = get_service()
        configured = bool(engine.provider)
        model_name = settings.gemini_model.strip() if configured else None
        return {
            "status": "ready",
            "vector_backend": engine.retriever.store.manifest["backend"],
            "provider": "configured" if configured else "unconfigured",
            "capabilities": {
                "local_reasoning": True,
                "llm_synthesis": configured,
                "llm_model": model_name,
                "summary": (
                    f"Local reasoning + Gemini ({model_name}) ready"
                    if configured
                    else "Local reasoning ready · LLM synthesis unconfigured"
                ),
            },
        }

    @instance.get("/ready")
    def ready():
        return runtime_status_payload()

    @instance.get("/api/status")
    def status_endpoint():
        return runtime_status_payload()

    @instance.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest, response: Response) -> AskResponse:
        if len(body.question) > settings.max_question_chars:
            raise HTTPException(413, "Question exceeds the configured character limit.")
        engine = get_service()
        from app.reasoning.grounding import GroundingError
        from app.reasoning.language import LanguageError
        from app.reasoning.llm_provider import ProviderFailure
        from app.retrieval.embeddings import InputTooLong

        profile = {}
        try:
            result = engine.ask(body.question, profile)
        except InputTooLong:
            raise HTTPException(413, "Question exceeds the embedding model's input limit.") from None
        except LanguageError:
            detail = ("প্রশ্নটির নির্ভরযোগ্য ইংরেজি রূপ যাচাই করা যায়নি।" if profile.get("response_language") == "bn"
                      else "The normalized question could not be verified.")
            raise HTTPException(502, detail, headers=verification_headers(profile)) from None
        except GroundingError as error:
            LOG.warning("Rejected an unverifiable provider response (%s).", error)
            detail = ("প্রদাতার উত্তর প্রমাণ যাচাইয়ে উত্তীর্ণ হয়নি।" if profile.get("response_language") == "bn"
                      else "The provider response failed evidence validation.")
            raise HTTPException(502, detail, headers=verification_headers(profile)) from None
        except ProviderFailure as error:
            LOG.warning("Generation failed (%s).", error.kind)
            status, detail = {
                "provider_unconfigured": (503, "This question requires a configured Gemini provider."),
                "provider_configuration_error": (503, "Gemini credentials or the configured model were rejected."),
                "provider_rate_limited": (503, "The provider is rate-limiting requests. Try again later."),
                "provider_timeout": (504, "The provider did not respond before the timeout."),
                "provider_unavailable": (503, "The provider is temporarily unavailable."),
                "invalid_provider_response": (502, "The provider returned an invalid response."),
            }[error.kind]
            if profile.get("response_language") == "bn":
                detail = {
                    "provider_unconfigured": "এই প্রশ্নের জন্য Gemini সংযোগ প্রয়োজন।",
                    "provider_configuration_error": "Gemini-এর সংযোগ বা মডেলের সেটিংস গ্রহণ করা হয়নি।",
                    "provider_rate_limited": "প্রদাতার অনুরোধসীমা পৌঁছে গেছে। পরে আবার চেষ্টা করুন।",
                    "provider_timeout": "প্রদাতা নির্ধারিত সময়ের মধ্যে উত্তর দেয়নি।",
                    "provider_unavailable": "প্রদাতা সাময়িকভাবে অনুপলব্ধ।",
                    "invalid_provider_response": "প্রদাতার উত্তর প্রত্যাশিত বিন্যাসে নেই।",
                }[error.kind]
            raise HTTPException(status, detail, headers=verification_headers(profile)) from None
        except Exception as exc:
            LOG.error("Question processing failed (%s).", type(exc).__name__)
            raise HTTPException(500, "The question could not be processed.") from None
        response.headers.update(verification_headers(profile))
        return result

    @instance.get("/api/evidence", response_model=EvidencePreview)
    def read_evidence(source: Annotated[Citation, Query()], response: Response):
        result = preview(get_service().retriever.corpus, source)
        if result is None:
            raise HTTPException(404, "Citation not found in the verified corpus.")
        response.headers.update(PREVIEW_HEADERS)
        return result

    @instance.get("/api/evidence/figures/{image_id}")
    def read_figure(image_id: str):
        from app.retrieval.corpus import checked_file

        figure = next(
            (entry for entry in get_service().retriever.corpus.figure_descriptions
             if entry.figure_label == f"Figure {image_id}"), None
        )
        if figure is None:
            raise HTTPException(404, "Figure not found in the verified corpus.")
        try:
            png = checked_file(settings.data_root, figure.crop_image_path, figure.crop_sha256)
        except (OSError, ValueError):
            raise HTTPException(404, "The verified figure crop is unavailable.") from None
        return Response(png, media_type="image/png", headers=PREVIEW_HEADERS)

    return instance


app = create_app()
