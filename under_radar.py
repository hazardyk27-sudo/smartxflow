"""UNDER RADAR V1: independent, prospective, first-qualification-only signal."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
import hashlib
import json
from league_averages import TR, instant, atomic_json

ENGINE = "UNDER_RADAR"
RULESET = "UNDER_RADAR_RESEARCH_V1"
ANCHORS = {16:20, 12:16, 8:12}
STATE = Path("/var/lib/smartxflow-under-radar")
SCHEMA = "UNDER_RADAR_CURRENT_V1"


def evaluate(current, previous, mean, n):
    if n < 10 or not mean.is_finite() or not 0 < mean <= 1000:
        return None
    if current is None:
        return None
    t, a, o, ids = current
    side = 0 if a[0] >= a[2] else 2
    amount = a[side]
    if not (D("1.40") <= o[side] <= 3 and amount >= 1000
            and amount >= 5*mean and amount >= D(".90")*sum(a)):
        return None
    if previous is None:
        return None
    pt, pa, po, pids = previous
    if not (pt < t and pa[side] >= 5*mean and pa[side] >= D(".70")*amount
            and pa[side] >= D(".90")*sum(pa)):
        return None
    return {"side":"1" if side==0 else "2","amount":str(amount),"odds":str(o[side]),
            "share":str(amount/sum(a)), "total":str(sum(a)),
            "prior_amount":str(pa[side]),"prior_share":str(pa[side]/sum(pa)),
            "prior_ratio":str(pa[side]/amount),"observed":t.isoformat(),
            "prior_observed":pt.isoformat(),"source_ids":ids,"prior_source_ids":pids}


def feed_item(r, settlement=None):
    ko=instant(r["kickoff"]); s=settlement or {}
    key=hashlib.sha256((ENGINE+"|"+r["uid"]+"|"+ko.isoformat()).encode()).hexdigest()
    result=s.get("outcome"); score=s.get("final_score")
    return {"id":int(key[:12],16),"uid":r["uid"],"engine":ENGINE,"market":"1X2",
        "home":r["home"],"away":r["away"],"league":r["league"],
        "kickoff_utc":ko.isoformat(),"day":ko.astimezone(TR).date().isoformat(),
        "selection":r["side"],"checkpoint":r["checkpoint"],"source_checkpoint":r["checkpoint"],
        "kind":"UNDER_RADAR","ruleset_status":"CURRENT","ruleset_version":RULESET,
        "selection_status":"ELIGIBLE","stage_status":"AS_RECORDED",
        "review_state":"VALID_PREMATCH_RECORD","valid_on_time":True,"is_replay":False,
        "observed_at":r["observed"],"recorded_at":r["recorded_at"],
        "odds":float(r["odds"]),"amount":float(r["amount"]),"share":100*float(r["share"]),
        "total_volume":float(r["total"]),"baseline":float(r["baseline"]),"baseline_n":r["baseline_n"],
        "multiple":float(D(r["amount"])/D(r["baseline"])),"prior_checkpoint":ANCHORS[r["checkpoint"]],
        "prior_amount":float(r["prior_amount"]),"prior_share_pct":100*float(r["prior_share"]),
        "prior_ratio_pct":100*float(r["prior_ratio"]),
        "result_state":"FT" if score and result in ("WIN","LOSS","DRAW") else "PENDING",
        "final_score":score,"outcome":("WIN" if result=="WIN" else "LOSS") if score and result in ("WIN","LOSS","DRAW") else None}


def publish(db, now, stats, status, state=STATE, results_state="ok"):
    db.execute("CREATE TABLE IF NOT EXISTS settlements(key TEXT PRIMARY KEY,payload TEXT NOT NULL,checked_at TEXT NOT NULL)")
    rows=[]
    for payload,settlement in db.execute("SELECT o.payload,s.payload FROM observations o LEFT JOIN settlements s ON o.key=s.key"):
        r=json.loads(payload)
        if r["state"]=="PASS" and instant(r["kickoff"])>=now-timedelta(days=46):
            rows.append(feed_item(r,json.loads(settlement) if settlement else None))
    atomic_json(state/"feed"/"current.json",{"schema":SCHEMA,"checked_at":now.isoformat(),"status":status,
        "items":rows,"fixtures":stats.get("fixtures"),"results_source_state":results_state},mode=0o640)


def merge_feed(result, first, state=STATE, now=None):
    now=now or datetime.now(timezone.utc)
    result["enabled_engines"]=list(dict.fromkeys([*result.get("enabled_engines",result["engines"]),ENGINE]))
    health={"status":"UNAVAILABLE","checked_at":None,"prospective_count":None}
    try:
        snap=json.loads((state/"feed"/"current.json").read_text())
        if snap["schema"]!=SCHEMA:raise ValueError("snapshot schema")
        checked=instant(snap["checked_at"]);start=date.fromisoformat(first);stop=start+timedelta(days=21)
        rows=[];uids=set()
        for r in snap["items"]:
            if (r["engine"]!=ENGINE or r["ruleset_version"]!=RULESET or r["is_replay"]
                or r["valid_on_time"] is not True or r["checkpoint"] not in ANCHORS
                or r["uid"] in uids or not 1.40<=r["odds"]<=3):
                raise ValueError("invalid prospective row")
            uids.add(r["uid"])
            if start<=date.fromisoformat(r["day"])<stop:rows.append(r)
        result["items"].extend(rows)
        result["items"].sort(key=lambda r:(r["kickoff_utc"],r["id"]))
        ok=timedelta(0)<=now-checked<=timedelta(minutes=12) and snap["status"]=="OK"
        health={"status":"OK" if ok else "STALE","checked_at":snap["checked_at"],"prospective_count":len(snap["items"])}
    except (OSError,KeyError,TypeError,ValueError,AttributeError):
        pass
    result["under_radar_health"]=health
    return result
