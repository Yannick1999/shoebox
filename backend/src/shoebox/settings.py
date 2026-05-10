"""Application settings loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SHOEBOX_",
        extra="ignore",
    )

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    log_level: str = "INFO"

    ocr_lang: str = "fra+eng"
    ocr_min_confidence: int = 60

    upload_max_bytes: int = 25 * 1024 * 1024
    demo_data_dir: str = "../data/demo"


@lru_cache
def get_settings() -> Settings:
    return Settings()
