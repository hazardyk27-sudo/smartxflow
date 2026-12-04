"""Sanitized read-only preview feed; no database credentials or source identifiers."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from league_averages import TR, instant, atomic_json

PUBLIC = Path("/var/lib/smartxflow-draw-flow-public")
ENGINE = "5X_DRAW_FLOW"

def item(row, *, historical=False, settlement=None):
    kickoff=instant(row["kickoff"])
    observed=row["observed"]
    score=row.get("score") if historical else (settlement or {}).get("final_score")
    result=row.get("outcome") if historical else (settlement or {}).get("outcome")
    share=float(row["share"])
    key=hashlib.sha256((row["uid"]+"|"+kickoff.isoformat()).encode()).hexdigest()[:24]
    return {"id":int(key[:12],16),"uid":key,"home":row["home"],"away":row["away"],"league":row["league"],
        "kickoff_utc":kickoff.isoformat(),"day":kickoff.astimezone(TR).date().isoformat(),
        "engine":ENGINE,"market":"1X2","selection":row["side"],"checkpoint":8,"source_checkpoint":8,
        "kind":"DRAW_FLOW_T8","ruleset_status":"CURRENT","ruleset_version":"5X_DRAW_FLOW_RESEARCH_V1",
        "selection_status":"ELIGIBLE","stage_status":"AS_RECORDED",
        "review_state":"REPLAY" if historical else "VALID_PREMATCH_RECORD",
        "valid_on_time":not historical,"observed_at":observed,"recorded_at":None if historical else row["recorded_at"],
        "odds":float(row["odds"]),"amount":float(row["total"])*share,"share":share*100,
        "total_volume":float(row["total"]),"baseline":float(row["baseline"]),"baseline_n":row["baseline_n"],
        "multiple":float(row["total"])/float(row["baseline"]),"drawflow_pct":float(row["drawflow"])*100,
        "result_state":"FT" if score and result in ("WIN","DRAW","LOSS") else "PENDING",
        "final_score":score,"outcome":("WIN" if result=="WIN" else "LOSS") if score and result else None,
        "is_replay":historical,"shadow":True}

def history_from_report(report, public=PUBLIC):
    rows=[item(r,historical=True) for r in report["picks"] if r["state"]=="PASS"]
    atomic_json(public/"history.json",{"schema":"DRAW_FLOW_HISTORY_V1","through":report["last_day"],
        "items":rows,"excluded_unverified":report["summary"]["flow_unverified"]},mode=0o644)

def load_feed(first, public=PUBLIC, now=None):
    now=now or datetime.now(timezone.utc)
    today=now.astimezone(TR).date()
    start=date.fromisoformat(first)
    if start.isoformat()!=first or not today-timedelta(days=45)<=start<=today+timedelta(days=21):
        raise ValueError("date window")
    hist=json.loads((public/"history.json").read_text())
    live=json.loads((public/"current.json").read_text())
    if hist["schema"]!="DRAW_FLOW_HISTORY_V1" or live["schema"]!="DRAW_FLOW_CURRENT_V1":
        raise ValueError("invalid snapshot")
    # Prospective evidence takes precedence over retrospective examples.
    rows={r["uid"]:r for r in hist["items"]}
    rows.update({r["uid"]:r for r in live["items"]})
    stop=start+timedelta(days=21)
    items=[r for r in rows.values() if start<=date.fromisoformat(r["day"])<stop]
    last=instant(live["checked_at"])
    stale=(now-last)>timedelta(minutes=12) or live["status"]!="OK"
    return {"status":"ok","ruleset_mode":"CURRENT","enabled_engines":[ENGINE],"items":sorted(items,key=lambda r:(r["kickoff_utc"],r["uid"])),
        "draw_flow_health":{"status":"STALE" if stale else "OK","checked_at":live["checked_at"],
            "fixtures":live.get("fixtures"),"prospective_count":len(live["items"]),
            "unverified":live.get("unverified",0),"history_through":hist["through"]},
        "results_source_state":live.get("results_source_state","ok")}


PRIVATE = Path("/var/lib/smartxflow-draw-flow-shadow/feed")


def merge_production_feed(result, first, private=PRIVATE, now=None):
    """Append only recorded prospective PASS records behind existing PRO auth."""
    now=now or datetime.now(timezone.utc)
    # Preserve every existing motor and its ordering independently.
    result["enabled_engines"]=list(dict.fromkeys([*result["engines"], ENGINE]))
    health={"status":"UNAVAILABLE","checked_at":None,"prospective_count":None,"unverified":None}
    try:
        snap=json.loads((private/"current.json").read_text())
        if snap["schema"]!="DRAW_FLOW_CURRENT_V1":
            raise ValueError("invalid current snapshot")
        start=date.fromisoformat(first);stop=start+timedelta(days=21)
        checked=instant(snap["checked_at"])
        stale=not timedelta(0)<=now-checked<=timedelta(minutes=12) or snap["status"]!="OK"
        rows=[]
        for r in snap["items"]:
            if r["engine"]!=ENGINE or r["is_replay"] or not r["valid_on_time"]:
                raise ValueError("invalid prospective row")
            if start<=date.fromisoformat(r["day"])<stop:
                # The authenticated production feed shares physical UID with Base;
                # hashed preview identifiers never enter the live grouping.
                rows.append(r)
        result["items"].extend(rows)
        result["items"].sort(key=lambda r:(r["kickoff_utc"],r["id"]))
        health={"status":"STALE" if stale else "OK","checked_at":snap["checked_at"],
                "prospective_count":len(snap["items"]),"unverified":snap["unverified"]}
    except (OSError,KeyError,TypeError,ValueError,AttributeError):
        pass
    result["draw_flow_health"]=health
    result["draw_flow_production"]=True
    return result
