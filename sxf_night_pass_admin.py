"""Read-only Night Pass membership reporting, with dedicated admin reauthentication."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from zoneinfo import ZoneInfo
import os
import re
from uuid import UUID
import time
import threading
import httpx
from flask import Blueprint, jsonify, render_template, render_template_string, session, redirect, request, make_response
from services import whop_billing
from sxf_admin_password_auth import is_secure_admin_session, signing_secret_configured
import sxf_night_pass_device as device
import sqlite3
import secrets

blueprint = Blueprint("sxf_night_pass_admin", __name__)
TZ = ZoneInfo("Europe/Istanbul")
PLAN = whop_billing.PLANS[whop_billing.NIGHT][0]
ACCOUNT = whop_billing.ACCOUNT
_cache_lock = threading.Lock()
_cache = None

def _now():
    return datetime.now(timezone.utc)

def _date(v):
    try:
        d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        return d.astimezone(TZ) if d.tzinfo else None
    except (TypeError, ValueError, AttributeError):
        return None

def _money(v):
    try:
        if isinstance(v, dict):
            if str(v.get("currency", "")).lower() != "eur":
                return None
            v = v.get("amount")
        d = Decimal(str(v))
        return d if d.is_finite() and d >= 0 else None
    except (InvalidOperation, ValueError, TypeError):
        return None

def _num(x):
    return float(round(x, 2))

def _get(client, path, params=None):
    r = client.get(whop_billing.API + path, params=params)
    r.raise_for_status()
    return r.json()

def _all(client, endpoint):
    result, seen, cursor = [], set(), None
    for _ in range(30):
        params = {"account_id": ACCOUNT, "variant_id": PLAN, "first": 100}
        if cursor: params["after"] = cursor
        doc = _get(client, endpoint, params)
        if not isinstance(doc.get("data"), list) or not isinstance(doc.get("page_info"), dict):
            raise ValueError("invalid pagination")
        for row in doc["data"]:
            if row.get("variant_id") != PLAN:
                raise ValueError("unexpected variant")
            if not row.get("id") or row["id"] in seen:
                raise ValueError("duplicate record")
            seen.add(row["id"]); result.append(row)
        if not doc["page_info"].get("has_next_page"):
            return result
        nxt = doc["page_info"].get("end_cursor")
        if not nxt or nxt == cursor: raise ValueError("incomplete pagination")
        cursor = nxt
    raise ValueError("pagination limit reached")

def _site_emails(admin, memberships):
    """Read only the exact site account linked by the signed Whop webhook."""
    if admin is None:
        return {}
    expected = {m["id"]: m.get("user_id") for m in memberships
                if isinstance(m.get("id"),str) and re.fullmatch(r"mem_[A-Za-z0-9_-]+",m["id"])}
    result = {}
    # Bound the query size; do not scan the customer directory or guess by name.
    ids = list(expected)
    for i in range(0,len(ids),50):
        batch = ids[i:i+50]
        links = admin.table("sxf_whop_memberships").select(
            "membership_id,user_id,whop_user_id").in_("membership_id",batch).execute().data or []
        linked = {}
        for link in links:
            mid = link.get("membership_id")
            if mid not in batch:
                continue
            if expected[mid] and link.get("whop_user_id") != expected[mid]:
                continue
            try:
                uid = str(UUID(str(link.get("user_id"))))
            except (ValueError,TypeError,AttributeError):
                continue
            linked[mid] = uid
        if not linked:
            continue
        profiles = admin.table("users").select("id,email,deleted_at").in_(
            "id",list(set(linked.values()))).execute().data or []
        emails = {str(u["id"]):u["email"].strip() for u in profiles
                  if u.get("id") and not u.get("deleted_at") and
                  isinstance(u.get("email"),str) and u["email"].strip()}
        result.update({mid:emails[uid] for mid,uid in linked.items() if uid in emails})
    return result

def fetch_snapshot():
    key = os.environ.get("SXF_WHOP_API_KEY")
    if not key: raise RuntimeError("Whop not configured")
    with httpx.Client(headers={"Authorization":"Bearer "+key,"Api-Version-Date":whop_billing.VERSION},
                      timeout=10, follow_redirects=False) as client:
        v = _get(client, "/variants/"+PLAN)
        members = _all(client, "/memberships")
        payments = _all(client, "/payments")
        report = build_report(v, members, payments)
        try:
            from services.auth_helpers import _get_admin_client
            site = _site_emails(_get_admin_client(), members)
        except Exception:
            # Site-profile lookup failure must not disrupt billing/renewal reporting.
            site = {}
        for row in report["members"]:
            row["site_email"] = site.get(row["id"])
        return report

def build_report(variant, memberships, payments, now=None):
    now = (now or _now()).astimezone(TZ)
    today = now.date()
    by_member = defaultdict(list)
    daily = defaultdict(Decimal)
    net_daily = defaultdict(Decimal)
    net_unknown = 0
    excluded = 0
    failed = 0
    for p in payments:
        if p.get("membership_id"): by_member[p["membership_id"]].append(p)
        if p.get("status") != "paid":
            failed += int(p.get("substatus") in ("failed","blocked","past_due","uncollectible"))
            continue
        paid = _date(p.get("paid_at"))
        gross, refund = _money(p.get("total")), _money(p.get("refunded_amount"))
        if not paid or str(p.get("currency","")).lower() != "eur" or gross is None or refund is None:
            excluded += 1; continue
        if p.get("substatus") in ("dispute_lost","resolution_lost","dispute_needs_response","dispute_under_review","resolution_under_review"):
            excluded += 1; continue
        daily[paid.date()] += max(Decimal(0), gross-refund)
        net = _money(p.get("amount_after_fees"))
        # Whop fee amount is used only for non-refunded payments; no guessed fees.
        if net is None or refund > 0:
            net_unknown += 1
        else:
            net_daily[paid.date()] += net
    recurring = variant.get("billing_type") == "renewal"
    interval = variant.get("billing_period")
    price = _money(variant.get("renewal_price")) if str(variant.get("currency","")).lower()=="eur" else None
    forecast = defaultdict(Decimal)
    rows = []
    unresolved = 0
    for m in memberships:
        related = sorted(by_member.get(m["id"],[]), key=lambda p:p.get("paid_at") or p.get("created_at") or "", reverse=True)
        user = m.get("user") if isinstance(m.get("user"),dict) else {}
        # Membership list may contain only user_id; linked payments carry the profile.
        member = m.get("member") if isinstance(m.get("member"),dict) else {}
        member_user = member.get("user") if isinstance(member.get("user"),dict) else {}
        profiles = [user, member_user] + [p["user"] for p in related if isinstance(p.get("user"),dict)]
        name = next((u.get("name") or u.get("username") for u in profiles if u.get("name") or u.get("username")),None)
        email = user.get("email") or member.get("email") or member_user.get("email") or next((p.get("customer_email") for p in related if p.get("customer_email")),None)
        status = m.get("status") or "unknown"
        cancel = m.get("cancel_at_period_end")
        stop_at = _date(m.get("cancels_at"))
        end = _date(m.get("current_period_end"))
        access_active = status in ("active","trialing") and bool(end and end > now)
        if status in ("canceled","cancelled","expired","completed"):
            renewal = "ended"
        elif cancel is True: renewal = "canceling"
        elif stop_at and stop_at <= now: renewal = "canceling"
        elif m.get("payment_collection_paused") is True: renewal = "paused"
        elif status == "past_due": renewal = "past_due"
        elif (recurring and access_active and cancel is False and m.get("collection_method")=="charge_automatically"):
            renewal = "active"
        else: renewal = "unknown"; unresolved += 1
        paid = [p for p in related if p.get("status")=="paid" and p.get("paid_at")]
        # The payer email comes from a completed payment linked to this exact membership,
        # not a profile address or an unrelated/failed checkout.
        payer_email = next((p.get("customer_email").strip() for p in paid
                            if isinstance(p.get("customer_email"),str) and p["customer_email"].strip()),None)
        renewals = sum(p.get("billing_reason")=="subscription_cycle" for p in paid)
        unknown_reasons = sum(p.get("billing_reason") in ("subscription","subscription_update",None) for p in paid)
        member_price = _money(m.get("renewal_price")) if m.get("renewal_price") is not None else price
        member_interval = m.get("billing_period_days") or interval
        if renewal=="active" and end and member_price is not None and isinstance(member_interval,int) and member_interval>0:
            t=end
            while t.date()<today+timedelta(days=30) and (not stop_at or t<stop_at):
                if t>=now: forecast[t.date()]+=member_price
                t+=timedelta(days=member_interval)
        rows.append(dict(id=m["id"],name=name,email=email,payer_email=payer_email,status=status,renewal=renewal,access_active=access_active,
                         renewals=renewals,unknown_reasons=unknown_reasons,paid_count=len(paid),
                         created_at=m.get("created_at"),end=m.get("current_period_end"),
                         canceled_at=m.get("canceled_at") or m.get("cancels_at"),next_payment=m.get("current_period_end") if renewal=="active" else None))
    def total(series,start,days):
        return _num(sum((series[start+timedelta(days=i)] for i in range(days)),Decimal(0)))
    return dict(as_of=now.isoformat(), price=_num(price) if price is not None else None, interval=interval,
        members=rows, active=sum(r["access_active"] for r in rows),
        renewing=sum(r["renewal"]=="active" for r in rows), canceling=sum(r["renewal"]=="canceling" for r in rows),
        ended=sum(r["renewal"]=="ended" for r in rows), failed=failed, unknown=unresolved,
        excluded=excluded, net_unknown=net_unknown,
        actual={str(n):total(daily,today-timedelta(days=n-1),n) for n in (1,7,30)},
        net={str(n):total(net_daily,today-timedelta(days=n-1),n) for n in (1,7,30)} if not net_unknown and not excluded else None,
        expected={str(n):total(forecast,today,n) for n in (1,7,30)} if price is not None and isinstance(interval,int) and interval>0 else None,
        history=[dict(day=(today-timedelta(days=i)).isoformat(),value=_num(daily[today-timedelta(days=i)])) for i in range(29,-1,-1)],
        future=[dict(day=(today+timedelta(days=i)).isoformat(),value=_num(forecast[today+timedelta(days=i)])) for i in range(30)])

def _identity_allowed():
    return signing_secret_configured() and (is_secure_admin_session(session) or device.trusted(request.cookies.get(device.COOKIE)))

def _allowed():
    return signing_secret_configured() and (session.get("admin_authenticated") is True or _identity_allowed())

def _report_for_session(data):
    if _identity_allowed():
        return {**data, "identity_visible": True}
    # Legacy admin sign-in uses a public-by-design anon key. Do not send
    # personally identifiable names, emails or provider membership IDs to it.
    fields = ("status", "renewal", "access_active", "renewals", "unknown_reasons",
              "paid_count", "created_at", "end", "canceled_at", "next_payment")
    rows = [{**{k:r.get(k) for k in fields}, "name":f"Üye {i}", "email":None, "payer_email":None, "site_email":None}
            for i,r in enumerate(data["members"],1)]
    return {**data,"members":rows,"identity_visible":False}

@blueprint.after_request
def no_cache(response):
    response.headers["Cache-Control"]="no-store, private"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    return response

@blueprint.route("/admin/night-pass",methods=["GET"])
def night_page():
    if not _allowed(): return redirect("/admin/login")
    return render_template("admin_night_pass.html")

@blueprint.route("/admin/night-pass/activate",methods=["GET","POST"])
def activate_device():
    if not signing_secret_configured():
        return jsonify(error="DEVICE_UNAVAILABLE"),503
    if request.method=="POST":
        if request.headers.get("Origin") not in ("https://smartxflow.com","https://www.smartxflow.com"):
            return jsonify(error="ORIGIN_REQUIRED"),403
        # The high-entropy, expiring, operator-issued one-time link is the authentication.
        payload=request.get_json(silent=True)
        if not isinstance(payload,dict):
            return jsonify(error="INVALID_ACTIVATION"),400
        try:
            token=device.activate(payload.get("token"))
        except (OSError,sqlite3.Error):
            return jsonify(error="DEVICE_UNAVAILABLE"),503
        if not token:
            return jsonify(error="ACTIVATION_EXPIRED"),400
        return device.set_cookie(jsonify(ok=True),token)
    if _identity_allowed(): return redirect("/admin/night-pass")
    nonce=secrets.token_urlsafe(18)
    html=render_template_string("""<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Night Pass cihaz aktivasyonu</title>
<style nonce="{{ nonce }}">body{font:16px system-ui;background:#111820;color:#eef3f8;max-width:540px;margin:70px auto;padding:24px}a{color:#71baff}button{padding:12px;font:inherit}p{line-height:1.6}</style>
<h1>Night Pass cihaz aktivasyonu</h1><p id="status">Güvenilir cihaz doğrulanıyor…</p>
<p>Bu cihazı etkinleştirmek için sana özel gönderilen tek kullanımlık bağlantıyı aç. Ek parola gerekmez.</p>
<button id="retry" hidden>Tekrar dene</button>
<script nonce="{{ nonce }}">
const status=document.getElementById('status'), retry=document.getElementById('retry');
const token=location.hash.slice(1);
async function activate(){
 if(!/^[A-Za-z0-9_-]{43}$/.test(token)){status.textContent='Bu cihaz henüz etkinleştirilmedi. Kişisel aktivasyon bağlantını aç.';return;}
 retry.hidden=true;
 try{
 const r=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token}),credentials:'same-origin',cache:'no-store'});
 if(r.ok){history.replaceState(null,'',location.pathname);location.replace('/admin/night-pass');return;}
 status.textContent=r.status===403?'Doğrulama isteği reddedildi. Bağlantıyı smartxflow.com adresinde aç.':r.status===400?'Aktivasyon bağlantısı kullanılmış veya süresi dolmuş.':'Aktivasyon şu an kullanılamıyor.';
 }catch{status.textContent='Bağlantı hatası.'}
 retry.hidden=false;
}
retry.onclick=activate;activate();
</script></html>""",nonce=nonce)
    response=make_response(html)
    response.headers["Content-Security-Policy"]="default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'nonce-"+nonce+"'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    return response

@blueprint.route("/api/admin/night-pass/report")
def report():
    global _cache
    if not _allowed(): return jsonify(error="ADMIN_REAUTH_REQUIRED"),403
    try:
        with _cache_lock:
            if _cache and time.monotonic()-_cache[0]<60: data=_cache[1]
            else:
                data=fetch_snapshot()
                _cache=(time.monotonic(),data)
        return jsonify(_report_for_session(data))
    except (httpx.HTTPError, ValueError, RuntimeError, TypeError, KeyError):
        return jsonify(error="WHOP_REPORT_UNAVAILABLE"),503
