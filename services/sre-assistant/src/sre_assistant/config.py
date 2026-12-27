"""Configuration bornée de sre-assistant (sécurité & FinOps fail-fast)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import os
import re

ALLOWED_VERTEX_LOCATIONS = frozenset({"eu", "europe-west9", "europe-west1", "global"})
PROJECT_ID_RE = re.compile(r"^[a-z][a-z0-9-]{4,29}$")
MODEL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9.-]{2,63}$")


@dataclass(frozen=True, slots=True)
class AgentSettings:
    app_env: str = "dev"
    planner_mode: str = "demo"
    gcp_project_id: str = ""
    vertex_location: str = "eu"
    model_name: str = "gemini-3.8-flash"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma4:12b"
    port: int = 8080
    max_steps: int = 6
    max_output_tokens: int = 2048
    max_log_entries: int = 50
    max_chars_per_log: int = 300
    timeout_seconds: float = 15.0
    rate_limit_rpm: int = 6

    def __post_init__(self) -> None:
        if self.app_env not in {"dev", "staging", "prod"}:
            raise ValueError(f"APP_ENV invalide : {self.app_env!r}")
        if self.planner_mode not in {"demo", "ollama", "vertex"}:
            raise ValueError(f"PLANNER_MODE invalide : {self.planner_mode!r}")
        if self.vertex_location not in ALLOWED_VERTEX_LOCATIONS:
            raise ValueError(
                f"VERTEX_LOCATION hors liste blanche : {self.vertex_location!r} "
                f"(autorisés : {sorted(ALLOWED_VERTEX_LOCATIONS)})"
            )
        if self.app_env == "prod" and self.vertex_location == "global":
            raise ValueError("SECURITY_BLOCK : endpoint 'global' interdit en prod (utiliser eu/europe-west9).")
        if self.gcp_project_id and not PROJECT_ID_RE.fullmatch(self.gcp_project_id):
            raise ValueError(f"SECURITY_BLOCK : GCP_PROJECT_ID invalide : {self.gcp_project_id!r}")
        if not MODEL_NAME_RE.fullmatch(self.model_name):
            raise ValueError(f"SECURITY_BLOCK : MODEL_NAME invalide : {self.model_name!r}")
        if not (1 <= self.port <= 65535):
            raise ValueError(f"PORT hors bornes : {self.port}")
        if not (1 <= self.max_steps <= 6):
            raise ValueError("FINOPS_BLOCK : max_steps doit être compris entre 1 et 6.")
        if not (128 <= self.max_output_tokens <= 2048):
            raise ValueError("FINOPS_BLOCK : max_output_tokens doit être compris entre 128 et 2048.")
        if not (1 <= self.max_log_entries <= 50):
            raise ValueError("SECURITY_BLOCK : max_log_entries doit être compris entre 1 et 50.")
        if not (1.0 <= self.timeout_seconds <= 15.0):
            raise ValueError("FINOPS_BLOCK : timeout_seconds doit être compris entre 1 et 15s (< 30s Cloud Run).")
        if not (1 <= self.rate_limit_rpm <= 30):
            raise ValueError("FINOPS_BLOCK : rate_limit_rpm doit être compris entre 1 et 30.")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> AgentSettings:
        src = os.environ if env is None else env
        return cls(
            app_env=src.get("APP_ENV", "dev").strip().lower(),
            planner_mode=src.get("PLANNER_MODE", "demo").strip().lower(),
            gcp_project_id=src.get("GCP_PROJECT_ID", "").strip(),
            vertex_location=src.get("VERTEX_LOCATION", "eu").strip().lower(),
            model_name=src.get("MODEL_NAME", "gemini-3.8-flash").strip(),
            ollama_url=src.get("OLLAMA_URL", "http://127.0.0.1:11434").strip(),
            ollama_model=src.get("OLLAMA_MODEL", "gemma4:12b").strip(),
            port=int(src.get("PORT", "8080")),
            max_steps=int(src.get("MAX_AGENT_STEPS", "6")),
            max_output_tokens=int(src.get("MAX_OUTPUT_TOKENS", "2048")),
            max_log_entries=int(src.get("MAX_LOG_ENTRIES", "50")),
            max_chars_per_log=int(src.get("MAX_CHARS_PER_LOG", "300")),
            timeout_seconds=float(src.get("TIMEOUT_SECONDS", "15.0")),
            rate_limit_rpm=int(src.get("RATE_LIMIT_RPM", "6")),
        )
