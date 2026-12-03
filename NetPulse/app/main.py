import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
import structlog

from app.db.database import create_tables
from app.logging_config import configure_logging, safe_stacktrace
from app.routes.devices import router as devices_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)

configure_logging()
logger = structlog.get_logger(__name__)
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="NetPulse Device Monitoring API", lifespan=lifespan)
app.include_router(devices_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = (
        supplied_id
        if _SAFE_REQUEST_ID.fullmatch(supplied_id)
        else uuid.uuid4().hex
    )
    structlog.contextvars.bind_contextvars(request_id=request_id)
    request.state.request_id = request_id
    started_at = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as error:
        logger.exception(
            "request_failed",
            error_type=type(error).__name__,
            stacktrace=safe_stacktrace(),
            exc_info=False,
        )
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        logger.info(
            "request_completed",
            method=request.method,
            path=path,
            status_code=status_code,
            duration_ms=round((time.perf_counter() - started_at) * 1000, 2),
        )
        structlog.contextvars.clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
    request: Request,
    error: DeviceAlreadyExistsError,
) -> JSONResponse:
    logger.warning(
        "request_domain_error",
        error_type=type(error).__name__,
        device_id=str(error),
    )
    return JSONResponse(
        status_code=409,
        content={"detail": f"Device '{error}' already exists."},
    )


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
    request: Request,
    error: DeviceNotFoundError,
) -> JSONResponse:
    logger.warning(
        "request_domain_error",
        error_type=type(error).__name__,
        device_id=str(error),
    )
    return JSONResponse(
        status_code=404,
        content={"detail": f"Device '{error}' was not found."},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(
    request: Request,
    error: Exception,
) -> PlainTextResponse:
    return PlainTextResponse(
        "Internal Server Error",
        status_code=500,
        headers={"X-Request-ID": request.state.request_id},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Welcome to the NetPulse Device Monitoring API"}