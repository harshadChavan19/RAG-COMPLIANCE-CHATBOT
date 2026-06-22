"""Application settings loaded from environment and .env file."""

from __future__ import annotations

from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root: phase_0_foundation/config/settings.py → parents[2]
_REPO_ROOT = Path(__file__).resolve().parents[2]


class LLMProvider(str, Enum):
    """Supported LLM backends (both offer free-tier API access)."""

    GEMINI = "gemini"
    GROK = "grok"


class EmbeddingProvider(str, Enum):
    """Embedding backends — local is default to avoid API costs."""

    LOCAL = "local"
    GEMINI = "gemini"


class VectorStoreType(str, Enum):
    CHROMA = "chroma"


class Settings(BaseSettings):
    """
    Central configuration for all phases.

    Why pydantic-settings?
    - Validates types at startup (fail fast before a chat request hits production).
    - Alternative: raw os.environ reads — simpler but error-prone and untyped.
    """

    model_config = SettingsConfigDict(
        env_file=str(_REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "rag-compliance-chatbot"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    repo_root: Path = Field(default=_REPO_ROOT)

    # --- Tenant ---
    default_tenant_id: str = "demo_supply_co"
    tenants_dir: Path = Field(default=_REPO_ROOT / "phase_0_foundation" / "config" / "tenants")

    # --- LLM (Gemini or Grok — free-tier API keys) ---
    llm_provider: LLMProvider = LLMProvider.GEMINI
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.0-flash"
    grok_api_key: SecretStr | None = None
    grok_model: str = "grok-2-1212"
    grok_base_url: str = "https://api.x.ai/v1"
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = 2048

    # --- Embeddings (local sentence-transformers = zero API cost) ---
    embedding_provider: EmbeddingProvider = EmbeddingProvider.LOCAL
    local_embedding_model: str = "all-MiniLM-L6-v2"
    gemini_embedding_model: str = "models/text-embedding-004"

    # --- Vector store (Chroma embedded — free, local, no server) ---
    vector_store_type: VectorStoreType = VectorStoreType.CHROMA
    chroma_persist_dir: Path = Field(default=_REPO_ROOT / "data" / "chroma")
    chroma_collection_prefix: str = "compliance_"

    # --- Data paths ---
    data_dir: Path = Field(default=_REPO_ROOT / "data")
    raw_data_dir: Path = Field(default=_REPO_ROOT / "data" / "raw")
    processed_data_dir: Path = Field(default=_REPO_ROOT / "data" / "processed")
    manifests_dir: Path = Field(default=_REPO_ROOT / "data" / "manifests")
    audit_log_dir: Path = Field(default=_REPO_ROOT / "data" / "manifests" / "audit")

    # --- Retrieval defaults ---
    retrieval_top_k: int = 20
    rerank_top_n: int = 5
    chunk_size: int = 512
    chunk_overlap: int = 64

    # --- Guardrails ---
    input_max_query_length: int = 2000
    block_prompt_injection: bool = True
    pii_detection_enabled: bool = True

    # --- Telemetry ---
    telemetry_enabled: bool = True
    audit_log_enabled: bool = True

    def ensure_data_dirs(self) -> None:
        """Create runtime directories if missing."""
        for path in (
            self.data_dir,
            self.raw_data_dir,
            self.processed_data_dir,
            self.manifests_dir,
            self.audit_log_dir,
            self.chroma_persist_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def chroma_collection_name(self, tenant_id: str) -> str:
        return f"{self.chroma_collection_prefix}{tenant_id}"

    def tenant_raw_dir(self, tenant_id: str) -> Path:
        return self.raw_data_dir / tenant_id

    def tenant_processed_dir(self, tenant_id: str) -> Path:
        return self.processed_data_dir / tenant_id


@lru_cache
def get_settings() -> Settings:
    """Singleton settings — cached so config is read once per process."""
    settings = Settings()
    settings.ensure_data_dirs()
    return settings
