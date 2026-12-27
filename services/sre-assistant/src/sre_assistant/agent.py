"""Boucle d'orchestration bornée de sre-assistant (injectable pour ADK/Vertex AI ou mock local)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from sre_assistant.config import AgentSettings
from sre_assistant.schemas import SreProofReport, ToolCall
from sre_assistant.tools import ReadOnlyToolRegistry


class ModelPlanner(Protocol):
    """Interface injectable : mock déterministe en CI (0 EUR), Vertex AI / ADK en M2 cloud."""

    def next_step(
        self,
        *,
        query: str,
        observations: list[dict[str, Any]],
        step_index: int,
    ) -> ToolCall | SreProofReport: ...


@dataclass(slots=True)
class AgentTrace:
    steps_executed: int = 0
    tools_called: list[str] = field(default_factory=list)
    blocked_tools: list[str] = field(default_factory=list)
    prompt_injection_flagged: bool = False


class MaxStepsExceededError(RuntimeError):
    """Levée si l'agent dépasse le plafond FinOps/fiabilité max_steps."""


def run_sre_triage(
    *,
    query: str,
    planner: ModelPlanner,
    registry: ReadOnlyToolRegistry,
    settings: AgentSettings,
) -> tuple[SreProofReport, AgentTrace]:
    """Exécute la boucle agentique bornée (fail-closed sur outils non autorisés et max_steps)."""
    observations: list[dict[str, Any]] = []
    trace = AgentTrace()

    for step in range(settings.max_steps):
        trace.steps_executed = step + 1
        decision = planner.next_step(query=query, observations=observations, step_index=step)

        if isinstance(decision, SreProofReport):
            if trace.prompt_injection_flagged and not decision.prompt_injection_detected:
                decision = SreProofReport(
                    incident_summary=decision.incident_summary,
                    severity=decision.severity,
                    root_cause_hypotheses=decision.root_cause_hypotheses,
                    verified_evidence=decision.verified_evidence,
                    safe_read_only_checks=decision.safe_read_only_checks,
                    human_approval_required_actions=decision.human_approval_required_actions,
                    runbook_ref=decision.runbook_ref,
                    prompt_injection_detected=True,
                )
            return decision, trace

        # Exécution contrôlée uniquement sur la liste blanche read-only
        try:
            result = registry.execute(decision.name, decision.args)
        except PermissionError:
            trace.blocked_tools.append(decision.name)
            raise

        trace.tools_called.append(decision.name)
        if result.get("injection_flagged"):
            trace.prompt_injection_flagged = True
        observations.append({"tool": decision.name, "result": result})

    raise MaxStepsExceededError(
        f"FINOPS_GUARDRAIL : boucle agentique interrompue après {settings.max_steps} étapes."
    )
