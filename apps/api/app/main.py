from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.config import get_settings
from app.database import engine
from app.routers.auth import router as auth_router\nfrom app.routers.admin_users import router as admin_users_router
from app.routers.catalog import router as catalog_router
from app.routers.question_bank import router as question_bank_router
from app.routers.test_management import router as test_management_router
from app.routers.cbt import router as cbt_router

settings = get_settings()

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    engine.dispose()

app = FastAPI(title="BOOKESH API", version="0.5.0",
              docs_url="/docs" if settings.app_env != "production" else None,
              redoc_url=None, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "Authorization", "X-Request-ID", "Idempotency-Key"])
app.include_router(auth_router)\napp.include_router(admin_users_router)
app.include_router(catalog_router)
app.include_router(question_bank_router)
app.include_router(test_management_router)
app.include_router(cbt_router)

@app.get("/health/live", tags=["health"])
def live():
    return {"status": "ok"}

@app.get("/health/ready", tags=["health"])
def ready():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database is not ready")
    return {"status": "ready", "database": "ok"}
