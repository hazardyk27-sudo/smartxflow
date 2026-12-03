"""Bounded, read-only T-8 observation test. Private local journal, no production events."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
import argparse
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys
from uuid import UUID

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from base_signal_engine.reader import SupabaseMoneywayReader, _iso, _parse_time
from league_averages import load_window, TR
from draw_flow_shadow import RULESET, evaluate

HOURS=(11,12,14,16,18,20)
MAX_FIXTURES=25
MAX_ROWS=750
STATE=Path("/var/lib/smartxflow-draw-flow-shadow")
BASELINE=Path("/var/lib/smartxflow-preview-league-refresh")


def market_rows(reader, uid, start, end):
    rows=reader._get("moneyway_snapshots",[
        ("select","id,fixture_uid,market,selection,odds,volume,scraped_at_utc"),
        ("fixture_uid","eq."+uid),("market","eq.1X2"),
        ("scraped_at_utc","gte."+_iso(start)),("scraped_at_utc","lte."+_iso(end)),
        ("order","scraped_at_utc.asc,id.asc"),("limit",str(MAX_ROWS+1))])
    if len(rows)>MAX_ROWS:
        raise ValueError("source row cap")
    groups={};seen=set()
    for r in rows:
        t=_parse_time(r["scraped_at_utc"]);rid=r["id"]
        if str(UUID(r["fixture_uid"]))!=uid or not start<=t<=end or rid in seen:
            raise ValueError("source identity/time mismatch")
        seen.add(rid);groups.setdefault(t,[]).append(r)
    out={}
    for t,rs in groups.items():
        if len(rs)!=3 or {r["selection"] for r in rs}!={"1","X","2"}:
            continue
        q={r["selection"]:r for r in rs}
        try:
            a=tuple(D(str(q[k]["volume"])) for k in ("1","X","2"))
            o=tuple(D(str(q[k]["odds"])) for k in ("1","X","2"))
            if not all(x.is_finite() and x>=0 for x in a) or sum(a)<=0 or not all(x.is_finite() and x>1 for x in o):continue
        except (ValueError,ArithmeticError,TypeError):continue
        out[t]=(a,o,tuple(q[k]["id"] for k in ("1","X","2")))
    return out


def pick_at(groups, target):
    t=max((t for t in groups if target-timedelta(minutes=15)<=t<=target),default=None)
    return (t,*groups[t]) if t is not None else None


def candidate(current, previous=None):
    t,a,o,ids=current
    side=0 if a[0]>=a[2] else 2
    row={"observed":t.isoformat(),"source_ids":ids,"total":str(sum(a)),
         "odds":str(o[side]),"side":"1" if side==0 else "2",
         "share":str(a[side]/sum(a)),"favorite":o[side]<=min(o),"drawflow":None}
    if previous:
        h,(pt,pa,po,pids)=previous
        row.update(prior_hour=h,prior_observed=pt.isoformat(),prior_source_ids=pids)
        delta=tuple(x-y for x,y in zip(a,pa))
        if min(delta)>=D("-.01") and sum(delta)>0:
            row["drawflow"]=str(delta[1]/sum(delta))
    return row


def scan(reader, db, now, snapshot):
    # Five-minute timer, 10m ingestion grace, 15m overlap. Never emit for an old checkpoint.
    lo=now+timedelta(hours=8,minutes=-25);hi=now+timedelta(hours=8,minutes=-10)
    fixtures=reader._get("fixtures",[
        ("select","fixture_uid,home_team,away_team,league,kickoff_utc"),
        ("kickoff_utc","gte."+_iso(lo)),("kickoff_utc","lte."+_iso(hi)),
        ("order","kickoff_utc.asc,fixture_uid.asc"),("limit",str(MAX_FIXTURES+1))])
    if len(fixtures)>MAX_FIXTURES:
        raise ValueError("fixture fanout cap; incomplete scan refused")
    league={r["league"]:r["checkpoints"]["8"] for r in snapshot["leagues"]}
    stats={"fixtures":len(fixtures),"new":0,"pass":0,"unverified":0,"source_reads":1,"missing_t8":0}
    for f in fixtures:
        uid=str(UUID(f["fixture_uid"]));ko=_parse_time(f["kickoff_utc"])
        if not lo<=ko<=hi:raise ValueError("fixture time outside window")
        target=ko-timedelta(hours=8);key=uid+"|"+ko.isoformat()
        if db.execute("SELECT 1 FROM observations WHERE key=?",(key,)).fetchone():continue
        # No same-day/future archive data or stale baseline. Decisions only as of actual scan time.
        baseline=league.get(f["league"],{})
        if (snapshot["as_of"] >= target.astimezone(TR).date().isoformat()
            or snapshot["archive_last_day"] > snapshot["as_of"]
            or _parse_time(snapshot["updated_at_utc"])>now
            or (now-_parse_time(snapshot["updated_at_utc"]))>timedelta(hours=48)):
            raise ValueError("baseline cutoff/staleness invalid")
        n=baseline.get("n",0);mean=D(str(baseline.get("mean_gbp") or 0))
        row={"observed":None}
        if n>=10 and mean>0:
            stats["source_reads"]+=1
            current=pick_at(market_rows(reader,uid,target-timedelta(minutes=15),target),target)
            if current:
                row=candidate(current)
                if evaluate(row,mean,n)=="PASS_FLOW_UNVERIFIED":
                    # Only expensive history read for otherwise qualifying fixtures.
                    stats["source_reads"]+=1
                    history=market_rows(reader,uid,ko-timedelta(hours=20,minutes=15),ko-timedelta(hours=11))
                    old=None
                    for h in HOURS:
                        prev=pick_at(history,ko-timedelta(hours=h))
                        if prev is not None and prev[0]<current[0]:
                            old=(h,prev);break
                    row=candidate(current,old)
            else:
                stats["missing_t8"]+=1
                # Permit retry on next overlapping cycle; no false rejection from late ingestion.
                if now-target<timedelta(minutes=20):continue
        state=evaluate(row,mean,n)
        if state.startswith("PASS"):
            stats["source_reads"]+=1
            latest,_=reader.load_fixture(uid)
            if latest.kickoff_utc!=ko:raise ValueError("fixture kickoff changed")
        evidence={"ruleset":RULESET,"mode":"PROSPECTIVE_SHADOW_ONLY","uid":uid,
                  "kickoff":ko.isoformat(),"checkpoint_at":target.isoformat(),"recorded_at":now.isoformat(),
                  "league":f["league"],"home":f["home_team"],"away":f["away_team"],
                  "baseline_n":n,"baseline":str(mean),"baseline_commit":snapshot["source_commit"],
                  "baseline_as_of":snapshot["as_of"],"baseline_updated_at":snapshot["updated_at_utc"],
                  "state":state,**row}
        db.execute("INSERT INTO observations(key,payload) VALUES (?,?)",(key,json.dumps(evidence,separators=(",",":"))))
        db.commit()
        stats["new"]+=1
        stats["pass"]+=int(state=="PASS")
        stats["unverified"]+=int(state=="PASS_FLOW_UNVERIFIED")
    return stats


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--state",type=Path,default=STATE)
    p.add_argument("--baseline",type=Path,default=BASELINE)
    a=p.parse_args()
    if os.getenv("SXF_DRAW_FLOW_SHADOW_APPROVED")!="yes" or os.getenv("SXF_BASE_COMPOSITE_INDEX_VERIFIED")!="yes":
        p.error("explicit shadow approval and existing index verification required")
    a.state.mkdir(parents=True,exist_ok=True)
    with (a.state/"worker.lock").open("a") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        now=datetime.now(timezone.utc)
        db=sqlite3.connect(a.state/"observations.sqlite3",timeout=5)
        db.execute("CREATE TABLE IF NOT EXISTS observations(key TEXT PRIMARY KEY,payload TEXT NOT NULL)")
        reader=SupabaseMoneywayReader(os.environ["SUPABASE_URL"],os.environ["SUPABASE_SERVICE_ROLE_KEY"],request_timeout_seconds=10)
        try:
            result=scan(reader,db,now,load_window("90",a.baseline))
        except Exception as exc:
            print(json.dumps({"status":"SHADOW_ERROR","type":type(exc).__name__}),flush=True)
            raise SystemExit(2)
        finally:db.close()
        print(json.dumps({"status":"SHADOW_OK","at":now.isoformat(),**result}),flush=True)

if __name__=="__main__":main()
