"""Typed API error models and FastAPI exception handlers."""

from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from pymongo.errors import PyMongoError

from app.core.logging import get_logger

logger = get_logger(__name__)


class ErrorResponse(BaseModel):
    """Consistent error envelope returned by all API endpoints."""

    code: str
    message: str
    details: Optional[Any] = None


class AppError(Exception):
    """Domain error mapped cleanly to HTTP responses without leaking internals."""

    def __init__(self, status_code: int, code: str, message: str, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


def register_exception_handlers(app: FastAPI) -> None:
    """Attach safe exception handlers to the FastAPI application."""

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(code=exc.code, message=exc.message, details=exc.details).model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(code=f"HTTP_{exc.status_code}", message=str(exc.detail)).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="VALIDATION_ERROR",
                message="Request payload failed validation.",
                details=[{"loc": err.get("loc"), "msg": err.get("msg")} for err in exc.errors()],
            ).model_dump(),
        )

    @app.exception_handler(PyMongoError)
    async def pymongo_error_handler(_: Request, exc: PyMongoError) -> JSONResponse:
        logger.error("Database operation failed", extra={"extra_data": {"error": str(exc)}})
        return JSONResponse(
            status_code=503,
            content=ErrorResponse(
                code="DATABASE_UNAVAILABLE",
                message="Database service is currently unavailable. Please try again shortly.",
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                code="INTERNAL_ERROR",
                message="An unexpected error occurred while processing the request.",
            ).model_dump(),
        )
