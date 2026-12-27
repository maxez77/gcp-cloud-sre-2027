"""Moteur SRE SLI/SLO & Multi-Window Multi-Burn-Rate (MWMBR — Google SRE Workbook)."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_SLO_TARGET = 0.995  # 99,5 % disponibilité sur fenêtre glissante 30 jours (720 h)
DEFAULT_WINDOW_HOURS = 720.0


@dataclass(frozen=True, slots=True)
class BurnRateAssessment:
    service: str
    slo_target: float
    error_budget_fraction: float
    burn_rate_long: float
    burn_rate_short: float
    budget_consumed_30d_pct: float
    hours_to_exhaustion: float | None
    alert_action: str  # OK | WATCH | TICKET_SEV3 | PAGE_SEV2 | PAGE_SEV1
    recommended_policy: str


def evaluate_multi_window_burn_rate(
    *,
    service: str,
    error_rate_long: float,
    error_rate_short: float,
    slo_target: float = DEFAULT_SLO_TARGET,
    window_hours: float = DEFAULT_WINDOW_HOURS,
    consumed_budget_pct: float = 0.0,
) -> BurnRateAssessment:
    """Évalue le burn-rate multi-fenêtre (Google SRE Workbook, ch. 5).

    Seuils standards (fenêtre 30j) :
    - Fast burn  : >= 14.4x (2 % budget en 1h, confirmé sur 5m)   -> PAGE_SEV1
    - Medium burn: >= 6.0x  (5 % budget en 6h, confirmé sur 30m)  -> PAGE_SEV2
    - Slow burn  : >= 3.0x  (10 % budget en 24h, confirmé sur 2h) -> TICKET_SEV3
    - Watch      : >= 1.0x  (consommation >= rythme nominal)      -> WATCH
    """
    if not (0.5 <= slo_target < 1.0):
        raise ValueError(f"slo_target hors bornes [0.5, 1.0) : {slo_target}")
    if not (0.0 <= error_rate_long <= 1.0) or not (0.0 <= error_rate_short <= 1.0):
        raise ValueError("error_rate doit être compris entre 0.0 et 1.0.")
    if window_hours <= 0.0:
        raise ValueError("window_hours doit être strictement positif.")

    error_budget = 1.0 - slo_target
    burn_long = round(error_rate_long / error_budget, 2)
    burn_short = round(error_rate_short / error_budget, 2)
    effective_burn = min(burn_long, burn_short)

    if effective_burn >= 14.4:
        action = "PAGE_SEV1"
        policy = "Gel immédiat des déploiements + triage incident P1 (RB-001) avec approbation humaine avant mitigation."
    elif effective_burn >= 6.0:
        action = "PAGE_SEV2"
        policy = "Alerte astreinte SEV2 : ouvrir investigation SRE et vérifier les révisions Cloud Run récentes."
    elif effective_burn >= 3.0:
        action = "TICKET_SEV3"
        policy = "Créer un ticket SRE prioritaire (< 24 h) : dégradation lente consommant 10 % du budget par jour."
    elif max(burn_long, burn_short) >= 1.0:
        action = "WATCH"
        policy = "Surveillance renforcée : le taux d'erreur atteint ou dépasse le budget nominal."
    else:
        action = "OK"
        policy = "Nominal : déploiements autorisés dans le respect des portes CI/CD et Trivy 0-CVE."

    remaining_fraction = max(0.0, 1.0 - max(0.0, min(consumed_budget_pct, 100.0)) / 100.0)
    hours_left: float | None = None
    if burn_long > 0.0:
        hours_left = round((window_hours * remaining_fraction) / burn_long, 1)

    return BurnRateAssessment(
        service=service,
        slo_target=slo_target,
        error_budget_fraction=round(error_budget, 6),
        burn_rate_long=burn_long,
        burn_rate_short=burn_short,
        budget_consumed_30d_pct=round(max(0.0, min(consumed_budget_pct, 100.0)), 2),
        hours_to_exhaustion=hours_left,
        alert_action=action,
        recommended_policy=policy,
    )
