"""Verify Cursor Apps identity JWT (private/team publish gate).

Uses the same issuer/JWKS path as cursor/identity.js. Never log tokens.
"""
from __future__ import annotations

import os
import time
from typing import Any

import jwt
from jwt import PyJWKClient

_DEFAULT_ISSUER = "https://api.cursor.com/apps/identity"
_HEADER_V2 = "x-cursor-identity-v2"
_HEADER_V1 = "x-cursor-identity"
_jwk_clients: dict[str, PyJWKClient] = {}


def _issuer() -> str:
    return (os.environ.get("CURSOR_APP_IDENTITY_ISSUER") or _DEFAULT_ISSUER).rstrip("/")


def _app_id() -> str:
    return (os.environ.get("CURSOR_APP_ID") or "").strip()


def _header_get(headers, name: str) -> str:
    if headers is None:
        return ""
    if hasattr(headers, "get"):
        # email.message.Message / http.client style is case-insensitive
        got = headers.get(name) or headers.get(name.title()) or headers.get(name.lower())
        if got:
            return str(got).strip()
        # Node / dict of lists
        alt = headers.get(name.lower())
        if isinstance(alt, (list, tuple)) and alt:
            return str(alt[0]).strip()
    return ""


def _jwk_client(issuer: str) -> PyJWKClient:
    hit = _jwk_clients.get(issuer)
    if hit is not None:
        return hit
    client = PyJWKClient(f"{issuer}/keys", cache_keys=True, lifespan=300)
    _jwk_clients[issuer] = client
    return client


def verify_token(token: str) -> dict[str, Any]:
    """Return verified person claims or {verified: False, reason}."""
    raw = str(token or "").strip()
    if not raw:
        return {"verified": False, "reason": "missing_header"}
    app_id = _app_id()
    if not app_id:
        return {"verified": False, "reason": "app_id_unset"}
    issuer = _issuer()
    try:
        key = _jwk_client(issuer).get_signing_key_from_jwt(raw)
        claims = jwt.decode(
            raw,
            key.key,
            algorithms=["RS256"],
            audience=app_id,
            issuer=issuer,
            leeway=60,
            options={"require": ["exp", "iat", "sub"]},
        )
    except Exception:
        return {"verified": False, "reason": "bad_signature"}
    kind = str(claims.get("kind") or "person")
    if kind not in {"person", "key"}:
        return {"verified": False, "reason": "invalid_claims"}
    return {
        "verified": True,
        "kind": kind,
        "sub": str(claims.get("sub") or ""),
        "email": str(claims.get("email") or ""),
        "name": str(claims.get("name") or ""),
        "appVisibility": str(claims.get("app_visibility") or ""),
    }


# Cursor / board owner emails that may open the DL seat on the published app.
OWNER_EMAILS = {
    "dmytro@lisenbart.games",
    "lisenbart.games@gmail.com",
    "lisenbart@gmail.com",
}


def is_owner(person: dict[str, Any] | None) -> bool:
    if not person or person.get("kind") != "person":
        return False
    email = str(person.get("email") or "").strip().lower()
    return bool(email) and email in OWNER_EMAILS


def token_from_headers(headers) -> str:
    """Raw identity JWT from the gate, or empty. Never log the return value."""
    return _header_get(headers, _HEADER_V2) or _header_get(headers, _HEADER_V1)


def person_from_headers(headers) -> dict[str, Any] | None:
    """Verified Cursor person from request headers, or None."""
    token = token_from_headers(headers)
    got = verify_token(token)
    if not got.get("verified"):
        return None
    if got.get("kind") != "person":
        return None
    if not got.get("sub"):
        return None
    return got


def ready() -> bool:
    """True when the published host has identity env configured."""
    return bool(_app_id())
