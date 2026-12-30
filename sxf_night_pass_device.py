"""Narrow, revocable Night Pass device authorization. Enrollment is server-issued."""
from pathlib import Path
from contextlib import closing
import hashlib
import os
import re
import secrets
import sqlite3
import time

COOKIE = "__Host-sxf-night-device"
DEVICE_SECONDS = 30 * 24 * 3600
ACTIVATION_SECONDS = 30 * 60
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")

def _digest(value):
    if not isinstance(value,str) or not TOKEN.fullmatch(value):
        return None
    return hashlib.sha256(value.encode("ascii")).hexdigest()

def _db():
    path = Path(os.environ.get("SXF_NIGHT_DEVICE_DB") or
                Path(__file__).resolve().parent / "data" / "night_pass_devices.sqlite3")
    # Only the service account may read this local credential store.
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    db = sqlite3.connect(path, timeout=5)
    db.execute("CREATE TABLE IF NOT EXISTS tokens (digest TEXT PRIMARY KEY, kind TEXT NOT NULL, expires INTEGER NOT NULL)")
    return db

def issue_activation():
    """Operator-only CLI, never exposed as a web endpoint."""
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with closing(_db()) as db, db:
        db.execute("DELETE FROM tokens WHERE expires<=? OR kind='activation'", (now,))
        db.execute("INSERT INTO tokens VALUES (?, 'activation', ?)", (_digest(token), now+ACTIVATION_SECONDS))
    return token

def activate(token):
    digest = _digest(token)
    if not digest: return None
    now = int(time.time())
    device = secrets.token_urlsafe(32)
    with closing(_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        changed = db.execute("DELETE FROM tokens WHERE digest=? AND kind='activation' AND expires>?", (digest,now)).rowcount
        if changed != 1:
            return None
        db.execute("INSERT INTO tokens VALUES (?, 'device', ?)", (_digest(device),now+DEVICE_SECONDS))
    return device

def trusted(token):
    digest = _digest(token)
    if not digest: return False
    try:
        with closing(_db()) as db:
            return db.execute("SELECT 1 FROM tokens WHERE digest=? AND kind='device' AND expires>?",
                              (digest,int(time.time()))).fetchone() is not None
    except (OSError,sqlite3.Error):
        return False

def revoke(token):
    digest = _digest(token)
    if not digest: return
    with closing(_db()) as db, db:
        db.execute("DELETE FROM tokens WHERE digest=? AND kind='device'",(digest,))

def set_cookie(response, token):
    response.set_cookie(COOKIE,token,max_age=DEVICE_SECONDS,secure=True,httponly=True,samesite="Strict",path="/")
    return response

def clear_cookie(response, token):
    try:
        revoke(token)
    except (OSError,sqlite3.Error):
        # Do not pretend revocation worked. Browser cookie is still removed.
        response.headers["X-Night-Device-Revoke"]="unavailable"
    response.delete_cookie(COOKIE,secure=True,httponly=True,samesite="Strict",path="/")
    return response

if __name__ == "__main__":
    print(issue_activation())
