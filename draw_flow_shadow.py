"""5X DRAW FLOW research-only kernel and archive replay. No live DB or signal writes."""
from collections import defaultdict, deque
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
from pathlib import Path
from league_averages import (instant, money, valid_volume, head, get_bytes, decompress,
                             CAPITALE, atomic_json, read_cached_day, prune_cache)

RULESET = "5X_DRAW_FLOW_RESEARCH_V1"
MIN_SAMPLES = 10
D = Decimal
SIDES = ("1", "X", "2")


def observation(c, kickoff):
    try:
        q = c["markets"]["1X2"]
        t, target = instant(q["actual_at_utc"]), instant(c["target_at_utc"])
        h = c["t_minus_hours"]
        if q["status"] != "PRESENT" or target != kickoff - timedelta(hours=h):
            return None
        if t >= kickoff or not 0 <= (target-t).total_seconds() <= 900:
            return None
        a = tuple(money(q["data"][k]) for k in ("amt1","amtx","amt2"))
        if sum(a) <= 0:
            return None
        o = tuple(D(str(q["data"][k]).replace(",", "").strip()) for k in ("odds1","oddsx","odds2"))
        if any(not v.is_finite() or v <= 1 for v in o):
            return None
        return t, a, o
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError):
        return None


def features(record):
    ko = instant(record["kickoff_utc"])
    cps = {c["t_minus_hours"]: c for c in record["checkpoints"]}
    c8 = cps.get(8)
    if c8 is None:
        return None
    volume = valid_volume(c8, ko)
    if volume is None:
        return None
    current = observation(c8, ko)
    row = {"uid": record["fixture_uid"], "league": record["league"], "home": record["home"],
           "away": record["away"], "kickoff": ko.isoformat(), "total": volume[1],
           "result": record.get("result"), "observed": None}
    if current is None:
        return row
    t, amounts, odds = current
    side = 0 if amounts[0] >= amounts[2] else 2
    row.update(observed=t.isoformat(), odds=str(odds[side]), side=SIDES[side],
               share=str(amounts[side]/sum(amounts)), favorite=odds[side]<=min(odds),
               drawflow=None, prior_hour=None, prior_observed=None)
    for hour in range(11,21):
        prev = observation(cps[hour], ko) if hour in cps else None
        if prev is None or prev[0] >= t:
            continue
        row.update(prior_hour=hour, prior_observed=prev[0].isoformat())
        delta = tuple(x-y for x,y in zip(amounts,prev[1]))
        if min(delta) >= D("-0.01") and sum(delta)>0:
            row["drawflow"] = str(delta[1]/sum(delta))
        break
    return row


def evaluate(row, baseline, n, *, require_flow=False):
    """Historical rule; missing flow is explicit, never represented as measured zero."""
    if n < MIN_SAMPLES or baseline<=0:
        return "INSUFFICIENT_LEAGUE_HISTORY"
    if row.get("observed") is None:
        return "MISSING_T8"
    if D(str(row["total"])) < 5*baseline or D(row["share"]) < D(".80"):
        return "VOLUME_OR_SHARE_FAIL"
    if D(row["odds"]) < D("1.30") or not row["favorite"]:
        return "PRICE_OR_FAVORITE_FAIL"
    flow = row["drawflow"]
    if flow is None:
        return "FLOW_UNVERIFIED" if require_flow else "PASS_FLOW_UNVERIFIED"
    return "PASS" if D(flow)<=D(".20") else "DRAW_FLOW_FAIL"


def grade(row, result):
    if not result or result.get("final") is not True or str(result.get("status","")).lower() not in ("ft","finished","fulltime","full_time"):
        return None
    match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*",str(result.get("score")))
    if not match:
        return None
    h,a=map(int,match.groups())
    return "DRAW" if h==a else "WIN" if row["side"]==("1" if h>a else "2") else "LOSS"


def replay(days, overrides, window=90):
    seen=set(); past=defaultdict(deque); picks=[]; checks=defaultdict(int)
    for day, rows in sorted(days.items()):
        date_day=date.fromisoformat(day)
        today_rows=[]
        for r in rows:
            if r["uid"] in seen:
                continue
            seen.add(r["uid"]);today_rows.append(r)
            q=past[r["league"]]
            while q and q[0][0]<date_day-timedelta(days=window):
                q.popleft()
            n=len(q);mean=sum((v for _,v in q),D(0))/n if n else D(0)
            state=evaluate(r,mean,n)
            checks[state]+=1
            if state.startswith("PASS"):
                result=overrides.get(r["uid"],r.get("result"))
                picks.append({k:v for k,v in r.items() if k!="result"} | {"day":day,"baseline_n":n,
                             "baseline":float(mean),"multiple":float(D(str(r["total"]))/mean),
                             "state":state,"outcome":grade(r,result),
                             "score":result.get("score") if result and grade(r,result) else None})
        for r in today_rows:
            past[r["league"]].append((date_day,D(str(r["total"]))))
    return picks,dict(checks)


def report(picks):
    s=[r for r in picks if r["outcome"]]
    w=sum(r["outcome"]=="WIN" for r in s)
    return {"signals":len(picks),"settled":len(s),"wins":w,"draws":sum(r["outcome"]=="DRAW" for r in s),
            "defeats":sum(r["outcome"]=="LOSS" for r in s),"flow_unverified":sum(r["state"]=="PASS_FLOW_UNVERIFIED" for r in picks),
            "hit_pct":round(100*w/len(s),2) if s else None,
            "avg_odds":round(sum(float(r["odds"]) for r in s)/len(s),3) if s else None}


def run(state, seed=None, end=None):
    ref=head(CAPITALE,"main")
    index=json.loads(get_bytes(CAPITALE,ref,"archive/pratik_arsiv/index.json"))
    days={};keep=set()
    for entry in index["days"]:
        day=entry["date"]
        if end and day>end:
            continue
        digest=entry["checksums"]["checkpoints"]
        name=day+"-"+digest+".json"
        keep.add(name);file=state/"days"/name
        rows=read_cached_day(file,digest,1)
        if rows is None:
            path=f"archive/{day.replace('-', '/')}/05_pratik_arsiv/checkpoints.jsonl.gz"
            raw=None
            if seed and (seed/path).is_file():
                z=decompress((seed/path).read_bytes())
                if hashlib.sha256(z).hexdigest()==digest:raw=z
            if raw is None:raw=decompress(get_bytes(CAPITALE,ref,path))
            if hashlib.sha256(raw).hexdigest()!=digest:
                raise ValueError("archive checksum mismatch")
            lines=[l for l in raw.splitlines() if l.strip()]
            if len(lines)!=entry["fixtures"]:
                raise ValueError("archive row count mismatch")
            rows=[v for l in lines if (v:=features(json.loads(l))) is not None]
            atomic_json(file,{"version":1,"source_checksum":digest,"rows":rows})
        days[day]=rows
    overrides={}
    for name in ("settlement_backfill_2026-12-03.json","settlement_web_backfill_2026-12-03.json"):
        p=json.loads(get_bytes(CAPITALE,ref,"archive/pratik_arsiv/"+name))
        overrides.update({r["fixture_uid"]:r["result"] for r in p["records"]})
    picks,counts=replay(days,overrides)
    out={"ruleset":RULESET,"mode":"ARCHIVE_REPLAY_ONLY","source_commit":ref,
         "first_day":min(days),"last_day":max(days),"summary":report(picks),
         "through_dec1":report([r for r in picks if r["day"]<="2026-12-01"]),
         "strict_flow":report([r for r in picks if r["state"]=="PASS"]),
         "states":counts,"picks":picks}
    atomic_json(state/"report.json",out)
    prune_cache(state/"days",keep,r"\d{4}-\d{2}-\d{2}-[0-9a-f]{64}\.json")
    return out

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--state",type=Path,required=True)
    p.add_argument("--seed",type=Path)
    p.add_argument("--end")
    a=p.parse_args()
    r=run(a.state,a.seed,a.end)
    print(json.dumps({k:v for k,v in r.items() if k!="picks"},ensure_ascii=False))
