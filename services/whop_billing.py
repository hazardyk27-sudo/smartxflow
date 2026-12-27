"""SmartXFlow hosted checkout and signed membership events (server only)."""
import base64
import hashlib
import hmac
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from uuid import UUID
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
import httpx

ACCOUNT = "biz_szAeCaaB91ZFIZ"
API = "https://api.whop.com/api/v1"
VERSION = "2026-12-16-2"
NIGHT = "core-night"
PLANS = {
    NIGHT: ("plan_sSPWoxypSXtdD", "prod_B5VpStMEhwRQO", "core", "3.99"),
    "core-monthly": ("plan_O40lmkoxnapsa", "prod_B5VpStMEhwRQO", "core", "19.90"),
    "core-annual": ("plan_PCPuEacXZAycZ", "prod_B5VpStMEhwRQO", "core", "199.00"),
    "pro-monthly": ("plan_E7yepC6wtObTJ", "prod_KIg5JVx086wc3", "pro", "29.90"),
    "pro-annual": ("plan_cWOqrRvdntpjS", "prod_KIg5JVx086wc3", "pro", "299.00"),
}
VARIANTS = {v[0]: v for v in PLANS.values()}

def _webhook_key():
    secret = os.environ.get("SXF_WHOP_WEBHOOK_SECRET", "")
    # Current Whop signing secrets are literal UTF-8 ws_ strings.
    if re.fullmatch(r"ws_[0-9a-fA-F]{64}", secret):
        return secret.encode("utf-8")
    # Explicit compatibility with standard-webhooks encoded legacy keys.
    if secret.startswith("whsec_"):
        key = base64.b64decode(secret[6:], validate=True)
        if len(key) >= 16:
            return key
    raise ValueError("invalid webhook signing key")

def configured():
    try:
        _webhook_key()
    except ValueError:
        return False
    return bool(os.environ.get("SXF_WHOP_API_KEY") and len(os.environ.get("SXF_WHOP_BINDING_SECRET", "")) >= 32)

def checkout_enabled():
    return os.environ.get("SXF_WHOP_CHECKOUT_ENABLED") == "1" and configured()

def _binding(user_id):
    return hmac.new(os.environ["SXF_WHOP_BINDING_SECRET"].encode(), user_id.encode(), hashlib.sha256).hexdigest()

def night_window(now=None):
    local = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/Istanbul"))
    return 3 <= local.hour < 8

def night_enabled():
    return checkout_enabled() and os.environ.get("SXF_WHOP_NIGHT_ENABLED") == "1"

def create_checkout(user_id, selection):
    if selection == NIGHT and not (night_enabled() and night_window()):
        raise ValueError("night sales closed")
    if not checkout_enabled() or selection not in PLANS:
        raise ValueError("checkout unavailable")
    user_id = str(UUID(user_id))
    variant = PLANS[selection][0]
    response = httpx.post(API + "/checkout_configurations", headers={
        "Authorization": "Bearer " + os.environ["SXF_WHOP_API_KEY"],
        "Api-Version-Date": VERSION,
    }, json={
        "variant_id": variant, "mode": "payment",
        "metadata": {"customer_id": user_id, "sxf_binding": _binding(user_id)},
        "redirect_url": "https://smartxflow.com/account",
    }, timeout=12, follow_redirects=False)
    response.raise_for_status()
    url = response.json()["purchase_url"]
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "whop.com" or not parsed.path.startswith("/checkout/"):
        raise ValueError("invalid checkout destination")
    return url

def _date(value):
    if not isinstance(value, str):
        raise ValueError("invalid date")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timezone required")
    return result.astimezone(timezone.utc)

def _reject_webhook(reason):
    # Fixed reason codes only: never log payloads, signatures, credentials or identifiers.
    logging.getLogger(__name__).warning("Whop webhook rejected: %s", reason)
    raise ValueError(reason)

def verify_event(raw, headers, now=None):
    """Standard Webhooks verification; strict body, timestamp and account pin."""
    key = _webhook_key()
    event_id = headers.get("webhook-id", "")
    stamp = headers.get("webhook-timestamp", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", event_id) or not stamp.isdigit():
        _reject_webhook("invalid webhook headers")
    if abs((time.time() if now is None else now) - int(stamp)) > 300:
        _reject_webhook("stale webhook")
    expected = base64.b64encode(hmac.new(key, event_id.encode()+b"."+stamp.encode()+b"."+raw, hashlib.sha256).digest()).decode()
    if not any(hmac.compare_digest(x, "v1,"+expected) for x in headers.get("webhook-signature", "").split()):
        _reject_webhook("invalid signature")
    event = json.loads(raw)
    if not isinstance(event, dict):
        _reject_webhook("invalid webhook body")
    if event.get("id") != event_id:
        _reject_webhook("event id mismatch")
    if event.get("account_id") != ACCOUNT:
        _reject_webhook("account id mismatch")
    if event.get("api_version_date") != VERSION:
        _reject_webhook("api version mismatch")
    return event

def membership_record(event):
    if event.get("type") not in ("membership.updated", "membership.activated"):
        return None
    data = event["data"]
    if not isinstance(data, dict):
        _reject_webhook("invalid membership")
    if data.get("account", {}).get("id") != ACCOUNT:
        _reject_webhook("unexpected account")
    metadata = data.get("metadata") or {}
    if not metadata.get("customer_id") or not metadata.get("sxf_binding"):
        return None
    user_id = str(UUID(metadata["customer_id"]))
    if not hmac.compare_digest(str(metadata["sxf_binding"]), _binding(user_id)):
        _reject_webhook("invalid checkout binding")
    membership = data["id"]
    buyer = data.get("user_id")
    if not re.fullmatch(r"mem_[A-Za-z0-9_-]+", membership) or not isinstance(buyer, str) or not re.fullmatch(r"user_[A-Za-z0-9_-]+", buyer):
        _reject_webhook("invalid membership identity")
    variant = VARIANTS.get(data.get("variant_id"))
    valid = bool(variant and data.get("product_id") == variant[1])
    end = _date(data["current_period_end"]) if data.get("current_period_end") else None
    active = bool(valid and data.get("status") == "active" and end and data.get("collection_method") == "charge_automatically")
    updated = _date(data["updated_at"])
    return {
        "p_membership_id": membership, "p_user_id": user_id, "p_whop_user_id": buyer,
        "p_plan": variant[2] if valid else "core",
        "p_active": active, "p_expires_at": end.isoformat() if end else None,
        "p_source_updated_at": updated.isoformat(),
    }

def store_event(admin, record):
    if admin is None:
        raise RuntimeError("database unavailable")
    admin.rpc("sxf_apply_whop_membership", record).execute()

def effective_profile(admin, profile, user_id):
    """Never modify the existing license/profile row; overlay only active Whop grants."""
    if not profile or not configured() or profile.get("deleted_at"):
        return profile
    try:
        rows = admin.table("sxf_whop_memberships").select("plan,expires_at,active").eq("user_id", user_id).eq("active", True).execute().data or []
        now = datetime.now(timezone.utc)
        eligible = [r for r in rows if r.get("plan") in ("core", "pro") and _date(r["expires_at"]) > now]
        if not eligible:
            return profile
        grant = max(eligible, key=lambda r: (r["plan"] == "pro", _date(r["expires_at"])))
        legacy_end = profile.get("subscription_expires_at")
        legacy_active = profile.get("subscription_status") in ("active", "trial") and (not legacy_end or _date(legacy_end) > now)
        if legacy_active and (profile.get("plan") in ("pro", "premium") or grant["plan"] == "core"):
            return profile
        return dict(profile, plan=grant["plan"], subscription_status="active", subscription_expires_at=grant["expires_at"])
    except Exception:
        # A Whop outage must never alter legacy memberships or grant unverified access.
        return profile

def database_ready(admin):
    if admin is None:
        return False
    try:
        admin.table("sxf_whop_memberships").select("membership_id").limit(0).execute()
        return True
    except Exception:
        return False
