"""Application settings loaded from environment variables (.env).

Every credential-bearing collector is disabled by default and stays disabled
until its credentials are present, so the stack starts and runs with no keys.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "Global Conflict Intelligence Globe"

    database_url: str = "postgresql+psycopg://gcig:gcig@localhost:5432/gcig"
    redis_url: str = "redis://redis:6379/0"

    jwt_secret: str = "dev_only_insecure_secret_change_me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120

    cors_origins: str = "http://localhost:3000,http://localhost:3001"

    # --- Safety controls ---
    publication_delay_minutes: int = 60
    sensitive_coarsen_radius_m: int = 5000
    restricted_coarsen_radius_m: int = 25000
    public_event_min_confidence: int = 0
    auto_publish_enabled: bool = False

    # --- Rate limiting (public endpoints) ---
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    # Login is limited far more aggressively than read endpoints.
    login_rate_limit_requests: int = 10
    login_rate_limit_window_seconds: int = 300

    # --- Query guards ---
    max_page_size: int = 200
    max_export_rows: int = 10000

    log_level: str = "INFO"

    collector_rss_enabled: bool = True
    collector_gdelt_enabled: bool = True
    collector_synthetic_enabled: bool = True
    collector_telegram_enabled: bool = False
    collector_bluesky_enabled: bool = False
    collector_mastodon_enabled: bool = False
    collector_youtube_enabled: bool = False
    collector_acled_enabled: bool = False
    collector_nasa_firms_enabled: bool = False
    collector_aviation_enabled: bool = False
    collector_ais_enabled: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in ("production", "prod")


@lru_cache
def get_settings() -> Settings:
    return Settings()
