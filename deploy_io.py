"""Instant board deploy from a signed GitHub push webhook."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SECRET_PATH = ROOT / "data" / "secrets" / "deploy_hook.json"
UPDATE_SH = ROOT / "deploy" / "update.sh"
LOCK_PATH = Path("/tmp/lg-board-autodeploy.lock")
LOG_DIR = Path.home() / "lg-board-autodeploy-logs"

_LOCK = threading.Lock()
_PENDING = False


def load_secret() -> str:
    try:
        raw = json.loads(SECRET_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return ""
    if isinstance(raw, dict):
        return str(raw.get("secret") or raw.get("token") or "").strip()
    return ""


def save_secret(secret: str) -> Path:
    SECRET_PATH.parent.mkdir(parents=True, exist_ok=True)
    SECRET_PATH.write_text(
        json.dumps({"secret": str(secret or "").strip()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    try:
        os.chmod(SECRET_PATH, 0o600)
    except OSError:
        pass
    return SECRET_PATH


def verify_github_signature(secret: str, body: bytes, signature_header: str) -> bool:
    """GitHub X-Hub-Signature-256: sha256=<hex>."""
    secret = str(secret or "").strip()
    header = str(signature_header or "").strip()
    if not secret or not header.startswith("sha256="):
        return False
    want = header.split("=", 1)[1].strip().lower()
    got = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(got, want)


def verify_bearer_token(secret: str, header: str) -> bool:
    """Manual trigger: Authorization: Bearer <secret> or X-Board-Deploy-Token."""
    secret = str(secret or "").strip()
    raw = str(header or "").strip()
    if not secret or not raw:
        return False
    if raw.lower().startswith("bearer "):
        raw = raw[7:].strip()
    return hmac.compare_digest(secret, raw)


def should_deploy_payload(payload: dict | None) -> tuple[bool, str]:
    data = payload if isinstance(payload, dict) else {}
    if data.get("zen"):
        return False, "ping"
    ref = str(data.get("ref") or "").strip()
    if ref and ref != "refs/heads/studio":
        return False, f"skip {ref}"
    # Explicit studio push, or empty ref with token trigger.
    if ref == "refs/heads/studio" or not ref:
        return True, "studio"
    return False, "skip"


def _log(line: str) -> None:
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        path = LOG_DIR / f"{time.strftime('%Y%m%d', time.gmtime())}.log"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {line}\n")
    except OSError:
        pass
    print(f"[deploy] {line}", flush=True)


def run_update_now() -> int:
    """Run deploy/update.sh (same as ssh board-update)."""
    if not UPDATE_SH.is_file():
        _log("update.sh missing")
        return 127
    env = os.environ.copy()
    env.setdefault("HOME", str(Path.home()))
    # flock so timer + webhook never overlap
    with open(LOCK_PATH, "a+", encoding="utf-8") as lock_fh:
        try:
            import fcntl

            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            _log("skip — deploy already running")
            return 0
        except ImportError:
            pass
        _log("start update.sh")
        try:
            proc = subprocess.run(
                ["bash", str(UPDATE_SH)],
                cwd=str(ROOT),
                env=env,
                check=False,
            )
            code = int(proc.returncode or 0)
        except OSError as e:
            _log(f"update failed: {e}")
            return 1
        _log(f"update exit {code}")
        return code


def schedule_update(*, delay_sec: float = 0.8) -> bool:
    """Accept at most one queued deploy; run after the HTTP response can flush."""
    global _PENDING
    with _LOCK:
        if _PENDING:
            _log("already queued")
            return False
        _PENDING = True

    def _job() -> None:
        global _PENDING
        try:
            time.sleep(max(0.0, float(delay_sec)))
            run_update_now()
        finally:
            with _LOCK:
                _PENDING = False

    threading.Thread(target=_job, daemon=True).start()
    return True
