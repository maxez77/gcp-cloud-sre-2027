"""Logs JSON structurés compatibles Google Cloud Logging avec redaction de secrets."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any

SENSITIVE_KEYS = frozenset(
    {"authorization", "cookie", "x-api-key", "api_key", "token", "secret", "password"}
)


def redact_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Masque récursivement tout champ potentiellement sensible avant journalisation."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_KEYS:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = redact_dict(value)
        else:
            sanitized[key] = value
    return sanitized


def format_cloud_log(
    *,
    severity: str,
    message: str,
    component: str,
    trace_id: str | None = None,
    span_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> str:
    """Produit une ligne JSON conforme au schéma Cloud Logging + corrélation W3C/Cloud Trace."""
    payload: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "severity": severity.upper(),
        "component": component,
        "message": message,
    }
    if trace_id:
        payload["trace_id"] = trace_id
        payload["logging.googleapis.com/trace"] = trace_id
    if span_id:
        payload["logging.googleapis.com/spanId"] = span_id
    if extra:
        payload["context"] = redact_dict(extra)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
