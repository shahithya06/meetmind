from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MeetMind API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    database_url: str | None = None
    openai_api_key: SecretStr | None = None
    openai_analysis_model: str = "gpt-4o-mini"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    upload_max_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    chunk_max_characters: int = Field(default=1800, gt=0)
    chunk_overlap_characters: int = Field(default=200, ge=0)
    embedding_batch_size: int = Field(default=64, gt=0)
    faiss_index_path: str = "./data/meetmind.faiss"

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
