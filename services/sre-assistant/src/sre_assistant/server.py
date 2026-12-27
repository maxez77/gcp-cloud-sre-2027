"""Serveur HTTP WSGI durci pour sre-assistant (rate-limit FinOps, validation stricte 400/413/429)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import asdict
import json
import time
from typing import Any
from wsgiref.simple_server import WSGIRequestHandler, make_server

from sre_assistant import __version__
from sre_assistant.agent import ModelPlanner, run_sre_triage
from sre_assistant.cli import DeterministicDemoPlanner
from sre_assistant.config import AgentSettings
from sre_assistant.gcp_telemetry import fetch_gcp_telemetry_snapshot, validate_service_name
from sre_assistant.planners import OllamaLocalPlanner, VertexAiGeminiPlanner
from sre_assistant.slo import DEFAULT_SLO_TARGET, evaluate_multi_window_burn_rate
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot

StartResponse = Callable[[str, list[tuple[str, str]]], Any]
MAX_REQUEST_BODY_BYTES = 4096


def _build_planner(settings: AgentSettings, *, service_name: str) -> ModelPlanner:
    if settings.planner_mode == "vertex":
        return VertexAiGeminiPlanner(settings, service_name=service_name)
    if settings.planner_mode == "ollama":
        return OllamaLocalPlanner(settings, service_name=service_name)
    return DeterministicDemoPlanner()


def create_server_app(
    settings: AgentSettings | None = None,
    *,
    planner_override: ModelPlanner | None = None,
    snapshot_loader: Callable[[str], TelemetrySnapshot] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> Callable[[dict[str, Any], StartResponse], Iterable[bytes]]:
    cfg = settings or AgentSettings.from_env()
    triage_timestamps: deque[float] = deque()

    def _default_snapshot(service_name: str) -> TelemetrySnapshot:
        if cfg.planner_mode == "vertex" and cfg.gcp_project_id:
            return fetch_gcp_telemetry_snapshot(
                project_id=cfg.gcp_project_id,
                service_name=service_name,
                limit=min(10, cfg.max_log_entries),
            )
        return TelemetrySnapshot(
            service=service_name,
            error_rate=0.0,
            latency_p95_ms=0.0,
            error_budget_burn_1h_pct=0.0,
            recent_error_logs=(),
        )

    load_snapshot = snapshot_loader or _default_snapshot

    def _json_response(
        start_response: StartResponse, status_code: int, reason: str, body: dict[str, Any]
    ) -> list[bytes]:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(raw))),
            ("X-Content-Type-Options", "nosniff"),
            ("X-Frame-Options", "DENY"),
            ("Cache-Control", "no-store"),
            ("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"),
            ("Referrer-Policy", "no-referrer"),
        ]
        start_response(f"{status_code} {reason}", headers)
        return [raw]

    def app(environ: dict[str, Any], start_response: StartResponse) -> Iterable[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()[:16]
        path = str(environ.get("PATH_INFO", "/"))[:256]

        if path == "/healthz" and method == "GET":
            return _json_response(
                start_response, 200, "OK", {"status": "ok", "service": "sre-assistant", "version": __version__}
            )

        if path == "/readyz" and method == "GET":
            return _json_response(
                start_response,
                200,
                "OK",
                {
                    "status": "ready",
                    "version": __version__,
                    "env": cfg.app_env,
                    "planner_mode": cfg.planner_mode,
                    "vertex_location": cfg.vertex_location,
                    "model_name": cfg.model_name,
                    "max_steps": cfg.max_steps,
                    "rate_limit_rpm": cfg.rate_limit_rpm,
                    "read_only_tools": sorted(ReadOnlyToolRegistry.ALLOWED_TOOLS),
                },
            )

        if path == "/v1/triage" and method == "POST":
            # Coupe-circuit FinOps : rate limit glissant par minute sur /v1/triage
            now = clock()
            while triage_timestamps and now - triage_timestamps[0] >= 60.0:
                triage_timestamps.popleft()
            if len(triage_timestamps) >= cfg.rate_limit_rpm:
                return _json_response(
                    start_response,
                    429,
                    "Too Many Requests",
                    {"error": "rate_limit_exceeded", "limit_rpm": cfg.rate_limit_rpm},
                )

            try:
                content_length = int(environ.get("CONTENT_LENGTH") or "0")
            except ValueError:
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_content_length"})
            if content_length < 0:
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_content_length"})
            if content_length > MAX_REQUEST_BODY_BYTES:
                return _json_response(
                    start_response,
                    413,
                    "Payload Too Large",
                    {"error": "payload_too_large", "max_bytes": MAX_REQUEST_BODY_BYTES},
                )
            raw_body = environ["wsgi.input"].read(content_length) if content_length > 0 else b"{}"
            try:
                req_data = json.loads(raw_body.decode("utf-8"))
                if not isinstance(req_data, dict):
                    raise ValueError("JSON object expected")
            except (ValueError, UnicodeDecodeError, RecursionError):
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_json"})

            raw_query = req_data.get("query", "Vérifier l'état SRE de telemetry-api")
            raw_service = req_data.get("service", "telemetry-api")
            if not isinstance(raw_query, str) or not isinstance(raw_service, str):
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_field_type"})

            query = raw_query.strip()[:400]
            try:
                service_name = validate_service_name(raw_service.strip())
            except ValueError:
                return _json_response(start_response, 400, "Bad Request", {"error": "service_not_allowed"})

            triage_timestamps.append(now)
            planner = planner_override or _build_planner(cfg, service_name=service_name)
            stage = "telemetry_fetch"
            try:
                snapshot = load_snapshot(service_name)
                stage = "planner_triage"
                registry = ReadOnlyToolRegistry(snapshot, cfg)
                report, trace = run_sre_triage(
                    query=query, planner=planner, registry=registry, settings=cfg
                )
            except Exception as exc:  # noqa: BLE001 - fail-closed sans fuite de stacktrace
                return _json_response(
                    start_response,
                    502,
                    "Bad Gateway",
                    {"error": "triage_failed", "stage": stage, "reason": type(exc).__name__},
                )

            return _json_response(
                start_response,
                200,
                "OK",
                {"report": asdict(report), "trace": asdict(trace)},
            )

        if path == "/v1/slo/evaluate" and method == "POST":
            try:
                content_length = int(environ.get("CONTENT_LENGTH") or "0")
            except ValueError:
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_content_length"})
            if content_length < 0:
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_content_length"})
            if content_length > MAX_REQUEST_BODY_BYTES:
                return _json_response(
                    start_response,
                    413,
                    "Payload Too Large",
                    {"error": "payload_too_large", "max_bytes": MAX_REQUEST_BODY_BYTES},
                )
            raw_body = environ["wsgi.input"].read(content_length) if content_length > 0 else b"{}"
            try:
                req_data = json.loads(raw_body.decode("utf-8"))
                if not isinstance(req_data, dict):
                    raise ValueError("JSON object expected")
                service_name = validate_service_name(str(req_data.get("service", "telemetry-api")).strip())
                assessment = evaluate_multi_window_burn_rate(
                    service=service_name,
                    error_rate_long=float(req_data.get("error_rate_long", 0.0)),
                    error_rate_short=float(req_data.get("error_rate_short", 0.0)),
                    slo_target=float(req_data.get("slo_target", DEFAULT_SLO_TARGET)),
                    consumed_budget_pct=float(req_data.get("consumed_budget_pct", 0.0)),
                )
            except (ValueError, TypeError, UnicodeDecodeError, RecursionError):
                return _json_response(start_response, 400, "Bad Request", {"error": "invalid_slo_request"})

            return _json_response(start_response, 200, "OK", asdict(assessment))

        return _json_response(start_response, 404, "Not Found", {"error": "not_found"})

    return app


class _QuietHealthzHandler(WSGIRequestHandler):
    """Évite le bruit stderr sur les probes internes /healthz 200 (FinOps Cloud Logging)."""

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        if getattr(self, "path", "") == "/healthz" and str(code) == "200":
            return
        super().log_request(code, size)


def main() -> None:
    settings = AgentSettings.from_env()
    app = create_server_app(settings)
    with make_server("0.0.0.0", settings.port, app, handler_class=_QuietHealthzHandler) as httpd:
        httpd.serve_forever()


if __name__ == "__main__":
    main()
