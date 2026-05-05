"""FastAPI application entrypoint with lifespan and exception handlers."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlmodel import select

from app.core.config import settings
from app.core.database import init_db, close_db, get_session
from app.core.exceptions import AppError, NotFoundError, ValidationError
from app.core.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    """Application lifespan: startup and shutdown."""
    logger.info("application_startup", version=settings.APP_VERSION)
    await init_db()
    yield
    await close_db()
    logger.info("application_shutdown")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# Exception handlers
@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle validation errors with 422 status."""
    logger.warning(
        "validation_error",
        path=str(request.url),
        error_code=exc.error_code,
        field=exc.field_name,
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "message": exc.message,
            "error_code": exc.error_code,
            "field": exc.field_name,
        },
    )


@app.exception_handler(NotFoundError)
async def not_found_exception_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    """Handle not found errors with 404 status."""
    logger.info("resource_not_found", path=str(request.url), details=exc.details)
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "not_found",
            "message": exc.message,
            "error_code": exc.error_code,
        },
    )


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Handle generic application errors with 400 status."""
    logger.error("app_error", path=str(request.url), error_code=exc.error_code, details=exc.details)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "application_error",
            "message": exc.message,
            "error_code": exc.error_code,
        },
    )


# Health endpoints
@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Basic liveness check."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["Health"])
async def health_ready() -> dict[str, Any]:
    """Readiness check with database connectivity."""
    try:
        async with get_session() as session:
            await session.execute(select(1))
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "degraded", "database": "error", "error": str(e)},
        )


# Import and include routers
from app.api.routes import datasets, runs, data

app.include_router(datasets.router)
app.include_router(runs.router)
app.include_router(data.router)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "message": "Financial Market Data Cleaner ETL",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }