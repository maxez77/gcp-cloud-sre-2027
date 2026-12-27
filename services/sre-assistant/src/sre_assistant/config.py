"""Configuration bornée de sre-assistant (sécurité & FinOps fail-fast)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import os

ALLOWED_VERTEX_LOCATIONS = frozenset({"europe-west9", "europe-west1", "global"})


@dataclass(frozen=True, slots=True)
class AgentSettings:
    app_env: str = "dev"
    vertex_location: str = "europe-west9"
    model_name: str = "gemini-2.5-flash"
    max_steps: int = 6
    max_output_tokens: int = 2048
    max_log_entries: int = 50
    max_chars_per_log: int = 300
    timeout_seconds: float = 20.0

    def __post_init__(self) -> None:
        if self.app_env not in {"dev", "staging", "prod"}:
            raise ValueError(f"APP_ENV invalide : {self.app_env!r}")
        if self.vertex_location not in ALLOWED_VERTEX_LOCATIONS:
            raise ValueError(
                f"VERTEX_LOCATION hors liste blanche : {self.vertex_location!r} "
                f"(autorisés : {sorted(ALLOWED_VERTEX_LOCATIONS)})"
            )
        if self.app_env == "prod" and self.vertex_location == "global":
            raise ValueError("SECURITY_BLOCK : endpoint 'global' interdit en prod (utiliser europe-west9).")
        if not (1 <= self.max_steps <= 6):
            raise ValueError("FINOPS_BLOCK : max_steps doit être compris entre 1 et 6.")
        if not (128 <= self.max_output_tokens <= 2048):
            raise ValueError("FINOPS_BLOCK : max_output_tokens doit être compris entre 128 et 2048.")
        if not (1 <= self.max_log_entries <= 50):
            raise ValueError("SECURITY_BLOCK : max_log_entries doit être compris entre 1 et 50.")

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> AgentSettings:
        src = os.environ if env is None else env
        return cls(
            app_env=src.get("APP_ENV", "dev").strip().lower(),
            vertex_location=src.get("VERTEX_LOCATION", "europe-west9").strip().lower(),
            model_name=src.get("MODEL_NAME", "gemini-2.5-flash").strip(),
            max_steps=int(src.get("MAX_AGENT_STEPS", "6")),
            max_output_tokens=int(src.get("MAX_OUTPUT_TOKENS", "2048")),
            max_log_entries=int(src.get("MAX_LOG_ENTRIES", "50")),
            max_chars_per_log=int(src.get("MAX_CHARS_PER_LOG", "300")),
            timeout_seconds=float(src.get("TIMEOUT_SECONDS", "20.0")),
        )
