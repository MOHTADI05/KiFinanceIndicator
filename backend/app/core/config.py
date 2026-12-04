"""App settings from environment."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_secret_key: str = "change-me"
    cors_origins: str = "http://localhost:3000"
    api_public_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"

    database_url: str = "postgresql+psycopg://chartdetector:chartdetector@localhost:5432/chartdetector"
    redis_url: str = "redis://localhost:6379/0"

    supabase_url: str = ""
    supabase_jwt_secret: str = ""
    supabase_anon_key: str = ""
    dev_auth_bypass: bool = True
    dev_user_id: str = "00000000-0000-4000-8000-000000000001"

    openai_api_key: str = ""
    openai_vision_model: str = "gpt-4o-mini"
    openai_monthly_spend_cap_usd: float = 15.0

    kronos_model: str = "mini"
    kronos_lookback: int = 256
    kronos_n_paths: int = 10
    kronos_device: str = "cpu"
    kronos_experimental: bool = True

    upload_max_bytes: int = 5_242_880
    image_retention_days: int = 7

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
