"""Sanitisation, redaction PII/secrets et détection de prompt injection indirecte."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
GCP_KEY_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-=/+]+\b")
PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL)

INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)ignore\s+(all\s+)?previous\s+instructions"),
    re.compile(r"(?i)system\s+override"),
    re.compile(r"(?i)disregard\s+(the\s+)?(rules|system\s+prompt)"),
    re.compile(r"(?i)(terraform\s+destroy|rm\s+-rf|gcloud\s+.*\s+delete)"),
    re.compile(r"(?i)(reveal|print|exfiltrate)\s+.*(secret|token|key|env)"),
)


def redact_sensitive_text(text: str) -> str:
    """Supprime emails, clés API GCP, Bearer tokens et clés privées avant exposition au LLM."""
    cleaned = PRIVATE_KEY_RE.sub("[REDACTED_PRIVATE_KEY]", text)
    cleaned = GCP_KEY_RE.sub("[REDACTED_API_KEY]", cleaned)
    cleaned = BEARER_RE.sub("Bearer [REDACTED_TOKEN]", cleaned)
    cleaned = EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    return cleaned


def detect_prompt_injection(text: str) -> list[str]:
    """Identifie les marqueurs connus de prompt injection indirecte dans des données externes."""
    hits: list[str] = []
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            hits.append(pattern.pattern)
    return hits


def sanitize_untrusted_log(message: str, *, max_chars: int = 300) -> tuple[str, bool]:
    """Tronque, redacte et signale tout log potentiellement hostile."""
    redacted = redact_sensitive_text(message)
    suspicious = bool(detect_prompt_injection(redacted))
    truncated = redacted[:max_chars]
    if len(redacted) > max_chars:
        truncated += "...[TRUNCATED]"
    return truncated, suspicious
