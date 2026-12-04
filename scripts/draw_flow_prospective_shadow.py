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
from league_averages import load_window, TR, atomic_json
from draw_flow_preview import PUBLIC, item
from base_signal_engine.feed import BaseSignalsFeed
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
        if str(UUID(r["fixture_uid"]))!=uid or r["market"]!="1X2" or not start<=t<=end or rid in seen:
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
        ("select","fixture_uid,home_team,away_team,league,kickoff_utc,match_id_hash"),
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
            or (target.astimezone(TR).date()-datetime.fromisoformat(snapshot["archive_last_day"]).date()).days>2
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
                    old=None
                    for h in HOURS:
                        anchor=ko-timedelta(hours=h)
                        stats["source_reads"]+=1
                        prev=pick_at(market_rows(reader,uid,anchor-timedelta(minutes=15),anchor),anchor)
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
                  "league":f["league"],"home":f["home_team"],"away":f["away_team"],"match_hash":f.get("match_id_hash"),
                  "baseline_n":n,"baseline":str(mean),"baseline_commit":snapshot["source_commit"],
                  "baseline_as_of":snapshot["as_of"],"baseline_updated_at":snapshot["updated_at_utc"],
                  "state":state,**row}
        db.execute("INSERT INTO observations(key,payload) VALUES (?,?)",(key,json.dumps(evidence,separators=(",",":"))))
        db.commit()
        stats["new"]+=1
        stats["pass"]+=int(state=="PASS")
        stats["unverified"]+=int(state=="PASS_FLOW_UNVERIFIED")
    return stats


def settle(db, now, source):
    """Bounded scoreboard enrichment; never rewrite an original observation."""
    db.execute("CREATE TABLE IF NOT EXISTS settlements(key TEXT PRIMARY KEY,payload TEXT NOT NULL,checked_at TEXT NOT NULL)")
    due=[]
    for key,payload,stored,checked in db.execute("SELECT o.key,o.payload,s.payload,s.checked_at FROM observations o LEFT JOIN settlements s ON o.key=s.key"):
        r=json.loads(payload)
        if r["state"]!="PASS" or not r.get("match_hash"):
            continue
        kickoff=_parse_time(r["kickoff"])
        if not timedelta(hours=3)<=now-kickoff<=timedelta(days=14):
            continue
        if checked and now-_parse_time(checked)<timedelta(minutes=30 if not stored or json.loads(stored).get("result_state")!="FT" else 1440):
            continue
        due.append((key,r,stored))
    due=due[:25]
    if not due:return "ok"
    fixtures={}; items=[]; keys={}
    for key,r,stored in due:
        # Multiple kickoffs for one UID are ambiguous, not safe to enrich together.
        if r["uid"] in fixtures:continue
        fixtures[r["uid"]]={"fixture_uid":r["uid"],"match_id_hash":r["match_hash"],"kickoff_utc":r["kickoff"],
                             "home_team":r["home"],"away_team":r["away"],"league":r["league"]}
        items.append({"uid":r["uid"],"market":"1X2","selection":r["side"]});keys[r["uid"]]=(key,stored)
    status=source._finished_results(items,fixtures)
    for r in items:
        key,old=keys[r["uid"]]
        value={k:r.get(k) for k in ("result_state","final_score","outcome")}
        if old and json.loads(old).get("result_state")=="FT" and value["result_state"]!="FT":
            value=json.loads(old)
        db.execute("INSERT INTO settlements VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload,checked_at=excluded.checked_at",
                   (key,json.dumps(value),now.isoformat()))
    db.commit()
    return status


def publish(db, now, stats, status, public, results_state="ok", private=False):
    db.execute("CREATE TABLE IF NOT EXISTS settlements(key TEXT PRIMARY KEY,payload TEXT NOT NULL,checked_at TEXT NOT NULL)")
    rows=[];unverified=0
    for payload,settlement in db.execute("SELECT o.payload,s.payload FROM observations o LEFT JOIN settlements s ON o.key=s.key"):
        r=json.loads(payload)
        if r["state"]=="PASS_FLOW_UNVERIFIED":unverified+=1
        if r["state"]=="PASS" and _parse_time(r["kickoff"])>=now-timedelta(days=46):
            value=item(r,settlement=json.loads(settlement) if settlement else None)
            if private:value["uid"]=r["uid"]
            rows.append(value)
    atomic_json(public/"current.json",{"schema":"DRAW_FLOW_CURRENT_V1","checked_at":now.isoformat(),
                "status":status,"items":rows,"unverified":unverified,"fixtures":stats.get("fixtures"),
                "results_source_state":results_state},mode=0o640 if private else 0o644)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--state",type=Path,default=STATE)
    p.add_argument("--baseline",type=Path,default=BASELINE)
    p.add_argument("--public",type=Path,default=PUBLIC)
    p.add_argument("--private-feed",action="store_true")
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
            results_state=settle(db,now,BaseSignalsFeed(os.environ["SUPABASE_URL"],os.environ["SUPABASE_SERVICE_ROLE_KEY"]))
            publish(db,now,result,"OK",a.public,results_state,private=a.private_feed)
        except Exception as exc:
            try:publish(db,now,{},"ERROR",a.public,"unavailable",private=a.private_feed)
            except Exception:pass
            print(json.dumps({"status":"SHADOW_ERROR","type":type(exc).__name__}),flush=True)
            raise SystemExit(2)
        finally:db.close()
        print(json.dumps({"status":"SHADOW_OK","at":now.isoformat(),**result}),flush=True)

if __name__=="__main__":main()
