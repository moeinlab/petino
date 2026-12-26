import os
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


Environment = Literal["development", "testing", "production"]


# APP_ENV must be provided by the process before Settings is initialized.
# It selects the local env file; production reads only real environment variables.
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
if APP_ENV not in {"development", "testing", "production"}:
    raise RuntimeError(
        "Invalid APP_ENV. Expected one of: development, testing, production."
    )

ENV_FILES = {
    "development": ".env.development",
    "testing": ".env.testing",
    "production": None,
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILES[APP_ENV],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Environment = APP_ENV
    database_url: str = Field(min_length=1)
    secret_key: SecretStr
    access_token_expire_minutes: int = Field(default=30, gt=0)
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    sql_echo: bool = False
    test_database_url: str | None = None
    cors_origins: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

        if not origins and self.app_env == "development":
            return ["http://localhost:8000"]

        return origins



settings = Settings(app_env=APP_ENV)

if settings.app_env == "testing":
    if not settings.test_database_url:
        raise RuntimeError(
            "TEST_DATABASE_URL must be configured when APP_ENV=testing."
        )
    if settings.database_url != settings.test_database_url:
        raise RuntimeError(
            "When APP_ENV=testing, DATABASE_URL and TEST_DATABASE_URL must point "
            "to the same dedicated test database."
        )

if settings.app_env == "production" and settings.debug:
    raise RuntimeError("DEBUG must be false in the production environment.")

if settings.app_env == "production":
    if not settings.cors_origins_list:
        raise RuntimeError(
            "CORS_ORIGINS must be configured in production."
        )

    if "*" in settings.cors_origins_list:
        raise RuntimeError(
            "Wildcard CORS origins are not allowed in production."
        )