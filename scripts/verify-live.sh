#!/usr/bin/env bash
# Smoke-test SRE lecture seule contre Cloud Run europe-west9 (zéro secret affiché, zéro mutation).
# Usage (Ubuntu WSL) :
#   ./scripts/verify-live.sh                 # Vérifie IAM 403, OIDC 200, headers, Chaos 403, SLO MWMBR (0 EUR LLM)
#   ./scripts/verify-live.sh --with-triage   # Inclut 1 appel POST /v1/triage Vertex AI EU

set -euo pipefail

TELEMETRY_URL="${TELEMETRY_URL:-https://telemetry-api-j3vsaq42ma-od.a.run.app}"
ASSISTANT_URL="${ASSISTANT_URL:-https://sre-assistant-j3vsaq42ma-od.a.run.app}"
WITH_TRIAGE="${1:-}"

TOKEN="$(gcloud auth print-identity-token --quiet)"

check_status() {
  local label="$1" expected="$2" got="$3"
  if [[ "$got" != "$expected" ]]; then
    echo "FAIL [$label] expected HTTP $expected, got HTTP $got" >&2
    exit 1
  fi
  echo "OK   [$label] HTTP $got"
}

check_status "telemetry-api anon /readyz" "403" "$(curl -s -o /dev/null -w '%{http_code}' "${TELEMETRY_URL}/readyz")"
check_status "sre-assistant anon /readyz" "403" "$(curl -s -o /dev/null -w '%{http_code}' "${ASSISTANT_URL}/readyz")"
check_status "telemetry-api OIDC /readyz" "200" "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer ${TOKEN}" "${TELEMETRY_URL}/readyz")"
check_status "telemetry-api OIDC /v1/chaos/error (locked)" "403" "$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer ${TOKEN}" "${TELEMETRY_URL}/v1/chaos/error")"
check_status "sre-assistant OIDC /readyz" "200" "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer ${TOKEN}" "${ASSISTANT_URL}/readyz")"
check_status "sre-assistant OIDC /v1/slo/evaluate" "200" "$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" -d '{"service":"telemetry-api","error_rate_long":0.001,"error_rate_short":0.001}' "${ASSISTANT_URL}/v1/slo/evaluate")"

if [[ "$WITH_TRIAGE" == "--with-triage" ]]; then
  check_status "sre-assistant OIDC /v1/triage (Vertex AI EU)" "200" \
    "$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" -d '{"service":"telemetry-api","query":"Smoke check SRE"}' "${ASSISTANT_URL}/v1/triage")"
fi

echo "ALL LIVE SRE CHECKS PASSED."
