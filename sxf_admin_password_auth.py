"""Shared admin email/password authentication; never accept a public API key."""
from __future__ import annotations

import hmac
import os
import time
import secrets
import threading

from werkzeug.security import check_password_hash

AUTH_MODE = "EMAIL_PASSWORD_V3"
MAX_AGE_SECONDS = 8 * 60 * 60


def configured_password_hash() -> str:
    supplied = os.environ.get("SXF_ADMIN_PASSWORD_HASH", "").strip()
    # Refuse plaintext and legacy SHA1/MD5. Werkzeug supports these KDF formats.
    if supplied.startswith("scrypt:") or supplied.startswith("pbkdf2:sha256:"):
        return supplied
    return ""


def configured_admin_email() -> str:
    email = os.environ.get("SXF_ADMIN_EMAIL", "").strip().lower()
    return email if "@" in email and len(email) <= 254 and not any(c.isspace() for c in email) else ""


def password_login_enabled() -> bool:
    return bool(configured_password_hash() and configured_admin_email())


def _credential_tag() -> str:
    return hmac.new(os.environ.get("SESSION_SECRET", "").encode(),
                    (configured_admin_email()+"\0"+configured_password_hash()).encode(),
                    "sha256").hexdigest()


def verify_admin_password(candidate: str) -> bool:
    stored = configured_password_hash()
    if not stored or not isinstance(candidate, str) or not candidate:
        return False
    try:
        return check_password_hash(stored, candidate)
    except (ValueError, TypeError):
        return False


def is_secure_admin_session(state) -> bool:
    if not password_login_enabled() or not signing_secret_configured():
        return False
    if state.get("admin_authenticated") is not True or state.get("sxf_admin_auth_mode") != AUTH_MODE:
        return False
    tag = state.get("sxf_admin_credential_tag")
    if not isinstance(tag,str) or not hmac.compare_digest(tag,_credential_tag()):
        return False
    try:
        age = time.time() - float(state.get("sxf_admin_login_at"))
    except (ValueError, TypeError):
        return False
    return 0 <= age <= MAX_AGE_SECONDS


# One password authentication at /admin/login, shared by privileged admin views.
_login_guard = threading.Lock()
_login_attempts = []


def signing_secret_configured():
    value = os.environ.get("SESSION_SECRET", "")
    return bool(value and value != "smartxflow-secret-key")


def admin_login_csrf(state):
    return state.setdefault("sxf_admin_login_csrf", secrets.token_urlsafe(32))


def authenticate_password_login(state, candidate, csrf, email=""):
    expected = state.get("sxf_admin_login_csrf", "")
    if not isinstance(csrf, str) or not csrf or not expected or not hmac.compare_digest(csrf, expected):
        return False
    if not signing_secret_configured() or not password_login_enabled():
        return False
    if not isinstance(candidate, str) or not 0 < len(candidate) <= 512:
        return False
    with _login_guard:
        now = time.monotonic()
        _login_attempts[:] = [t for t in _login_attempts if now - t < 300]
        if len(_login_attempts) >= 6:
            return False
        _login_attempts.append(now)
        email_ok = isinstance(email,str) and len(email)<=254 and hmac.compare_digest(email.strip().lower().encode(),configured_admin_email().encode())
        if not verify_admin_password(candidate) or not email_ok:
            return False
        _login_attempts.clear()
    for key in ("night_pass_auth_at", "night_pass_csrf", "sxf_admin_login_csrf",
                "sxf_capitale_archive_recent", "sxf_capitale_archive_csrf",
                "sxf_capitale_archive_unlocked", "sxf_capitale_archive_unlocked_at"):
        state.pop(key, None)
    state["admin_authenticated"] = True
    state["sxf_admin_auth_mode"] = AUTH_MODE
    state["sxf_admin_login_at"] = time.time()
    state["sxf_admin_credential_tag"] = _credential_tag()
    return True



def clear_admin_session(state):
    """Remove only admin credentials; leave normal customer login untouched."""
    for key in ("admin_authenticated", "sxf_admin_auth_mode", "sxf_admin_login_at",
                "sxf_admin_credential_tag", "night_pass_auth_at", "night_pass_csrf",
                "sxf_admin_login_csrf", "sxf_capitale_archive_recent",
                "sxf_capitale_archive_csrf", "sxf_capitale_archive_unlocked",
                "sxf_capitale_archive_unlocked_at"):
        state.pop(key,None)


def invalidate_legacy_admin_session(state):
    if state.get("admin_authenticated") and not is_secure_admin_session(state):
        clear_admin_session(state)
