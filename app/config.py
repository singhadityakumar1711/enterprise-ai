# Typed app settings loaded from env vars / .env (env vars win over .env, .env wins over defaults).

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


# Each field maps to an env var of the same name and is validated when Settings is first loaded.
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_env: Literal["dev", "prod"] = "dev"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Postgres: no password default, so the app fails fast without one; SecretStr masks it.
    postgres_user: str = "assistant"
    postgres_password: SecretStr
    postgres_db: str = "assistant"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # LLM: LiteLLM picks the provider from the model prefix (gemini/..., ollama/...).
    llm_model: str = "gemini/gemini-3.8-flash"
    gemini_api_key: SecretStr | None = None
    ollama_api_base: str = "http://ollama:11434"

    # Plain @property, not @computed_field, so the password never appears in repr()/model_dump().
    @property
    def database_url(self) -> str:
        pw = self.postgres_password.get_secret_value()
        return (
            f"postgresql+psycopg://{self.postgres_user}:{pw}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


# Cached singleton: .env is read once; FastAPI injects it via Depends(get_settings).
@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
