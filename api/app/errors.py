import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException

from app.logging_config import log_event, request_id_var, sanitize
from app.rate_limit import limiter, retry_after_seconds

logger = logging.getLogger(__name__)

_HTTP_CODES = {
    404: "not_found",
    405: "method_not_allowed",
    413: "payload_too_large",
    415: "unsupported_media_type",
}


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.code
        self.headers = headers


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class GenerationFailedError(AppError):
    status_code = 502
    code = "generation_failed"


class GenerationUnavailableError(AppError):
    status_code = 503
    code = "generation_unavailable"


class GenerationRateLimitedError(AppError):
    status_code = 503
    code = "generation_rate_limited"


def error_response(
    status_code: int,
    code: str,
    message: str,
    *,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": request_id_var.get(),
    }
    if details:
        error["details"] = details
    return JSONResponse({"error": error}, status_code=status_code, headers=headers)


def _is_unknown_corpus(error: dict[str, Any]) -> bool:
    return "corpora" in error["loc"] or "corpus" in error["loc"]


def register_error_handlers(app: FastAPI) -> None:
    """Map every expected failure to the error envelope.

    Anything unexpected reaches RequestContextMiddleware, which logs it and returns
    a generic 500 with the request id.
    """

    @app.exception_handler(AppError)
    async def on_app_error(request: Request, exc: AppError) -> JSONResponse:
        log_event(
            logger,
            logging.WARNING,
            "app_error",
            code=exc.code,
            status=exc.status_code,
            path=request.url.path,
        )
        return error_response(
            exc.status_code, exc.code, exc.message, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Only locations and messages: rejected input is never echoed or logged.
        errors = [
            {"loc": [str(part) for part in error["loc"]], "msg": error["msg"]}
            for error in exc.errors()
        ]
        code = (
            "unknown_corpus"
            if any(_is_unknown_corpus(error) for error in errors)
            else "validation_error"
        )
        log_event(
            logger,
            logging.INFO,
            "validation_error",
            code=code,
            path=request.url.path,
            fields=[".".join(error["loc"]) for error in errors],
        )
        return error_response(422, code, "Invalid request", details={"errors": errors})

    @app.exception_handler(HTTPException)
    async def on_http_error(_request: Request, exc: HTTPException) -> JSONResponse:
        return error_response(
            exc.status_code,
            _HTTP_CODES.get(exc.status_code, f"http_{exc.status_code}"),
            sanitize(str(exc.detail)),
            headers=dict(exc.headers) if exc.headers else None,
        )

    @app.exception_handler(RateLimitExceeded)
    async def on_rate_limited(
        request: Request, _exc: RateLimitExceeded
    ) -> JSONResponse:
        retry_after = retry_after_seconds(request, limiter)
        log_event(logger, logging.WARNING, "rate_limited", path=request.url.path)
        return error_response(
            429,
            "rate_limited",
            "Too many requests",
            details={"retry_after": retry_after},
            headers={"Retry-After": str(retry_after)},
        )
