import logging
import uuid
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from app.security import limits


def failure(code, message, status, request_id):
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": request_id}},
        status,
        headers={"Cache-Control": "no-store", "X-Request-Id": request_id},
    )


def install(app):
    @app.middleware("http")
    async def protect(request: Request, call_next):
        rid = uuid.uuid4().hex
        request.state.rid = rid
        if not limits.allow(("ip", request.client.host), 240, 60):
            return failure("RATE_LIMIT", "Request limit reached", 429, rid)
        if request.method in {"PATCH", "POST", "PUT"}:
            data = bytearray()
            async for chunk in request.stream():
                if len(data) + len(chunk) > 1048576:
                    return failure("TOO_LARGE", "Request exceeds size limit", 413, rid)
                data.extend(chunk)
            request._body = bytes(data)
        try:
            response = await call_next(request)
        except Exception:
            logging.error("request_failed request_id=%s", rid)
            return failure("INTERNAL", "Service temporarily unavailable", 503, rid)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Request-Id": rid,
                "X-Content-Type-Options": "nosniff",
            }
        )
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return failure(
            "HTTP_" + str(exc.status_code),
            str(exc.detail),
            exc.status_code,
            request.state.rid,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return failure(
            "INVALID_INPUT",
            "Check the submitted fields and limits",
            422,
            request.state.rid,
        )
