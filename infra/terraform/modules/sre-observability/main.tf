# Observabilité SRE + Contrôles Sécurité compensatoires (ADR-0003) + Hygiène FinOps Logs

resource "google_monitoring_notification_channel" "email" {
  project      = var.project_id
  display_name = "Aegis-SRE Alerts Email"
  type         = "email"

  labels = {
    email_address = var.alert_email
  }
}

# FinOps : exclure uniquement les probes exactes /healthz HTTP 200 (regex ancrée fin d'URL)
resource "google_logging_project_exclusion" "exclude_healthz" {
  project     = var.project_id
  name        = "exclude-telemetry-healthz"
  description = "FinOps : évite la facturation d'ingestion des probes /healthz HTTP 200."
  filter      = "resource.type=\"cloud_run_revision\" AND httpRequest.requestUrl=~\"/healthz$\" AND httpRequest.status=200"
}

# Sécurité compensatoire #1 (absence de GCP Organization) :
# Log-based alert (condition_matched_log : 0 point métrique facturé + match direct Audit Log)
resource "google_monitoring_alert_policy" "sa_key_creation_alert" {
  project      = var.project_id
  display_name = "[SECURITY] Création de clé JSON Service Account détectée"
  combiner     = "OR"

  conditions {
    display_name = "Audit Log CreateServiceAccountKey"
    condition_matched_log {
      filter = "protoPayload.methodName=\"google.iam.admin.v1.CreateServiceAccountKey\""
    }
  }

  alert_strategy {
    notification_rate_limit {
      period = "300s"
    }
  }

  notification_channels = [google_monitoring_notification_channel.email.name]

  documentation {
    mime_type = "text/markdown"
    content   = "ALERTE SÉCURITÉ ADR-0003 : une clé JSON statique de Service Account a été créée. Vérifier Cloud Audit Logs immédiatement et révoquer la clé."
  }
}

# Sécurité compensatoire #2 : détection temps réel de toute exposition publique IAM
resource "google_monitoring_alert_policy" "iam_public_exposure_alert" {
  project      = var.project_id
  display_name = "[SECURITY] Modification IAM vers accès public détectée"
  combiner     = "OR"

  conditions {
    display_name = "Audit Log SetIamPolicy avec allUsers ou allAuthenticatedUsers"
    condition_matched_log {
      filter = "protoPayload.methodName=~\"SetIamPolicy$\" AND (protoPayload.request.policy.bindings.members=\"allUsers\" OR protoPayload.request.policy.bindings.members=\"allAuthenticatedUsers\")"
    }
  }

  alert_strategy {
    notification_rate_limit {
      period = "300s"
    }
  }

  notification_channels = [google_monitoring_notification_channel.email.name]

  documentation {
    mime_type = "text/markdown"
    content   = "ALERTE SÉCURITÉ CRITIQUE : une policy IAM publique (allUsers/allAuthenticatedUsers) a été appliquée. Révoquer immédiatement."
  }
}

# SRE : Alerte sur erreurs HTTP 5xx Cloud Run (alignée RB-001)
resource "google_monitoring_alert_policy" "telemetry_api_5xx" {
  project      = var.project_id
  display_name = "[SRE] telemetry-api — Erreurs HTTP 5xx détectées (RB-001)"
  combiner     = "OR"

  conditions {
    display_name = "Cloud Run 5xx > 0 sur 5 min"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.cloud_run_service_name}\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class=\"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "60s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.email.name]

  documentation {
    mime_type = "text/markdown"
    content   = "Consulter le runbook docs/runbooks/rb-001-telemetry-api-high-error-rate.md (vérifications read-only d'abord, puis rollback trafic validé)."
  }
}
