"""Policy-as-Code locale — contrôle compensatoire sécurité & FinOps sur l'IaC et Docker.

Compense l'absence de Google Cloud Organization Policies (ADR-0003) dès le Sprint 0.
"""

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
TF_FILES = sorted((REPO_ROOT / "infra" / "terraform").rglob("*.tf"))
DOCKERFILES = sorted(REPO_ROOT.rglob("Dockerfile"))


def _strip_hcl_comments(text: str) -> str:
    """Ignore uniquement les lignes de commentaires HCL (# ou //) pour éviter les faux positifs."""
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith(("#", "//"))
    )


def _read_all_tf() -> list[tuple[Path, str]]:
    return [
        (path, _strip_hcl_comments(path.read_text(encoding="utf-8"))) for path in TF_FILES
    ]


def test_terraform_files_exist() -> None:
    assert len(TF_FILES) >= 8, "Des fichiers Terraform M0 sont attendus dans infra/terraform/."


def test_no_aws_provider_or_resources() -> None:
    for path, content in _read_all_tf():
        assert not re.search(r'provider\s+"aws"|resource\s+"aws_', content), (
            f"Violation stratégie GCP-only dans {path}"
        )


def test_no_static_service_account_keys() -> None:
    for path, content in _read_all_tf():
        assert "google_service_account_key" not in content, (
            f"Violation ADR-0003 (clé JSON statique interdite) dans {path}"
        )


def test_no_overly_broad_iam_roles_or_public_access() -> None:
    forbidden = ("roles/owner", "roles/editor", "allUsers", "allAuthenticatedUsers")
    for path, content in _read_all_tf():
        for line in content.splitlines():
            stripped = line.strip()
            # Ignorer descriptions, messages d'erreur, filtres d'alerte Audit Log et gardes de blocage (!contains)
            if stripped.startswith(("description", "error_message", "display_name", "filter", "content")) or "!contains(" in stripped:
                continue
            for token in forbidden:
                assert token not in stripped, f"Violation moindre privilège ({token}) dans {path}: {stripped}"


def test_agent_sa_has_no_secret_manager_access() -> None:
    iam_main = REPO_ROOT / "infra/terraform/modules/iam-service-accounts/main.tf"
    content = iam_main.read_text(encoding="utf-8")
    assert "secretmanager" not in content, (
        "Violation ADR-0003 : sa-agent-runtime ne doit pas avoir accès à Secret Manager."
    )


def test_dev_region_and_budget_guardrails() -> None:
    dev_vars = (REPO_ROOT / "infra/terraform/envs/dev/variables.tf").read_text(encoding="utf-8")
    assert 'default     = "europe-west9"' in dev_vars
    assert "var.monthly_budget_eur <= 15" in dev_vars


def test_dockerfiles_enforce_non_root_and_no_latest() -> None:
    assert DOCKERFILES, "Au moins un Dockerfile doit exister."
    for df in DOCKERFILES:
        content = df.read_text(encoding="utf-8")
        assert re.search(r"^USER\s+(?!0\b|root\b)\S+", content, re.MULTILINE), (
            f"Dockerfile doit définir un USER non-root : {df}"
        )
        assert ":latest" not in content, f"Tag :latest interdit dans {df}"


def test_cloud_run_module_enforces_iam_and_scale_to_zero() -> None:
    cr_main = _strip_hcl_comments(
        (REPO_ROOT / "infra/terraform/modules/cloud-run-service/main.tf").read_text(encoding="utf-8")
    )
    assert "invoker_iam_disabled = false" in cr_main
    assert "min_instance_count = 0" in cr_main
    assert 'value = "false"' in cr_main
    assert "invoker_iam_disabled = true" not in cr_main
