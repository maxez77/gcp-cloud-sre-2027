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


def test_m3_wif_and_ephemeral_gke_security_guardrails() -> None:
    wif_main = _strip_hcl_comments(
        (REPO_ROOT / "infra/terraform/modules/github-wif-ci/main.tf").read_text(encoding="utf-8")
    )
    for required in (
        "attribute_condition",
        "assertion.repository_owner_id",
        "assertion.repository_id",
        "assertion.repository",
        "assertion.ref",
        "assertion.event_name == 'push'",
        "assertion.job_workflow_ref",
        "roles/iam.workloadIdentityUser",
    ):
        assert required in wif_main, f"WIF guardrail manquant : {required}"

    iam_main = _strip_hcl_comments(
        (REPO_ROOT / "infra/terraform/modules/iam-service-accounts/main.tf").read_text(encoding="utf-8")
    )
    assert "resource.name.startsWith(" in iam_main, "IAM Condition préfixe GCS manquante sur tf_plan_state_reader"

    dev_main = _strip_hcl_comments(
        (REPO_ROOT / "infra/terraform/envs/dev/main.tf").read_text(encoding="utf-8")
    )
    assert "immutable_tags = true" in dev_main, "Artifact Registry immutable_tags doit être activé"

    gke_main = _strip_hcl_comments(
        (REPO_ROOT / "infra/terraform/modules/gke-autopilot-ephemeral/main.tf").read_text(encoding="utf-8")
    )
    for required in (
        "auto_create_subnetworks = false",
        "private_ip_google_access = true",
        "enable_autopilot    = true",
        "enable_private_nodes    = true",
        "master_authorized_networks_config",
        "gcp_public_cidrs_access_enabled = false",
        "auto_provisioning_defaults",
        "roles/container.defaultNodeServiceAccount",
    ):
        assert required in gke_main, f"GKE guardrail manquant : {required}"
    assert "google_compute_router_nat" not in gke_main
    assert "log_config" not in gke_main, "VPC Flow Logs désactivés sur lab éphémère (FinOps $0.25/GiB hors Free Tier)"

    gke_vars = (REPO_ROOT / "infra/terraform/modules/gke-autopilot-ephemeral/variables.tf").read_text(encoding="utf-8")
    assert 'endswith(var.authorized_operator_cidr, "/32")' in gke_vars
    assert "cidrhost(var.authorized_operator_cidr, 0)" in gke_vars


def test_m3_cicd_and_cloud_deploy_guardrails() -> None:
    gh_wf = (REPO_ROOT / ".github/workflows/ci-security-iac.yml").read_text(encoding="utf-8")
    assert "permissions:\n  contents: read" in gh_wf
    assert "persist-credentials: false" in gh_wf
    assert "timeout-minutes:" in gh_wf
    assert "environment: dev-plan" in gh_wf
    assert "github.event_name == 'push'" in gh_wf
    assert "GOOGLE_APPLICATION_CREDENTIALS" not in gh_wf
    assert "trivy-action@0.30.0" not in gh_wf

    # Toutes les GitHub Actions doivent être épinglées par commit SHA 40 caractères (anti supply-chain CVE-2026-33634)
    uses_lines = re.findall(r"^\s*uses:\s*([^\s#]+)", gh_wf, re.MULTILINE)
    assert len(uses_lines) >= 6
    for ref in uses_lines:
        assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}", ref), (
            f"Action GitHub non épinglée par SHA-40 : {ref}"
        )

    cd_yaml = (REPO_ROOT / "ci/clouddeploy.yaml").read_text(encoding="utf-8")
    assert "requireApproval: true" in cd_yaml
    assert "projects/PROJECT_ID/" not in cd_yaml

    skaffold_yaml = (REPO_ROOT / "ci/skaffold.yaml").read_text(encoding="utf-8")
    assert "cloudrun/dev-telemetry-api.yaml" in skaffold_yaml
    assert "cloudrun/prod-telemetry-api.yaml" in skaffold_yaml
    assert "values-gke-spot.yaml" not in skaffold_yaml

    cb_yaml = (REPO_ROOT / "ci/cloudbuild.yaml").read_text(encoding="utf-8")
    assert "serviceAccount:" in cb_yaml
    assert "E2_STANDARD_2" in cb_yaml
    assert "--exit-code" in cb_yaml
    builder_names = re.findall(r'^\s*name:\s*"([^"]+)"', cb_yaml, re.MULTILINE)
    assert len(builder_names) >= 4
    for img in builder_names:
        assert "@sha256:" in img, f"Builder Cloud Build non épinglé @sha256 : {img}"
