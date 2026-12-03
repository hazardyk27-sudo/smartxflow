"""Independent read-only freshness watch; never force-kill an unknown write."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests
from base_signal_engine.reader import SupabaseMoneywayReader

def health_level(snapshot_age, signal_age):
    age=max(snapshot_age,signal_age)
    return "CRITICAL" if age>=600 else "WARNING" if age>=360 else "OK"

def age_seconds(raw, now):
    at=datetime.fromisoformat(str(raw).replace("Z","+00:00"))
    if at.tzinfo is None or (at-now).total_seconds()>60:
        raise ValueError("invalid source clock")
    return max(0,int((now-at).total_seconds()))

def notify(message):
    token=os.environ.get("PAYMENT_BOT_TOKEN")
    chat=os.environ.get("PAYMENT_CHAT_ID")
    if not token or not chat:
        return False
    try:
        response=requests.post("https://api.telegram.org/bot"+token+"/sendMessage",
            data={"chat_id":chat,"text":message},timeout=10)
        return response.status_code==200 and response.json().get("ok") is True
    except Exception:
        return False

def main():
    now=datetime.now(timezone.utc)
    statefile=Path("/var/lib/smartxflow-prematch-health/state.json")
    try:
        state=json.loads(statefile.read_text())
    except (OSError,ValueError):
        state={}
    result={"checked_at":now.isoformat(),"level":"CRITICAL"}
    try:
        reader=SupabaseMoneywayReader(os.environ["SUPABASE_URL"],
            os.environ["SUPABASE_SERVICE_ROLE_KEY"],request_timeout_seconds=12)
        rows=reader._get("moneyway_snapshots",[("select","scraped_at_utc,fixture_uid"),
            ("order","scraped_at_utc.desc,id.desc"),("limit","1")])
        # Keep the engine reader's strict table allowlist unchanged. This
        # independent monitor has one fixed, read-only completion query.
        response=requests.get(reader._base+"/scraper_signal",headers=reader._headers,
            params={"select":"source,created_at,match_count,snapshot_count",
                    "signal_type":"eq.scrape_complete","order":"created_at.desc","limit":100},timeout=12)
        response.raise_for_status()
        signals=response.json()
        if not isinstance(signals,list):
            raise ValueError("invalid completion payload")
        from scheduled_scraper_legacy import _is_prematch_source
        signal=next(s for s in signals if _is_prematch_source(s.get("source","")) and
            int(s.get("snapshot_count") or 0)>0 and int(s.get("match_count") or 0)>0)
        if not rows or not rows[0].get("fixture_uid"):
            raise ValueError("missing source identity")
        sa=age_seconds(rows[0]["scraped_at_utc"],now)
        ca=age_seconds(signal["created_at"],now)
        result.update(level=health_level(sa,ca),snapshot_age_seconds=sa,
            completion_age_seconds=ca,latest_snapshot=rows[0]["scraped_at_utc"],
            latest_completion=signal["created_at"],snapshot_count=signal["snapshot_count"])
    except Exception as exc:
        result["error_type"]=type(exc).__name__
    level=result["level"]
    prior=state.get("last_delivered_level")
    elapsed=now.timestamp()-float(state.get("last_delivered_at",0))
    due=(level!="OK" and (level!=prior or elapsed>=1800)) or (level=="OK" and prior in ("WARNING","CRITICAL"))
    if due:
        ok=notify("SXF PREMATCH "+level+" | "+json.dumps(result,ensure_ascii=False))
        result["telegram_delivered"]=ok
        if ok:
            state.update(last_delivered_level=level,last_delivered_at=now.timestamp())
    state["latest"]=result
    tmp=statefile.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(statefile)
    print(json.dumps(result,sort_keys=True),flush=True)
    # The timer continues after failure, even when the scraper itself is blocked.
    return 0

if __name__=="__main__":
    raise SystemExit(main())
