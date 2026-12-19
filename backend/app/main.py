"""FastAPI application entry point for SplitMate."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.database import check_db_connection, engine, get_db
from app.routers import auth, dashboard, expenses, groups, settlements
from app.schemas import ErrorDetail, ErrorResponse, HealthResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    engine.dispose()


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        success=False,
        error=ErrorDetail(code=code, message=message, details=details),
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def create_application() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    import os
    os.makedirs("uploads", exist_ok=True)
    application.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "HTTP error"
        details = None if isinstance(exc.detail, str) else exc.detail
        return _error_response(
            status_code=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            message=message,
            details=details,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        validation_status = getattr(
            status,
            "HTTP_422_UNPROCESSABLE_CONTENT",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
        return _error_response(
            status_code=validation_status,
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details=exc.errors(),
        )

    @application.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_exception(
        _: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        logger.exception("Database error", exc_info=exc)
        return _error_response(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="DATABASE_ERROR",
            message="Database operation failed",
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_exception(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception", exc_info=exc)
        return _error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred",
        )

    api_v1 = APIRouter(prefix=settings.api_v1_prefix)

    @api_v1.get("/health", response_model=HealthResponse, tags=["Health"])
    def health_check(db: Session = Depends(get_db)) -> HealthResponse:
        db_ok = check_db_connection(db)
        return HealthResponse(
            status="ok" if db_ok else "degraded",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.app_env,
            database="connected" if db_ok else "unavailable",
        )

    api_v1.include_router(auth.router)
    api_v1.include_router(groups.router)
    api_v1.include_router(expenses.router)
    api_v1.include_router(settlements.router)
    api_v1.include_router(dashboard.router)

    application.include_router(api_v1)

    static_dir = Path(__file__).resolve().parent.parent / "static"
    if static_dir.is_dir():
        assets_dir = static_dir / "assets"
        if assets_dir.is_dir():
            application.mount(
                "/assets", StaticFiles(directory=str(assets_dir)), name="assets"
            )

        @application.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str) -> FileResponse:
            if full_path.startswith(("api/", "uploads/", "docs", "redoc", "openapi.json")):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Not Found"
                )
            candidate = (static_dir / full_path).resolve()
            if full_path and candidate.is_file() and static_dir in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(static_dir / "index.html")

    return application


app = create_application()
