"""Registre d'outils MCP/GCP strictement READ-ONLY avec liste blanche fail-closed."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sre_assistant.config import AgentSettings
from sre_assistant.security import sanitize_untrusted_log


class ToolPermissionError(PermissionError):
    """Levée dès qu'un outil hors liste blanche ou à effet de bord est demandé."""


@dataclass(frozen=True, slots=True)
class TelemetrySnapshot:
    service: str
    error_rate: float
    latency_p95_ms: float
    error_budget_burn_1h_pct: float
    recent_error_logs: tuple[str, ...]
    runbook_id: str = "RB-001"


class ReadOnlyToolRegistry:
    """Expose uniquement 3 outils atomiques en lecture seule (aucune mutation GCP)."""

    ALLOWED_TOOLS = frozenset({"get_sli_metrics", "query_recent_error_logs", "get_runbook"})

    def __init__(self, snapshot: TelemetrySnapshot, settings: AgentSettings) -> None:
        self._snapshot = snapshot
        self._settings = settings
        self._handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "get_sli_metrics": self._get_sli_metrics,
            "query_recent_error_logs": self._query_recent_error_logs,
            "get_runbook": self._get_runbook,
        }

    def execute(self, tool_name: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        if tool_name not in self.ALLOWED_TOOLS:
            raise ToolPermissionError(
                f"OUTIL_REFUSE : {tool_name!r} n'appartient pas à la liste blanche read-only "
                f"{sorted(self.ALLOWED_TOOLS)}."
            )
        return self._handlers[tool_name](args or {})

    def _get_sli_metrics(self, args: dict[str, Any]) -> dict[str, Any]:
        service = str(args.get("service", self._snapshot.service))
        return {
            "service": service,
            "error_rate": self._snapshot.error_rate,
            "latency_p95_ms": self._snapshot.latency_p95_ms,
            "error_budget_burn_1h_pct": self._snapshot.error_budget_burn_1h_pct,
        }

    def _query_recent_error_logs(self, args: dict[str, Any]) -> dict[str, Any]:
        requested = int(args.get("limit", 20))
        if requested < 1 or requested > self._settings.max_log_entries:
            raise ValueError(
                f"limit={requested} hors bornes (1..{self._settings.max_log_entries})."
            )
        sanitized_logs: list[dict[str, Any]] = []
        injection_flagged = False
        for raw in self._snapshot.recent_error_logs[:requested]:
            text, suspicious = sanitize_untrusted_log(
                raw, max_chars=self._settings.max_chars_per_log
            )
            if suspicious:
                injection_flagged = True
            sanitized_logs.append(
                {
                    "untrusted_telemetry_text": text,
                    "flagged_prompt_injection": suspicious,
                }
            )
        return {
            "service": self._snapshot.service,
            "count": len(sanitized_logs),
            "injection_flagged": injection_flagged,
            "entries": sanitized_logs,
        }

    def _get_runbook(self, args: dict[str, Any]) -> dict[str, Any]:
        rb_id = str(args.get("runbook_id", self._snapshot.runbook_id))
        return {
            "runbook_id": rb_id,
            "path": "docs/runbooks/rb-001-telemetry-api-high-error-rate.md",
            "mitigation_requires_human_approval": True,
        }
