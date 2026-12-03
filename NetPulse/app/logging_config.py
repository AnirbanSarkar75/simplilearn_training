import logging
import re
import sys
import traceback
from typing import Any

import structlog


_SAFE_IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}
_configured = False


def is_safe_identifier(value: object) -> bool:
    return isinstance(value, str) and _SAFE_IDENTIFIER.fullmatch(value) is not None


def redact_sensitive_fields(
    logger: Any,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    for key in list(event_dict):
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
        elif key.lower() == "device_id" and not is_safe_identifier(event_dict[key]):
            event_dict[key] = "***"
    return event_dict


def safe_stacktrace() -> str:
    _, _, traceback_object = sys.exc_info()
    if traceback_object is None:
        return ""
    frames = []
    for frame, line_number in traceback.walk_tb(traceback_object):
        frames.append(
            f'  File "{frame.f_code.co_filename}", line {line_number}, '
            f"in {frame.f_code.co_name}"
        )
    return "\n".join(frames)


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
            redact_sensitive_fields,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    _configured = True