"""Runtime settings. Paths are relative to the repository working directory."""
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BGE_MODEL = "BAAI/bge-small-en-v1.5"
BGE_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    data_root: Path = Path("data")
    corpus_manifest: Path = Path("data/chunks/phase02/289bab1e0d429903/manifest.json")
    vector_index_path: Path = Path("data/indexes/phase03")
    vector_backend: Literal["auto", "faiss", "numpy"] = "numpy"
    embedding_model: str = BGE_MODEL
    embedding_revision: str = ""
    embedding_query_prefix: str | None = None
    embedding_cache: Path = Path("model_cache")
    embedding_batch_size: int = Field(default=16, ge=1, le=128)
    embedding_cpu_threads: int = Field(default=4, ge=1, le=32)
    semantic_candidates: int = Field(default=15, ge=1, le=100)
    lexical_candidates: int = Field(default=15, ge=1, le=100)
    retrieval_top_k: int = Field(default=6, ge=1, le=20)
    evidence_char_budget: int = Field(default=22000, ge=512, le=100000)
    max_question_chars: int = Field(default=1500, ge=64, le=8000)
    max_request_bytes: int = Field(default=16384, ge=1024, le=131072)

    llm_provider: Literal["gemini"] = "gemini"
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    llm_temperature: float = Field(default=0.0, ge=0, le=0.3)
    llm_timeout_seconds: float = Field(default=20, gt=0, le=120)
    llm_max_retries: int = Field(default=1, ge=0, le=3)
    llm_max_output_tokens: int = Field(default=1200, ge=128, le=8192)

    @property
    def model_revision(self) -> str:
        if self.embedding_revision:
            return self.embedding_revision
        if self.embedding_model == BGE_MODEL:
            return BGE_REVISION
        raise ValueError("Set EMBEDDING_REVISION to an immutable commit for a custom model.")

    @property
    def query_prefix(self) -> str:
        if self.embedding_query_prefix is not None:
            return self.embedding_query_prefix
        return BGE_QUERY_PREFIX if self.embedding_model == BGE_MODEL else ""
