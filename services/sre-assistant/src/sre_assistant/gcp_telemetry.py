"""Lecture seule Cloud Logging GCP durcie (allowlist services, lecture bornée 512 KiB, timeout 5s)."""

from __future__ import annotations

import json
import re
import urllib.request

from sre_assistant.config import PROJECT_ID_RE
from sre_assistant.gcp_auth import fetch_metadata_access_token, read_bounded_json
from sre_assistant.tools import TelemetrySnapshot

ALLOWED_SERVICES = frozenset({"telemetry-api", "sre-assistant"})
SERVICE_NAME_RE = re.compile(r"^[a-z0-9-]{1,63}$")
LOGGING_ENTRIES_LIST_URL = "https://logging.googleapis.com/v2/entries:list"
MAX_LOGGING_RESPONSE_BYTES = 512 * 1024


def validate_service_name(service_name: str) -> str:
    if not SERVICE_NAME_RE.fullmatch(service_name) or service_name not in ALLOWED_SERVICES:
        raise ValueError(
            f"SECURITY_BLOCK : service {service_name!r} hors allowlist {sorted(ALLOWED_SERVICES)}."
        )
    return service_name


def fetch_gcp_telemetry_snapshot(
    *,
    project_id: str,
    service_name: str = "telemetry-api",
    limit: int = 20,
    timeout: float = 5.0,
) -> TelemetrySnapshot:
    """Interroge Cloud Logging en lecture seule stricte (token IAM sa-agent-runtime)."""
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise ValueError(f"SECURITY_BLOCK : project_id invalide {project_id!r}")
    validated_service = validate_service_name(service_name)
    capped_limit = max(1, min(limit, 50))
    token = fetch_metadata_access_token(timeout=3.0)

    filter_expr = (
        f'resource.type="cloud_run_revision" '
        f'AND resource.labels.service_name="{validated_service}" '
        f'AND severity>=ERROR'
    )
    body = json.dumps(
        {
            "resourceNames": [f"projects/{project_id}"],
            "filter": filter_expr,
            "orderBy": "timestamp desc",
            "pageSize": capped_limit,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        LOGGING_ENTRIES_LIST_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    payload = read_bounded_json(req, timeout=timeout, max_bytes=MAX_LOGGING_RESPONSE_BYTES)

    raw_entries = payload.get("entries") or []
    messages: list[str] = []
    for entry in raw_entries[:capped_limit]:
        jp = entry.get("jsonPayload")
        if isinstance(jp, dict) and jp.get("message"):
            messages.append(str(jp["message"]))
        elif entry.get("textPayload"):
            messages.append(str(entry["textPayload"]))
        elif isinstance(entry.get("httpRequest"), dict):
            hr = entry["httpRequest"]
            messages.append(f"HTTP {hr.get('status', '?')} {hr.get('requestMethod', '')}")

    err_count = len(messages)
    return TelemetrySnapshot(
        service=validated_service,
        error_rate=min(1.0, round(err_count / 100.0, 4)),
        latency_p95_ms=0.0,
        error_budget_burn_1h_pct=round(err_count * 0.5, 2),
        recent_error_logs=tuple(messages),
        runbook_id="RB-001",
    )
