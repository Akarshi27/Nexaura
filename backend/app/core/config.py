"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_INSECURE_JWT_SECRETS = {
    "",
    "dev-only-change-before-use",
    "CHANGE_ME_GENERATE_STRONG_RANDOM_SECRET",
}
PLACEHOLDER_MONGO_URIS = {
    "",
    "your_mongodb_atlas_connection_string",
}


class Settings(BaseSettings):
    """Central configuration for the NEXAURA backend."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "NEXAURA Enterprise IT Support Copilot"
    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    allow_demo_login_hints: bool = True
    seed_demo_users: Optional[bool] = None
    seed_sample_kb: bool = True
    enable_gridfs_backup: bool = True

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "nexaura_copilot"

    jwt_secret_key: str = "dev-only-change-before-use"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 480

    llm_provider: str = "gemini"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_models: str = (
        "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.7-flash,"
        "gemini-3.6-flash,gemini-4-hydrogen,gemini-3-flash-preview,"
        "gemini-3.5-flash,gemini-2.5-flash-lite"
    )
    gemini_embedding_model: str = "gemini-embedding-2"
    language_detection_mode: str = "llm_first"  # "llm_first" or "heuristic_only"
    llm_timeout_seconds: int = Field(default=30, ge=1, le=120)
    llm_max_retries: int = Field(default=1, ge=0, le=3)

    grok_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    gemini_api_key: str = ""

    chroma_persist_dir: str = "./backend/data/chroma_db"
    upload_storage_dir: str = "./backend/data/uploads"
    embedding_provider: str = "local_deterministic"
    embedding_model: str = "gemini-embedding-2"
    embedding_dimensions: int = Field(default=768, ge=128, le=3072)
    rag_chunk_size: int = Field(default=700, ge=150, le=4000)
    rag_chunk_overlap: int = Field(default=120, ge=0, le=1000)
    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_candidate_k: int = Field(default=20, ge=5, le=50)
    rag_min_relevance_score: float = Field(default=0.22, ge=0.0, le=1.0)
    max_upload_size_mb: int = Field(default=10, ge=1, le=50)
    allowed_upload_extensions: str = ".pdf,.docx,.txt,.md"

    graph_max_steps: int = Field(default=12, ge=3, le=30)
    tool_timeout_seconds: int = Field(default=5, ge=1, le=30)
    approval_ttl_minutes: int = Field(default=15, ge=1, le=120)
    max_chat_message_chars: int = Field(default=4000, ge=200, le=20000)
    chat_rate_limit_per_minute: int = Field(default=30, ge=1, le=1000)
    login_rate_limit_per_minute: int = Field(default=20, ge=1, le=1000)

    # SLA targets (minutes)
    sla_p1_response_minutes: int = Field(default=15, ge=1)
    sla_p1_resolution_minutes: int = Field(default=240, ge=5)
    sla_p2_response_minutes: int = Field(default=60, ge=1)
    sla_p2_resolution_minutes: int = Field(default=480, ge=5)
    sla_p3_response_minutes: int = Field(default=240, ge=5)
    sla_p3_resolution_minutes: int = Field(default=4320, ge=5)
    sla_p4_response_minutes: int = Field(default=1440, ge=5)
    sla_p4_resolution_minutes: int = Field(default=7200, ge=5)

    # Optional SMTP email notifications
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True

    # Startup super admin provisioning (must come from env vars; empty in source code)
    super_admin_email: str = ""
    super_admin_password: str = ""
    super_admin_id: str = ""

    # Demo credentials & personal ID numbers (must come from env vars; empty in source code)
    dev_demo_reveal_pin: str = ""
    demo_emp_alex_password: str = ""
    demo_emp_maya_password: str = ""
    demo_eng_jordan_password: str = ""
    demo_adm_sam_password: str = ""
    demo_sa_password: str = ""
    demo_emp_alex_id: str = ""
    demo_emp_maya_id: str = ""
    demo_eng_jordan_id: str = ""
    demo_adm_sam_id: str = ""
    demo_sa_id: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env.lower().strip() == "production"

    @property
    def should_seed_demo_users(self) -> bool:
        if self.seed_demo_users is not None:
            return self.seed_demo_users
        return not self.is_production

    @property
    def demo_hints_enabled(self) -> bool:
        return self.allow_demo_login_hints and bool(self.dev_demo_reveal_pin.strip())

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def gemini_fallback_model_list(self) -> List[str]:
        seen = set()
        out: List[str] = []
        for item in self.gemini_fallback_models.split(","):
            m = item.strip()
            if m and m not in seen:
                seen.add(m)
                out.append(m)
        return out

    def validate_production_settings(self) -> None:
        """Fail fast if unsafe placeholder or local-only defaults are used in production."""
        if not self.is_production:
            return

        secret = self.jwt_secret_key.strip()
        if secret in DEFAULT_INSECURE_JWT_SECRETS or len(secret) < 16:
            raise RuntimeError(
                "JWT_SECRET_KEY must be configured with a strong random secret (>= 16 characters) in production."
            )

        uri = self.mongodb_uri.strip()
        lowered_uri = uri.lower()
        if uri in PLACEHOLDER_MONGO_URIS or "localhost" in lowered_uri or "127.0.0.1" in lowered_uri:
            raise RuntimeError(
                "MONGODB_URI must be set to a valid MongoDB Atlas (non-localhost) connection string in production."
            )

    @property
    def allowed_extensions_list(self) -> List[str]:
        return [ext.strip().lower() for ext in self.allowed_upload_extensions.split(",") if ext.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def resolved_chroma_path(self) -> Path:
        path = Path(self.chroma_persist_dir)
        return path if path.is_absolute() else (ROOT_DIR / path).resolve()

    @property
    def resolved_upload_path(self) -> Path:
        path = Path(self.upload_storage_dir)
        return path if path.is_absolute() else (ROOT_DIR / path).resolve()

    @property
    def sample_kb_path(self) -> Path:
        return (ROOT_DIR / "Enterprise_IT_Copilot_Documentation" / "sample_knowledge_base").resolve()

    def resolve_embedding_config(self) -> tuple[str, str, int, str]:
        """Return (provider, model, dimensions, api_key) for embeddings."""
        provider = self.embedding_provider.lower().strip()
        if provider == "auto":
            if self.gemini_api_key or (self.llm_api_key and self.llm_api_key.startswith("AIza")):
                provider = "gemini"
            else:
                provider = "local_deterministic"

        if provider == "gemini":
            key = self.gemini_api_key or self.llm_api_key
            model = self.embedding_model or self.gemini_embedding_model or "gemini-embedding-2"
            if key:
                return ("gemini", model, self.embedding_dimensions, key)
            return ("local_deterministic", "deterministic-384", 384, "")

        if provider == "sentence_transformers":
            return ("sentence_transformers", self.embedding_model, 384, "")

        return ("local_deterministic", "deterministic-384", 384, "")

    def resolve_llm_config(self) -> tuple[str, str, str, str]:
        """Return (provider, api_key, model, base_url)."""
        provider = self.llm_provider.lower().strip()
        if provider == "auto":
            if self.gemini_api_key:
                provider = "gemini"
            elif self.groq_api_key:
                provider = "groq"
            elif self.grok_api_key:
                provider = "grok"
            elif self.openai_api_key:
                provider = "openai"
            elif self.llm_api_key:
                if self.llm_api_key.startswith("AIza"):
                    provider = "gemini"
                elif self.llm_api_key.startswith("gsk_"):
                    provider = "groq"
                elif self.llm_api_key.startswith("xai-"):
                    provider = "grok"
                else:
                    provider = "openai"
            else:
                return ("deterministic", "", "deterministic-fallback", "")

        if provider == "gemini":
            key = self.gemini_api_key or self.llm_api_key
            model = self.llm_model or self.gemini_model or "gemini-3.8-flash"
            base = self.llm_base_url or "https://generativelanguage.googleapis.com/v1beta"
            return ("gemini", key, model, base) if key else ("deterministic", "", "deterministic-fallback", "")

        if provider == "groq":
            key = self.llm_api_key or self.groq_api_key
            model = self.llm_model or "openai/gpt-oss-20b"
            base = self.llm_base_url or "https://api.groq.com/openai/v1"
            return ("groq", key, model, base) if key else ("deterministic", "", "deterministic-fallback", "")

        if provider == "grok":
            key = self.llm_api_key or self.grok_api_key
            model = self.llm_model or "grok-2-latest"
            base = self.llm_base_url or "https://api.x.ai/v1"
            return ("grok", key, model, base) if key else ("deterministic", "", "deterministic-fallback", "")

        if provider == "openai":
            key = self.llm_api_key or self.openai_api_key
            model = self.llm_model or "gpt-4o-mini"
            base = self.llm_base_url or "https://api.openai.com/v1"
            return ("openai", key, model, base) if key else ("deterministic", "", "deterministic-fallback", "")

        return ("deterministic", "", "deterministic-fallback", "")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
