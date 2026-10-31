"""Application configuration using pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """BhuPolicy AI backend settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://bhupolicy:bhupolicy@localhost:5432/bhupolicy"

    # JWT
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # Application
    APP_ENV: str = "development"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    # LLM / Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "qwen3:4b"
    EMBEDDING_MODEL: str = "nomic-embed-text"

    # Reranker
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    ENABLE_RERANKER: bool = True

    # External LLM toggle
    ENABLE_EXTERNAL_LLM: bool = False

    # Data.gov API
    DATA_GOV_API_KEY: str = ""

    # Upload
    UPLOAD_DIR: str = "storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 100
    MAX_ANALYSIS_ROWS: int = 100000
    MAX_CONCURRENT_INGESTIONS: int = 3

    # Chunking
    CHUNK_SIZE_TOKENS: int = 600
    CHUNK_OVERLAP_TOKENS: int = 100

    # Retrieval
    RRF_K: int = 60
    RERANKER_TOP_K: int = 10
    RETRIEVAL_TOP_K: int = 20

    # Embedding
    EMBEDDING_DIMENSION: int = 768

    @property
    def sync_database_url(self) -> str:
        """Return a synchronous database URL (for Alembic)."""
        return self.DATABASE_URL.replace("+asyncpg", "+psycopg2")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
