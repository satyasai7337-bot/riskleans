from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://risk:risk@localhost:5432/riskmanager"

    llm_provider: str = "mock"  # "mock" | "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_embedding_model: str = "text-embedding-004"

    embedding_dim: int = 768

    investigation_threshold: int = 40
    verify_threshold: int = 40
    hold_threshold: int = 75

    # Merchant risk-tier feedback loop: recompute dispute_rate/risk_tier from
    # confirmed human review outcomes once a merchant has enough reviewed
    # transactions to be statistically meaningful (avoids one reject on a new
    # merchant swinging its tier).
    merchant_min_reviews_for_recompute: int = 3
    merchant_high_risk_dispute_rate: float = 0.15
    merchant_elevated_dispute_rate: float = 0.07

    cors_origins: str = "http://localhost:3000"

    # Shared bearer token required on POST /transactions/{id}/review. Empty
    # string disables enforcement (local/dev convenience) -- set it to require
    # reviewer credentials. A real deployment would swap this for per-reviewer
    # JWT/SSO; a shared token is the honest minimum for a browser client that
    # can't hold a real secret (anything shipped to the browser is public).
    review_api_token: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
