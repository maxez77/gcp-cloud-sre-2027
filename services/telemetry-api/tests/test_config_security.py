"""Tests de sécurité de la configuration fail-fast (ENABLE_CHAOS interdit en prod)."""

import pytest

from telemetry_api.config import Settings


def test_defaults_are_safe() -> None:
    cfg = Settings.from_env({})
    assert cfg.app_env == "dev"
    assert cfg.enable_chaos is False
    assert cfg.log_level == "INFO"
    assert cfg.port == 8080


def test_prod_rejects_enable_chaos() -> None:
    with pytest.raises(ValueError, match="SECURITY_BLOCK"):
        Settings.from_env({"APP_ENV": "prod", "ENABLE_CHAOS": "true"})


def test_debug_log_level_rejected_by_finops_policy() -> None:
    with pytest.raises(ValueError, match="LOG_LEVEL invalide"):
        Settings.from_env({"LOG_LEVEL": "DEBUG"})


def test_invalid_env_rejected() -> None:
    with pytest.raises(ValueError, match="APP_ENV invalide"):
        Settings.from_env({"APP_ENV": "unknown"})
