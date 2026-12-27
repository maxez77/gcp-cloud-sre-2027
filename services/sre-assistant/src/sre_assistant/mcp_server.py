"""Serveur MCP (Model Context Protocol) JSON-RPC 2.0 en transport stdio — strictement READ-ONLY.

Sécurité :
- Zéro dépendance externe (Python stdlib uniquement -> 0 CVE transitive).
- Liste blanche fail-closed de 4 outils SRE lecture seule (aucune mutation GCP).
- Taille de message bornée (32 KiB) et assainissement anti-prompt injection automatique.
- Zéro fuite de stacktrace vers stdout (protocole JSON-RPC pur sur stdout).
"""

from __future__ import annotations

from dataclasses import asdict
import json
import sys
from typing import Any, TextIO

from sre_assistant import __version__
from sre_assistant.config import AgentSettings
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot, ToolPermissionError

MCP_PROTOCOL_VERSION = "2024-11-05"
MAX_MCP_MESSAGE_BYTES = 32 * 1024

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

    def __init__(self, registry: ReadOnlyToolRegistry) -> None:
        self._registry = registry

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
                output = self._registry.execute(tool_name, tool_args)
                return self._result(
                    req_id,
                    {
                        "content": [{"type": "text", "text": json.dumps(output, ensure_ascii=False)}],
                        "isError": False,
                    },
                )
            except (ToolPermissionError, ValueError) as exc:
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


def main() -> None:
    settings = AgentSettings.from_env()
    snapshot = TelemetrySnapshot(
        service="telemetry-api",
        error_rate=0.0,
        latency_p95_ms=12.0,
        error_budget_burn_1h_pct=0.0,
        recent_error_logs=(),
        runbook_id="RB-001",
    )
    server = ReadOnlySreMcpServer(ReadOnlyToolRegistry(snapshot, settings))
    server.serve_stdio()


if __name__ == "__main__":
    main()
