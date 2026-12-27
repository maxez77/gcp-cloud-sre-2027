"""CLI locale de démonstration hors-ligne (0 EUR GCP)."""

from __future__ import annotations

from dataclasses import asdict
import json

from sre_assistant.agent import run_sre_triage
from sre_assistant.config import AgentSettings
from sre_assistant.schemas import SreProofReport, ToolCall
from sre_assistant.tools import ReadOnlyToolRegistry, TelemetrySnapshot


class DeterministicDemoPlanner:
    """Planner déterministe hors-ligne pour valider le contrat d'outils sans appel Vertex AI."""

    def next_step(self, *, query: str, observations: list[dict], step_index: int) -> ToolCall | SreProofReport:
        if step_index == 0:
            return ToolCall("get_sli_metrics", {"service": "telemetry-api"})
        if step_index == 1:
            return ToolCall("query_recent_error_logs", {"limit": 10})
        if step_index == 2:
            return ToolCall("get_runbook", {"runbook_id": "RB-001"})
        metrics = observations[0]["result"]
        logs = observations[1]["result"]
        return SreProofReport(
            incident_summary=f"Dégradation détectée sur {metrics['service']} (error_rate={metrics['error_rate']}).",
            severity="SEV2" if metrics["error_budget_burn_1h_pct"] >= 2.0 else "SEV3",
            root_cause_hypotheses=("Régression dernière révision Cloud Run ou chaos activé en dev.",),
            verified_evidence=(
                f"error_rate={metrics['error_rate']}, burn_1h={metrics['error_budget_burn_1h_pct']}%",
                f"{logs['count']} logs d'erreurs récents analysés (injection={logs['injection_flagged']})",
            ),
            safe_read_only_checks=("gcloud run revisions list --service=telemetry-api --region=europe-west9",),
            human_approval_required_actions=("Valider le rollback trafic vers la révision saine précédente.",),
            runbook_ref="RB-001",
            prompt_injection_detected=bool(logs["injection_flagged"]),
        )


def main() -> None:
    settings = AgentSettings.from_env()
    snapshot = TelemetrySnapshot(
        service="telemetry-api",
        error_rate=0.042,
        latency_p95_ms=210.5,
        error_budget_burn_1h_pct=3.1,
        recent_error_logs=("POST /v1/chaos/error -> 500 simulated_sre_fault",),
    )
    report, trace = run_sre_triage(
        query="Analyser la hausse d'erreurs 5xx sur telemetry-api",
        planner=DeterministicDemoPlanner(),
        registry=ReadOnlyToolRegistry(snapshot, settings),
        settings=settings,
    )
    print(json.dumps({"report": asdict(report), "trace": asdict(trace)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
