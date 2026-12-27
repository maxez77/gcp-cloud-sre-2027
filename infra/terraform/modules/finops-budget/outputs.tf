output "budget_name" {
  description = "Ressource budget créée dans Cloud Billing."
  value       = google_billing_budget.monthly_guardrail.name
}
