"""Tests fonctionnels et sécurité des endpoints telemetry-api."""

from __future__ import annotations

import json
from typing import Any

from telemetry_api.app import create_app
from telemetry_api.config import Settings


def _call(app: Any, method: str, path: str) -> tuple[int, dict[str, Any]]:
    captured: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = int(status.split(" ", 1)[0])
        captured["headers"] = dict(headers)

    body = b"".join(app({"REQUEST_METHOD": method, "PATH_INFO": path}, start_response))
    return captured["status"], json.loads(body.decode("utf-8"))


def test_healthz_and_readyz() -> None:
    logs: list[str] = []
    app = create_app(Settings(app_env="dev", enable_chaos=False), log_sink=logs.append)

    code, data = _call(app, "GET", "/healthz")
    assert code == 200
    assert data["status"] == "ok"
    # FinOps : /healthz ne doit pas polluer Cloud Logging
    assert logs == []

    code, data = _call(app, "GET", "/readyz")
    assert code == 200
    assert data["chaos_enabled"] is False
    assert len(logs) == 1


def test_defensive_http_headers_present() -> None:
    captured_headers: dict[str, str] = {}
    app = create_app(Settings(app_env="dev", enable_chaos=False), log_sink=lambda _: None)

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured_headers.update(dict(headers))

    b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/healthz"}, start_response))
    assert captured_headers["X-Content-Type-Options"] == "nosniff"
    assert captured_headers["X-Frame-Options"] == "DENY"
    assert captured_headers["Cache-Control"] == "no-store"
    assert "default-src 'none'" in captured_headers["Content-Security-Policy"]


def test_chaos_blocked_by_default() -> None:
    logs: list[str] = []
    app = create_app(Settings(app_env="dev", enable_chaos=False), log_sink=logs.append)

    code, data = _call(app, "POST", "/v1/chaos/error")
    assert code == 403
    assert data["error"] == "chaos_disabled"


def test_chaos_in_dev_updates_golden_signal_metrics() -> None:
    logs: list[str] = []
    app = create_app(Settings(app_env="dev", enable_chaos=True), log_sink=logs.append)

    code, _ = _call(app, "POST", "/v1/chaos/error")
    assert code == 500

    code, metrics = _call(app, "GET", "/v1/metrics")
    assert code == 200
    assert metrics["sli"]["errors_5xx_total"] == 1
    assert metrics["sli"]["chaos_triggers_total"] == 1
    assert metrics["sli"]["error_rate"] > 0


def test_w3c_traceparent_correlation_and_prometheus_metrics_export() -> None:
    logs: list[str] = []
    app = create_app(Settings(app_env="dev", enable_chaos=True), log_sink=logs.append)
    captured: dict[str, Any] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        captured["status"] = int(status.split(" ", 1)[0])
        captured["headers"] = dict(headers)

    trace_id = "4bf92f3577b34da6a3ce929d0e0e4736"
    span_id = "00f067aa0ba902b7"
    b"".join(
        app(
            {
                "REQUEST_METHOD": "POST",
                "PATH_INFO": "/v1/chaos/error",
                "HTTP_TRACEPARENT": f"00-{trace_id}-{span_id}-01",
            },
            start_response,
        )
    )
    assert captured["status"] == 500
    assert captured["headers"]["X-Correlation-Id"] == trace_id
    log_entry = json.loads(logs[0])
    assert log_entry["logging.googleapis.com/trace"] == trace_id
    assert log_entry["logging.googleapis.com/spanId"] == span_id

    # Vérifie que le header traceparent malformé ou tout-zéro est ignoré proprement
    b"".join(
        app(
            {
                "REQUEST_METHOD": "GET",
                "PATH_INFO": "/readyz",
                "HTTP_TRACEPARENT": "00-00000000000000000000000000000000-0000000000000000-01",
            },
            start_response,
        )
    )
    assert "X-Correlation-Id" not in captured["headers"]

    # Vérifie l'exposition OpenMetrics / Prometheus texte sans dépendance externe
    prom_body = b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/metrics"}, start_response)).decode("utf-8")
    assert captured["status"] == 200
    assert "text/plain; version=0.0.4" in captured["headers"]["Content-Type"]
    assert captured["headers"]["X-Content-Type-Options"] == "nosniff"
    assert 'aegis_http_errors_5xx_total{service="telemetry-api",env="dev"} 1' in prom_body
    assert 'aegis_chaos_triggers_total{service="telemetry-api",env="dev"} 1' in prom_body
