from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = "development"
    web_origin: str = "http://localhost:3000"

settings = Settings()
app = FastAPI(title="BOOKESH API", version="0.1.0", docs_url="/docs" if settings.app_env != "production" else None, redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=[settings.web_origin], allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type", "Authorization", "X-Request-ID"])

@app.get("/health/live", tags=["health"])
def live():
    return {"status": "ok"}

@app.get("/health/ready", tags=["health"])
def ready():
    return {"status": "ready", "database": "not_checked"}
