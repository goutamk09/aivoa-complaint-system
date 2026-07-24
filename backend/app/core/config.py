from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Single source of truth for configuration, loaded from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"

    database_url: str

    groq_api_key: str = ""
    # Default matches .env — see .env.example's comment: gemma2-9b-it (the assignment's
    # named model) has been decommissioned by Groq; llama-3.3-70b-versatile is the
    # assignment's own listed alternative.
    groq_model: str = "llama-3.3-70b-versatile"

    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached so Settings() — which reads disk/env — runs once per process, not per request."""
    return Settings()
