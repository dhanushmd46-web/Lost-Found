from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

import app.models  # noqa: F401  # Ensure all ORM models are registered before create_all
from app.core.config import get_settings
from app.database import Base, engine, ensure_schema_columns
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router
from app.routers.claims import router as claims_router
from app.routers.found_items import router as found_items_router
from app.routers.locations import router as locations_router
from app.routers.lost_items import router as lost_items_router
from app.routers.matches import router as matches_router
from app.routers.notifications import router as notifications_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns(engine)
    if settings.AI_ENABLE_MODEL:
        from app.services.matching_service import warm_up_model_in_background

        warm_up_model_in_background()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "REST API for AI Lost Item Finder: intelligent matching between lost and found "
            "item reports using Sentence Transformers, cosine similarity, RBAC, and ownership verification."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"detail": "Validation error", "errors": exc.errors()},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(_request: Request, _exc: SQLAlchemyError):
        return JSONResponse(
            status_code=500,
            content={"detail": "A database error occurred. Please try again later."},
        )

    app.include_router(auth_router)
    app.include_router(lost_items_router)
    app.include_router(found_items_router)
    app.include_router(locations_router)
    app.include_router(matches_router)
    app.include_router(notifications_router)
    app.include_router(claims_router)
    app.include_router(admin_router)

    @app.get("/api/health", tags=["System"])
    def health_check():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "app": settings.APP_NAME, "database": "connected"}

    return app


app = create_app()
