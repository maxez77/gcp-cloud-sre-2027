"""Configuration typée fail-fast avec garde-fou sécurité chaos."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
import os

VALID_ENVS = frozenset({"dev", "staging", "prod"})
VALID_LOG_LEVELS = frozenset({"INFO", "WARNING", "ERROR"})


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off", ""}:
        return False
    raise ValueError(f"Valeur booléenne invalide : {raw!r}")


@dataclass(frozen=True, slots=True)
class Settings:
    service_name: str = "telemetry-api"
    app_env: str = "dev"
    port: int = 8080
    log_level: str = "INFO"
    enable_chaos: bool = False

    def __post_init__(self) -> None:
        if self.app_env not in VALID_ENVS:
            raise ValueError(f"APP_ENV invalide : {self.app_env!r} (attendu : {sorted(VALID_ENVS)})")
        if self.log_level not in VALID_LOG_LEVELS:
            raise ValueError(
                f"LOG_LEVEL invalide : {self.log_level!r} (attendu : {sorted(VALID_LOG_LEVELS)} — DEBUG interdit par FinOps)"
            )
        if not (1 <= self.port <= 65535):
            raise ValueError(f"PORT hors bornes : {self.port}")
        if self.app_env == "prod" and self.enable_chaos:
            raise ValueError(
                "SECURITY_BLOCK : ENABLE_CHAOS=true est strictement interdit lorsque APP_ENV=prod."
            )

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        return cls(
            service_name=source.get("SERVICE_NAME", "telemetry-api").strip() or "telemetry-api",
            app_env=source.get("APP_ENV", "dev").strip().lower(),
            port=int(source.get("PORT", "8080")),
            log_level=source.get("LOG_LEVEL", "INFO").strip().upper(),
            enable_chaos=_parse_bool(source.get("ENABLE_CHAOS"), default=False),
        )
