"""Application configuration management."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Configuration
    anthropic_api_key: str

    # HubSpot Configuration
    hubspot_access_token: str = ""
    hubspot_mock_mode: bool = True
    hubspot_api_base: str = "https://api.hubapi.com"

    # Application Configuration
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    environment: Literal["development", "staging", "production"] = "development"

    # RAG Configuration
    embeddings_model: str = "all-MiniLM-L6-v2"
    vector_db_path: str = "./data/vector_store"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000


settings = Settings()
