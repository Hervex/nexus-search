"""Application configuration using Pydantic Settings."""

import secrets
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    DATABASE_URL: str = "sqlite:///./nexus.db"
    SECRET_KEY: str = secrets.token_hex(32)
    OPENAI_API_KEY: str = ""
    OLLAMA_URL: str = "http://localhost:11434"
    AI_PROVIDER: str = "ollama"
    FREE_TIER_LIMIT: int = 100
    PRO_TIER_LIMIT: int = 10000
    CORS_ORIGINS: str = "*"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
