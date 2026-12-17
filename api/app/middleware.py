import logging
import re
import time
from uuid import uuid7

from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.errors import error_response
from app.logging_config import log_event, request_id_var, user_id_var

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 16 * 1024  # BR-7
WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# An IP counts as personal data, so it's only logged where it's needed to investigate
# abuse: when there's no verified user to name, or a client has hit a limit.
_STATUSES_LOGGING_CLIENT_IP = frozenset({401, 429})
_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")

# The API serves JSON only, so its pages may load nothing. The web app's policy
# lives in web/security-headers.json.
CONTENT_SECURITY_POLICY = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
# Swagger UI loads from a CDN with an inline bootstrap; /docs only exists when local.
_DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; frame-ancestors 'none'"
)
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class RequestContextMiddleware:
    """Outermost layer: request id, security headers, access log, generic 500."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        supplied = Headers(scope=scope).get("x-request-id", "")
        request_id = supplied if _REQUEST_ID.match(supplied) else str(uuid7())
        token = request_id_var.set(request_id)
        user_token = user_id_var.set(None)
        started = time.perf_counter()
        status = 500
        response_started = False

        async def send_with_headers(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                _apply_security_headers(headers, scope)
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception:
            logger.exception("unhandled_error")
            if response_started:  # Too late for a 500; dropping the connection is all
                raise  # that is left, and the client sees a truncated response.
            response = error_response(500, "internal_error", "Something went wrong")
            await response(scope, receive, send_with_headers)
        finally:
            log_event(
                logger,
                _request_log_level(status),
                "request",
                method=scope["method"],
                path=scope["path"],
                status=status,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
                **_client_ip_field(scope, status),
            )
            user_id_var.reset(user_token)
            request_id_var.reset(token)


def _request_log_level(status: int) -> int:
    if status >= 500:
        return logging.ERROR
    return logging.WARNING if status >= 400 else logging.INFO


def _client_ip_field(scope: Scope, status: int) -> dict[str, str]:
    client = scope.get("client")
    if client and status in _STATUSES_LOGGING_CLIENT_IP:
        return {"client_ip": client[0]}
    return {}


def _apply_security_headers(headers: MutableHeaders, scope: Scope) -> None:
    is_docs = scope["path"] in {"/docs", "/docs/oauth2-redirect"}
    headers["Content-Security-Policy"] = (
        _DOCS_CSP if is_docs else CONTENT_SECURITY_POLICY
    )
    for name, value in _SECURITY_HEADERS.items():
        headers[name] = value
    if scope["scheme"] == "https":
        headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"


class RequestGuardMiddleware:
    """Rejects non-JSON write bodies (415) and bodies over the size cap (413)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in WRITE_METHODS:
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        media_type = headers.get("content-type", "").split(";")[0].strip().lower()
        if _has_body(headers) and media_type != "application/json":
            response = error_response(
                415,
                "unsupported_media_type",
                "Request bodies must be application/json",
            )
            await response(scope, receive, send)
            return

        received = 0

        async def receive_capped() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > MAX_BODY_BYTES:
                raise HTTPException(413, "Request body is too large")
            return message

        await self.app(scope, receive_capped, send)


def _has_body(headers: Headers) -> bool:
    return headers.get("content-length", "0") != "0" or "transfer-encoding" in headers
