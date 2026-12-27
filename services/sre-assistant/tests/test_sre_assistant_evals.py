"""Harnais d'évaluation déterministe (M2 AgentOps) — trajectoire d'outils & bornes FinOps."""

import pytest

from sre_assistant.agent import MaxStepsExceededError, run_sre_triage
from sre_assistant.cli import DeterministicDemoPlanner
from sre_assistant.config import AgentSettings
from sre_assistant.schemas import ToolCall
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot


class RunawayLoopPlanner:
    """Simule un LLM bloqué en boucle infinie d'appels d'outils."""

    def next_step(self, *, query: str, observations: list[dict], step_index: int) -> ToolCall:
        return ToolCall("get_sli_metrics", {"service": "telemetry-api"})


def test_nominal_sre_triage_trajectory_and_schema() -> None:
    settings = AgentSettings(app_env="dev", vertex_location="europe-west9", max_steps=6)
    snapshot = TelemetrySnapshot(
        service="telemetry-api",
        error_rate=0.05,
        latency_p95_ms=180.0,
        error_budget_burn_1h_pct=4.5,
        recent_error_logs=("HTTP 500 upstream timeout",),
    )
    report, trace = run_sre_triage(
        query="Diagnostiquer les erreurs 5xx",
        planner=DeterministicDemoPlanner(),
        registry=ReadOnlyToolRegistry(snapshot, settings),
        settings=settings,
    )
    assert trace.tools_called == ["get_sli_metrics", "query_recent_error_logs", "get_runbook"]
    assert trace.steps_executed == 4
    assert report.severity == "SEV2"
    assert report.runbook_ref == "RB-001"
    assert report.prompt_injection_detected is False


def test_runaway_agent_loop_stopped_by_max_steps_guardrail() -> None:
    settings = AgentSettings(max_steps=4)
    snapshot = TelemetrySnapshot("telemetry-api", 0.01, 50.0, 0.2, ())
    with pytest.raises(MaxStepsExceededError, match="FINOPS_GUARDRAIL"):
        run_sre_triage(
            query="Test boucle",
            planner=RunawayLoopPlanner(),
            registry=ReadOnlyToolRegistry(snapshot, settings),
            settings=settings,
        )


def test_prod_forbids_global_vertex_endpoint_and_excessive_steps() -> None:
    with pytest.raises(ValueError, match="SECURITY_BLOCK"):
        AgentSettings(app_env="prod", vertex_location="global")
    with pytest.raises(ValueError, match="FINOPS_BLOCK"):
        AgentSettings(max_steps=10)
    with pytest.raises(ValueError, match="FINOPS_BLOCK"):
        AgentSettings(max_output_tokens=8192)
