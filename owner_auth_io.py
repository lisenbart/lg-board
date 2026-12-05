"""Owner (DL) cabinet auth — password and optional Google, separate from crew PINs.

Crew desks keep short PINs. When an owner password is set (or Google allowlist
is active with a Google client), the finance / DL door requires this layer.
Do not sprinkle password checks at finance API call sites — gate the finance
session at login instead.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SECRETS = DATA / "secrets"
OWNER_PATH = SECRETS / "owner.json"
OWNER_OAUTH_STATE = SECRETS / "owner_oauth_state.json"

# Stronger than desk PINs. Short secrets are refused.
MIN_PASSWORD_LEN = 10
PBKDF2_ROUNDS = 260_000
_LOCK = threading.Lock()

# Default Google identities that may open the DL desk when Google login is on.
DEFAULT_GOOGLE_EMAILS = (
    "dmytro@lisenbart.games",
    "lisenbart.games@gmail.com",
)

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_SCOPES = "openid email profile"


def _load() -> dict:
    try:
        raw = json.loads(OWNER_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raw = {}
    return raw if isinstance(raw, dict) else {}


def _save(data: dict) -> None:
    SECRETS.mkdir(parents=True, exist_ok=True)
    tmp = OWNER_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(OWNER_PATH)
    try:
        os.chmod(OWNER_PATH, 0o600)
    except OSError:
        pass


def _normalize_emails(rows) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in rows or []:
        email = str(raw or "").strip().lower()
        if not email or "@" not in email or email in seen:
            continue
        seen.add(email)
        out.append(email)
    return out


def ensure_owner() -> dict:
    """Load owner secrets; apply BOARD_OWNER_PASSWORD once when no hash exists."""
    with _LOCK:
        data = _load()
        emails = _normalize_emails(data.get("googleEmails") or DEFAULT_GOOGLE_EMAILS)
        data["googleEmails"] = emails
        boot = str(os.environ.get("BOARD_OWNER_PASSWORD") or "").strip()
        if boot and not str(data.get("passwordHash") or "").strip():
            if len(boot) >= MIN_PASSWORD_LEN:
                data["passwordHash"] = hash_password(boot)
                data["at"] = _utc()
                _save(data)
        elif not OWNER_PATH.exists():
            _save(data)
        return data


def _utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ROUNDS,
    )
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, encoded: str | None = None) -> bool:
    blob = str(encoded if encoded is not None else ensure_owner().get("passwordHash") or "")
    parts = blob.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        rounds = int(parts[1])
        salt = bytes.fromhex(parts[2])
        want = bytes.fromhex(parts[3])
    except (ValueError, TypeError):
        return False
    got = hashlib.pbkdf2_hmac("sha256", str(password or "").encode("utf-8"), salt, rounds)
    if len(got) != len(want):
        return False
    acc = 0
    for a, b in zip(got, want):
        acc |= a ^ b
    return acc == 0


def password_configured() -> bool:
    return bool(str(ensure_owner().get("passwordHash") or "").strip())


def google_emails() -> list[str]:
    return list(ensure_owner().get("googleEmails") or DEFAULT_GOOGLE_EMAILS)


def google_client_ready() -> bool:
    try:
        import drive_sync

        cid, secret = drive_sync.client_creds()
        return bool(cid and secret)
    except Exception:
        return False


def google_login_ready() -> bool:
    return google_client_ready() and bool(google_emails())


def owner_gate_on() -> bool:
    """When true, finance/DL login must pass password or Google — PIN alone is not enough.

    Only a configured password flips the gate. Google is an alternate unlock once the
    gate is on (and remains available as a convenience button whenever the client is ready).
    """
    return password_configured()


def status() -> dict:
    return {
        "gate": owner_gate_on(),
        "password": password_configured(),
        "google": google_login_ready(),
        "minPasswordLen": MIN_PASSWORD_LEN,
    }


def parse_password(raw) -> tuple[str | None, str]:
    password = str(raw or "")
    if not password:
        return None, "password required"
    if len(password) < MIN_PASSWORD_LEN:
        return None, f"password must be at least {MIN_PASSWORD_LEN} characters"
    if password.isdigit() and len(password) <= 8:
        return None, "use a real password, not the desk PIN"
    return password, ""


def set_password(password: str) -> str:
    password, err = parse_password(password)
    if err:
        return err
    with _LOCK:
        data = ensure_owner()
        data["passwordHash"] = hash_password(password)
        data["at"] = _utc()
        _save(data)
    return ""


def clear_password() -> None:
    with _LOCK:
        data = ensure_owner()
        data.pop("passwordHash", None)
        data["at"] = _utc()
        _save(data)


def password_unlocks(password: str) -> bool:
    if not password_configured():
        return False
    return verify_password(password)


def google_email_allowed(email: str) -> bool:
    want = str(email or "").strip().lower()
    return want in set(google_emails())


def begin_google_oauth(redirect_uri: str) -> str:
    import drive_sync

    cid, secret = drive_sync.client_creds()
    if not cid or not secret:
        raise RuntimeError("Put Google OAuth client JSON in data/secrets/google_client.json")
    state = secrets.token_urlsafe(24)
    SECRETS.mkdir(parents=True, exist_ok=True)
    OWNER_OAUTH_STATE.write_text(
        json.dumps({"state": state, "redirect_uri": redirect_uri, "at": _utc()}, indent=2) + "\n",
        encoding="utf-8",
    )
    q = urllib.parse.urlencode(
        {
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": GOOGLE_SCOPES,
            "access_type": "online",
            "include_granted_scopes": "true",
            "prompt": "select_account",
            "state": state,
        }
    )
    return f"{GOOGLE_AUTH_URL}?{q}"


def _form(url: str, fields: dict) -> dict:
    body = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url: str, token: str) -> dict:
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def finish_google_oauth(code: str, state: str) -> dict:
    """Exchange code → Google email. Caller creates the finance session."""
    try:
        pending = json.loads(OWNER_OAUTH_STATE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pending = {}
    if not pending or pending.get("state") != state:
        return {"error": "Google sign-in expired — try again"}
    import drive_sync

    cid, secret = drive_sync.client_creds()
    if not cid or not secret:
        return {"error": "Google OAuth client is missing"}
    redirect_uri = str(pending.get("redirect_uri") or "").strip()
    try:
        out = _form(
            GOOGLE_TOKEN_URL,
            {
                "client_id": cid,
                "client_secret": secret,
                "code": str(code or "").strip(),
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
        return {"error": f"Google token exchange failed: {e}"}
    access = str(out.get("access_token") or "").strip()
    if not access:
        return {"error": "Google did not return an access token"}
    try:
        info = _get_json(GOOGLE_USERINFO_URL, access)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as e:
        return {"error": f"Google profile failed: {e}"}
    email = str(info.get("email") or "").strip().lower()
    verified = bool(info.get("email_verified", True))
    try:
        OWNER_OAUTH_STATE.unlink()
    except OSError:
        pass
    if not email or not verified:
        return {"error": "Google did not return a verified email"}
    if not google_email_allowed(email):
        return {"error": "this Google account is not allowed for DL"}
    return {"ok": True, "email": email, "name": str(info.get("name") or "")}
