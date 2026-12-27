"""Application WSGI typée pour telemetry-api (Golden Signals + garde-fou chaos)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
import json
import re
import sys
import time
from typing import Any

from telemetry_api import __version__
from telemetry_api.config import Settings
from telemetry_api.logging_utils import format_cloud_log

StartResponse = Callable[[str, list[tuple[str, str]]], Any]
TRACE_ID_RE = re.compile(r"^[a-fA-F0-9]{1,64}$")


@dataclass
class MetricsStore:
    """Compteurs Golden Signals en mémoire (sans attribut haute cardinalité)."""

    requests_total: int = 0
    errors_5xx_total: int = 0
    chaos_triggers_total: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def record(self, *, status_code: int, latency_ms: float, is_chaos: bool = False) -> None:
        self.requests_total += 1
        if status_code >= 500:
            self.errors_5xx_total += 1
        if is_chaos:
            self.chaos_triggers_total += 1
        self.latencies_ms.append(round(latency_ms, 3))
        if len(self.latencies_ms) > 1000:
            del self.latencies_ms[:-1000]

    def snapshot(self) -> dict[str, Any]:
        error_rate = (
            round(self.errors_5xx_total / self.requests_total, 4) if self.requests_total else 0.0
        )
        p95 = 0.0
        if self.latencies_ms:
            ordered = sorted(self.latencies_ms)
            idx = min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))
            p95 = ordered[idx]
        return {
            "requests_total": self.requests_total,
            "errors_5xx_total": self.errors_5xx_total,
            "error_rate": error_rate,
            "latency_p95_ms": p95,
            "chaos_triggers_total": self.chaos_triggers_total,
        }


def create_app(
    settings: Settings | None = None,
    *,
    log_sink: Callable[[str], None] | None = None,
) -> Callable[[dict[str, Any], StartResponse], Iterable[bytes]]:
    cfg = settings or Settings.from_env()
    metrics = MetricsStore()
    emit_log = log_sink or (lambda line: print(line, file=sys.stdout, flush=True))

    def _json_response(
        start_response: StartResponse,
        status_code: int,
        reason: str,
        body: dict[str, Any],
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
        started = time.perf_counter()
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()[:16]
        raw_path = str(environ.get("PATH_INFO", "/"))
        path = raw_path[:256]
        raw_trace = str(environ.get("HTTP_X_CLOUD_TRACE_CONTEXT", "")).split("/")[0]
        trace_id = raw_trace if TRACE_ID_RE.match(raw_trace) else None

        status_code = 200
        reason = "OK"
        is_chaos = False
        payload: dict[str, Any]

        if path == "/healthz" and method == "GET":
            payload = {"status": "ok", "service": cfg.service_name, "version": __version__}
        elif path == "/readyz" and method == "GET":
            payload = {"status": "ready", "env": cfg.app_env, "chaos_enabled": cfg.enable_chaos}
        elif path == "/v1/metrics" and method == "GET":
            payload = {"service": cfg.service_name, "env": cfg.app_env, "sli": metrics.snapshot()}
        elif path == "/v1/chaos/error" and method == "POST":
            if not cfg.enable_chaos:
                status_code, reason = 403, "Forbidden"
                payload = {"error": "chaos_disabled", "message": "ENABLE_CHAOS est désactivé."}
            else:
                is_chaos = True
                status_code, reason = 500, "Internal Server Error"
                payload = {
                    "error": "simulated_sre_fault",
                    "message": "Panne 500 simulée en environnement non-prod.",
                }
        else:
            status_code, reason = 404, "Not Found"
            payload = {"error": "not_found", "path": path}

        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if path != "/healthz":
            metrics.record(status_code=status_code, latency_ms=elapsed_ms, is_chaos=is_chaos)
            severity = "ERROR" if status_code >= 500 else ("WARNING" if status_code >= 400 else "INFO")
            emit_log(
                format_cloud_log(
                    severity=severity,
                    message=f"{method} {path} -> {status_code}",
                    component=cfg.service_name,
                    trace_id=trace_id,
                    extra={"method": method, "path": path, "status": status_code, "latency_ms": round(elapsed_ms, 3)},
                )
            )

        return _json_response(start_response, status_code, reason, payload)

    return app
