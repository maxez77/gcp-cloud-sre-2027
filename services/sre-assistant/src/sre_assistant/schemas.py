"""Schémas typés et contrat de sortie structuré AI SRE PROOF."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

VALID_SEVERITIES = frozenset({"SEV1", "SEV2", "SEV3", "SEV4", "OK"})


@dataclass(frozen=True, slots=True)
class ToolCall:
    name: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SreProofReport:
    """Rapport structuré produit par sre-assistant (zéro action destructive auto-exécutée)."""

    incident_summary: str
    severity: str
    root_cause_hypotheses: tuple[str, ...]
    verified_evidence: tuple[str, ...]
    safe_read_only_checks: tuple[str, ...]
    human_approval_required_actions: tuple[str, ...]
    runbook_ref: str
    prompt_injection_detected: bool = False

    def __post_init__(self) -> None:
        if self.severity not in VALID_SEVERITIES:
            raise ValueError(f"Sévérité invalide : {self.severity!r}")
        if not self.incident_summary.strip():
            raise ValueError("incident_summary ne peut pas être vide.")
        if not self.verified_evidence:
            raise ValueError("Un rapport AI SRE PROOF exige au moins une preuve vérifiée.")
