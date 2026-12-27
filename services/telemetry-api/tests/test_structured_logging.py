"""Tests des logs JSON structurés Cloud Logging et de la redaction des secrets."""

import json

from telemetry_api.logging_utils import format_cloud_log


def test_structured_log_redacts_sensitive_fields() -> None:
    raw = format_cloud_log(
        severity="error",
        message="Echec appel interne",
        component="telemetry-api",
        trace_id="abc123",
        extra={
            "authorization": "Bearer super-secret-token",
            "nested": {"api_key": "AIzaFakeSecret", "safe": "ok"},
        },
    )
    parsed = json.loads(raw)
    assert parsed["severity"] == "ERROR"
    assert parsed["trace_id"] == "abc123"
    assert parsed["context"]["authorization"] == "[REDACTED]"
    assert parsed["context"]["nested"]["api_key"] == "[REDACTED]"
    assert parsed["context"]["nested"]["safe"] == "ok"
    assert "super-secret-token" not in raw
    assert "AIzaFakeSecret" not in raw
