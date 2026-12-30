from functools import lru_cache
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = "development"
    web_origin: str = "http://localhost:3000"
    database_url: str = "postgresql+psycopg://bookesh:bookesh_dev_only@localhost:5432/bookesh"
    session_secret: str = "development-only-change-me"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str | None = None
    smtp_starttls: bool = True

    @field_validator("app_env")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        return value.strip().lower()

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.web_origin.split(",") if x.strip()]

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.app_env == "production":
            if self.session_secret == "development-only-change-me" or len(self.session_secret) < 32:
                raise ValueError("SESSION_SECRET must be a unique random value of at least 32 characters")
            if any(origin.startswith("http://") for origin in self.allowed_origins):
                raise ValueError("Production WEB_ORIGIN values must use HTTPS")
        return self

@lru_cache
def get_settings() -> Settings:
    return Settings()
