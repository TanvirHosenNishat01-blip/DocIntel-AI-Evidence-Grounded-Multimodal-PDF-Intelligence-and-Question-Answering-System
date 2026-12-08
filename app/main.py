"""FastAPI liveness, readiness and evidence-grounded question answering."""
import logging
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ConfigDict, Field

from app.config import Settings
from app.schemas import AskResponse, StrictModel

LOG = logging.getLogger(__name__)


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
    instance = FastAPI(title="DocIntel AI", version="0.3.0")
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
    async def invalid_request(_request: Request, error: RequestValidationError):
        # Avoid echoing arbitrary request bodies, secrets, or parser details.
        if any(item["type"] == "json_invalid" for item in error.errors()):
            return JSONResponse({"detail": "Malformed JSON request."}, 400)
        return JSONResponse({"detail": "Provide a nonempty string question and no additional fields."}, 422)

    @instance.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "project": "DocIntel AI"}

    @instance.get("/ready")
    def ready():
        engine = get_service()
        return {
            "status": "ready",
            "vector_backend": engine.retriever.store.manifest["backend"],
            "provider": "configured" if engine.provider else "unconfigured",
        }

    @instance.post("/ask", response_model=AskResponse)
    def ask(body: AskRequest) -> AskResponse:
        if len(body.question) > settings.max_question_chars:
            raise HTTPException(413, "Question exceeds the configured character limit.")
        engine = get_service()
        from app.reasoning.grounding import GroundingError
        from app.reasoning.llm_provider import ProviderFailure
        from app.retrieval.embeddings import InputTooLong

        try:
            return engine.ask(body.question)
        except InputTooLong:
            raise HTTPException(413, "Question exceeds the embedding model's input limit.") from None
        except GroundingError:
            LOG.warning("Rejected an unverifiable provider response.")
            raise HTTPException(502, "The provider response failed evidence validation.") from None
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
            raise HTTPException(status, detail) from None
        except Exception as exc:
            LOG.error("Question processing failed (%s).", type(exc).__name__)
            raise HTTPException(500, "The question could not be processed.") from None

    return instance


app = create_app()
