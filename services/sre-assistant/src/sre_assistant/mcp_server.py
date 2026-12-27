"""Serveur MCP (Model Context Protocol) JSON-RPC 2.0 en transport stdio — strictement READ-ONLY.

Sécurité :
- Zéro dépendance externe (Python stdlib uniquement -> 0 CVE transitive).
- Liste blanche fail-closed de 4 outils SRE lecture seule (aucune mutation GCP).
- Taille de message bornée (32 KiB) et assainissement anti-prompt injection automatique.
- Pont télémétrie locale optionnel verrouillé anti-SSRF (127.0.0.1 / localhost uniquement).
- Zéro fuite de stacktrace vers stdout (protocole JSON-RPC pur sur stdout).
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
import os
import sys
from typing import Any, TextIO
import urllib.parse
import urllib.request

from sre_assistant import __version__
from sre_assistant.config import AgentSettings
from sre_assistant.gcp_auth import read_bounded_json
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot, ToolPermissionError

MCP_PROTOCOL_VERSION = "2024-11-05"
MAX_MCP_MESSAGE_BYTES = 32 * 1024
MAX_LOCAL_METRICS_BYTES = 64 * 1024
ALLOWED_LOCAL_TELEMETRY_HOSTS = frozenset({"127.0.0.1", "localhost"})


def validate_local_telemetry_url(raw_url: str) -> str:
    """Verrouille TELEMETRY_API_URL sur http://127.0.0.1:<port> ou http://localhost:<port> (anti-SSRF)."""
    parsed = urllib.parse.urlparse(raw_url.strip())
    if (
        parsed.scheme != "http"
        or parsed.hostname not in ALLOWED_LOCAL_TELEMETRY_HOSTS
        or parsed.port is None
        or not (1024 <= parsed.port <= 65535)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            f"SECURITY_BLOCK : TELEMETRY_API_URL doit cibler http://127.0.0.1:<port> ou "
            f"http://localhost:<port> (1024-65535), reçu : {raw_url!r}."
        )
    return f"http://{parsed.hostname}:{parsed.port}"


def fetch_local_telemetry_snapshot(
    base_url: str,
    *,
    extra_logs: tuple[str, ...] = (),
    timeout: float = 2.0,
) -> TelemetrySnapshot:
    """Interroge telemetry-api local en lecture seule (GET /v1/metrics) sans proxy ni redirect."""
    safe_base = validate_local_telemetry_url(base_url)
    req = urllib.request.Request(f"{safe_base}/v1/metrics", method="GET")
    data = read_bounded_json(req, timeout=timeout, max_bytes=MAX_LOCAL_METRICS_BYTES)
    sli = data.get("sli") or {}
    err_rate = float(sli.get("error_rate", 0.0))
    err_5xx = int(sli.get("errors_5xx_total", 0))
    p95 = float(sli.get("latency_p95_ms", 0.0))
    logs = list(extra_logs)
    if err_5xx > 0:
        logs.insert(
            0,
            f"telemetry-api detected {err_5xx} HTTP 5xx errors (error_rate={err_rate:.4f}, p95={p95:.2f}ms)",
        )
    return TelemetrySnapshot(
        service=str(data.get("service", "telemetry-api")),
        error_rate=err_rate,
        latency_p95_ms=p95,
        error_budget_burn_1h_pct=round(min(100.0, (err_rate / 0.005) * 1.39), 2),
        recent_error_logs=tuple(logs),
        runbook_id="RB-001",
    )


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_sli_metrics",
        "description": "Retourne les métriques SLI lecture seule (taux d'erreur, latence p95, burn 1h) d'un service autorisé.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "service": {"type": "string", "enum": ["telemetry-api", "sre-assistant"]},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "query_recent_error_logs",
        "description": "Retourne les derniers logs d'erreur assainis (redaction PII/ya29. + détection prompt injection).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": 50},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_runbook",
        "description": "Retourne la référence de runbook SRE associée à un incident (lecture seule, approbation humaine requise).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "runbook_id": {"type": "string", "enum": ["RB-001", "RB-002"]},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "evaluate_slo_burn_rate",
        "description": "Calcule le burn-rate multi-fenêtre Google SRE (MWMBR) et la politique de gel de déploiement.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "error_rate_long": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                "error_rate_short": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                "slo_target": {"type": "number", "minimum": 0.5, "maximum": 0.99999},
                "consumed_budget_pct": {"type": "number", "minimum": 0.0, "maximum": 100.0},
            },
            "additionalProperties": False,
        },
    },
]


class ReadOnlySreMcpServer:
    """Dispatcher JSON-RPC 2.0 MCP strictement lecture seule."""

    def __init__(
        self,
        registry: ReadOnlyToolRegistry | None = None,
        *,
        registry_factory: Callable[[], ReadOnlyToolRegistry] | None = None,
    ) -> None:
        if registry is None and registry_factory is None:
            raise ValueError("registry ou registry_factory requis.")
        self._static_registry = registry
        self._registry_factory = registry_factory

    def _current_registry(self) -> ReadOnlyToolRegistry:
        if self._registry_factory is not None:
            return self._registry_factory()
        assert self._static_registry is not None
        return self._static_registry

    def handle_message(self, raw_line: str) -> dict[str, Any] | None:
        if len(raw_line.encode("utf-8")) > MAX_MCP_MESSAGE_BYTES:
            return self._error(None, -32600, "SECURITY_BLOCK: payload MCP supérieur à 32 KiB.")
        try:
            msg = json.loads(raw_line)
        except ValueError:
            return self._error(None, -32700, "Parse error: JSON invalide.")

        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            return self._error(None, -32600, "Invalid Request: jsonrpc 2.0 requis.")

        req_id = msg.get("id")
        method = msg.get("method")
        params = msg.get("params") or {}

        # Notifications JSON-RPC (pas d'id) -> aucune réponse attendue
        if req_id is None and isinstance(method, str) and method.startswith("notifications/"):
            return None

        if method == "initialize":
            return self._result(
                req_id,
                {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "aegis-sre-readonly-mcp", "version": __version__},
                },
            )

        if method == "ping":
            return self._result(req_id, {})

        if method == "tools/list":
            return self._result(req_id, {"tools": TOOL_DEFINITIONS})

        if method == "tools/call":
            if not isinstance(params, dict):
                return self._error(req_id, -32602, "Invalid params: objet attendu.")
            tool_name = str(params.get("name", ""))
            tool_args = params.get("arguments") or {}
            if not isinstance(tool_args, dict):
                return self._error(req_id, -32602, "Invalid params: arguments doit être un objet.")
            try:
                output = self._current_registry().execute(tool_name, tool_args)
                return self._result(
                    req_id,
                    {
                        "content": [{"type": "text", "text": json.dumps(output, ensure_ascii=False)}],
                        "isError": False,
                    },
                )
            except (ToolPermissionError, ValueError, OSError) as exc:
                return self._result(
                    req_id,
                    {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                )

        return self._error(req_id, -32601, f"Method not found: {method!r}")

    @staticmethod
    def _result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    @staticmethod
    def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def serve_stdio(self, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
        for line in stdin:
            stripped = line.strip()
            if not stripped:
                continue
            response = self.handle_message(stripped)
            if response is not None:
                stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                stdout.flush()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Aegis-SRE Read-Only MCP Server (stdio JSON-RPC 2.0)")
    parser.add_argument(
        "--telemetry-url",
        default=os.environ.get("TELEMETRY_API_URL", ""),
        help="URL locale optionnelle de telemetry-api (strictement http://127.0.0.1:<port>).",
    )
    parser.add_argument(
        "--extra-log",
        action="append",
        default=[],
        help="Log non fiable simulé (pour exercice GameDay anti-prompt injection).",
    )
    args = parser.parse_args(argv)
    settings = AgentSettings.from_env()

    if args.telemetry_url:
        safe_url = validate_local_telemetry_url(args.telemetry_url)
        extra_logs = tuple(args.extra_log)

        def _factory() -> ReadOnlyToolRegistry:
            snap = fetch_local_telemetry_snapshot(safe_url, extra_logs=extra_logs)
            return ReadOnlyToolRegistry(snap, settings)

        server = ReadOnlySreMcpServer(registry_factory=_factory)
    else:
        snapshot = TelemetrySnapshot(
            service="telemetry-api",
            error_rate=0.0,
            latency_p95_ms=12.0,
            error_budget_burn_1h_pct=0.0,
            recent_error_logs=tuple(args.extra_log),
            runbook_id="RB-001",
        )
        server = ReadOnlySreMcpServer(ReadOnlyToolRegistry(snapshot, settings))

    server.serve_stdio()


if __name__ == "__main__":
    main()
