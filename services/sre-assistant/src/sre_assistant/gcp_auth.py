"""Client HTTP durci (zéro proxy, zéro redirect, lecture bornée anti-OOM) & auth IAM Metadata Server."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

METADATA_TOKEN_URL = (
    "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
)
MAX_METADATA_BYTES = 16 * 1024


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse toute redirection HTTP 3xx pour éviter toute fuite de token Authorization."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise urllib.error.HTTPError(req.full_url, code, f"Redirect blocked ({code})", headers, fp)


def build_hardened_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler())


def read_bounded_json(req: urllib.request.Request, *, timeout: float, max_bytes: int) -> dict:
    """Exécute une requête HTTP sans proxy ni redirection et borne strictement la réponse en mémoire."""
    opener = build_hardened_opener()
    with opener.open(req, timeout=timeout) as resp:
        raw = resp.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"SECURITY_BLOCK : réponse HTTP supérieure à {max_bytes} octets.")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Réponse JSON objet attendue.")
    return data


_TOKEN_CACHE: dict[str, float | str] = {"token": "", "expires_at": 0.0}


def fetch_metadata_access_token(*, timeout: float = 3.0) -> str:
    """Récupère et met en cache un token OAuth2 éphémère depuis le Metadata Server GCP."""
    now = time.monotonic()
    cached_token = str(_TOKEN_CACHE["token"])
    if cached_token and now < float(_TOKEN_CACHE["expires_at"]) - 30.0:
        return cached_token

    req = urllib.request.Request(
        METADATA_TOKEN_URL,
        headers={"Metadata-Flavor": "Google"},
        method="GET",
    )
    data = read_bounded_json(req, timeout=timeout, max_bytes=MAX_METADATA_BYTES)
    token = str(data.get("access_token", "")).strip()
    expires_in = float(data.get("expires_in", 300))
    if not token:
        raise RuntimeError("Token OAuth2 Metadata Server vide.")
    _TOKEN_CACHE["token"] = token
    _TOKEN_CACHE["expires_at"] = now + max(60.0, expires_in)
    return token
