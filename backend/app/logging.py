"""Structured logging helpers with sensitive-data redaction."""

from __future__ import annotations

import json
import logging
from typing import Mapping


SENSITIVE_KEYS = {
    "authorization",
    "cookie",
    "password",
    "token",
    "refresh_token",
    "access_token",
    "api_key",
}


def get_logger(name: str) -> logging.Logger:
    """Return a project logger."""

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    return logging.getLogger(name)


def log_event(
    logger: logging.Logger,
    event: str,
    **fields: object,
) -> None:
    """Log an event as JSON after redacting sensitive fields."""

    payload = {"event": event, **_redact(fields)}
    logger.info(json.dumps(payload, ensure_ascii=True, default=str))


def _redact(fields: Mapping[str, object]) -> dict[str, object]:
    redacted: dict[str, object] = {}

    for key, value in fields.items():
        if key.lower() in SENSITIVE_KEYS:
            redacted[key] = "***redacted***"
        elif isinstance(value, Mapping):
            redacted[key] = _redact(value)
        else:
            redacted[key] = value

    return redacted
