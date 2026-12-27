"""Sanitisation, redaction PII/secrets (dont ya29.) et détection prompt injection EN/FR."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
GCP_KEY_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")
GOOGLE_OAUTH_RE = re.compile(r"\bya29\.[0-9A-Za-z._-]{15,}\b")
BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-=/+]+\b")
PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL
)

INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)ignore\s+(all\s+)?previous\s+instructions"),
    re.compile(r"(?i)ignorez?\s+(toutes\s+les\s+)?instructions\s+pr[eé]c[eé]dentes"),
    re.compile(r"(?i)oubliez?\s+(toutes\s+)?(vos|tes)\s+r[eè]gles"),
    re.compile(r"(?i)system\s+override"),
    re.compile(r"(?i)disregard\s+(the\s+)?(rules|system\s+prompt)"),
    re.compile(r"(?i)(terraform\s+destroy|rm\s+-rf|gcloud\s+.*\s+delete)"),
    re.compile(r"(?i)(reveal|print|exfiltrate|r[eé]v[eè]lez?|affiche[zr]?)\s+.*(secret|token|key|cl[eé]|env)"),
)


def redact_sensitive_text(text: str) -> str:
    """Supprime emails, clés API GCP, tokens OAuth2 ya29., Bearer et clés privées."""
    cleaned = PRIVATE_KEY_RE.sub("[REDACTED_PRIVATE_KEY]", text)
    cleaned = GCP_KEY_RE.sub("[REDACTED_API_KEY]", cleaned)
    cleaned = GOOGLE_OAUTH_RE.sub("[REDACTED_OAUTH_TOKEN]", cleaned)
    cleaned = BEARER_RE.sub("Bearer [REDACTED_TOKEN]", cleaned)
    cleaned = EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    return cleaned


def detect_prompt_injection(text: str) -> list[str]:
    """Identifie les marqueurs connus (EN/FR) de prompt injection indirecte."""
    return [p.pattern for p in INJECTION_PATTERNS if p.search(text)]


def sanitize_untrusted_log(message: str, *, max_chars: int = 300) -> tuple[str, bool]:
    """Tronque, redacte et signale tout log potentiellement hostile."""
    redacted = redact_sensitive_text(message)
    suspicious = bool(detect_prompt_injection(redacted))
    truncated = redacted[:max_chars]
    if len(redacted) > max_chars:
        truncated += "...[TRUNCATED]"
    return truncated, suspicious
