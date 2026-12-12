from functools import lru_cache
from pathlib import Path
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str | None = None
    app_env: str = "development"
    api_v1_prefix: str = "/api"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    google_places_api_key: str | None = None
    google_places_timeout_seconds: float = 10.0
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gmail_client_id: str | None = None
    gmail_client_secret: str | None = None
    gmail_redirect_uri: str = "http://localhost:8000/api/gmail/oauth/callback"
    gmail_token_encryption_key: str | None = None
    gmail_frontend_url: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[1] / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def require_database_url(self) -> "Settings":
        if not self.database_url or not self.database_url.strip():
            if self.app_env.strip().casefold() == "production":
                raise ValueError(
                    "DATABASE_URL must be explicitly configured when APP_ENV=production."
                )
            raise ValueError(
                "DATABASE_URL is required. Set it in backend/.env or the process environment."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
