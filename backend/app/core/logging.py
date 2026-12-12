"""Structured logging with secret and credential redaction."""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any


SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|passwd|secret|token|api_key|apikey|x-goog-api-key|authorization|otp|mfa_code|recovery_code|mongodb_uri|connection_string)",
    re.IGNORECASE,
)
BEARER_PATTERN = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
GOOGLE_API_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z\-_]{20,}")
INLINE_SECRET_PATTERN = re.compile(
    r"(?i)\b(password|passwd|otp|mfa(?:\s+code)?|token|api_key|secret)\b\s*(?:[:=]|is)\s*([^\s,;]+)"
)
MONGO_URI_CRED_PATTERN = re.compile(r"(mongodb(?:\+srv)?://[^:/\s]+:)([^@/\s]+)(@)", re.IGNORECASE)


def redact_text(value: str) -> str:
    """Redact bearer tokens, URI credentials, and inline credential patterns from free-form strings."""
    cleaned = BEARER_PATTERN.sub("Bearer [REDACTED]", value)
    cleaned = GOOGLE_API_KEY_PATTERN.sub("[REDACTED_API_KEY]", cleaned)
    cleaned = MONGO_URI_CRED_PATTERN.sub(r"\1[REDACTED]\3", cleaned)
    cleaned = INLINE_SECRET_PATTERN.sub(lambda m: f"{m.group(1)} [REDACTED]", cleaned)
    return cleaned


def redact_dict(data: Any) -> Any:
    """Recursively redact sensitive keys and string values from structured payloads."""
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            if SENSITIVE_KEY_PATTERN.search(str(k)):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = redact_dict(v)
        return sanitized
    if isinstance(data, list):
        return [redact_dict(item) for item in data]
    if isinstance(data, str):
        return redact_text(data)
    return data


class StructuredJsonFormatter(logging.Formatter):
    """Formats logs as single-line JSON with secret redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(record.getMessage()),
        }
        extra_data = getattr(record, "extra_data", None)
        if isinstance(extra_data, dict):
            payload["data"] = redact_dict(extra_data)
        if record.exc_info:
            payload["exception"] = redact_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON formatting."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredJsonFormatter())
    root.handlers = [handler]


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)
