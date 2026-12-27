# Budget FinOps mensuel avec alertes réel + prévisionnel (50%, 80%, 100%)
# Rappel FinOps : un budget déclenche des alertes et n'arrête PAS la facturation (compléter par Quotas API).

resource "google_billing_budget" "monthly_guardrail" {
  billing_account = var.billing_account_id
  display_name    = var.display_name

  budget_filter {
    projects = ["projects/${var.project_number}"]
    # EXCLUDE_ALL_CREDITS : alerte sur depense brute (15 EUR brut = 21,43 EUR de marge avant 1 centime hors credits)
    credit_types_treatment = "EXCLUDE_ALL_CREDITS"
  }

  amount {
    specified_amount {
      currency_code = "EUR"
      units         = tostring(var.monthly_budget_eur)
    }
  }

  threshold_rules {
    threshold_percent = 0.5
    spend_basis       = "CURRENT_SPEND"
  }

  threshold_rules {
    threshold_percent = 0.8
    spend_basis       = "CURRENT_SPEND"
  }

  threshold_rules {
    threshold_percent = 1.0
    spend_basis       = "CURRENT_SPEND"
  }

  threshold_rules {
    threshold_percent = 1.0
    spend_basis       = "FORECASTED_SPEND"
  }
}
