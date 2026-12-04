"""Bounded prospective UNDER RADAR read-only worker. No Supabase writes."""
import argparse, fcntl, json, os, sqlite3, sys
from datetime import datetime,timedelta,timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from base_signal_engine.reader import SupabaseMoneywayReader,_iso,_parse_time
from base_signal_engine.feed import BaseSignalsFeed
from league_averages import load_window,TR
from scripts.draw_flow_prospective_shadow import market_rows,pick_at,settle
from under_radar import ANCHORS,STATE,RULESET,evaluate,publish

MAX_FIXTURES=25

def init(db):
    db.execute("CREATE TABLE IF NOT EXISTS observations(key TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY)")
    db.commit()

def scan(reader,db,now,snapshot):
    updated=_parse_time(snapshot["updated_at_utc"])
    if not timedelta(0)<=now-updated<=timedelta(hours=48):
        raise ValueError("stale baseline")
    if snapshot["archive_last_day"]>snapshot["as_of"] or 16 not in snapshot["checkpoint_hours"]:
        raise ValueError("baseline cutoff/schema")
    league={r["league"]:r for r in snapshot["leagues"]}
    stats={"fixtures":0,"new":0,"source_reads":0,"missing":0}
    for h,prior_h in ANCHORS.items():
        lo=now+timedelta(hours=h,minutes=-25);hi=now+timedelta(hours=h,minutes=-10)
        fixtures=reader._get("fixtures",[("select","fixture_uid,home_team,away_team,league,kickoff_utc,match_id_hash"),
            ("kickoff_utc","gte."+_iso(lo)),("kickoff_utc","lte."+_iso(hi)),
            ("order","kickoff_utc.asc,fixture_uid.asc"),("limit",str(MAX_FIXTURES+1))])
        stats["source_reads"]+=1
        if len(fixtures)>MAX_FIXTURES:raise ValueError("fixture cap")
        stats["fixtures"]+=len(fixtures)
        for f in fixtures:
            uid=str(UUID(f["fixture_uid"]));ko=_parse_time(f["kickoff_utc"])
            if not lo<=ko<=hi:raise ValueError("fixture time outside window")
            if db.execute("SELECT 1 FROM observations WHERE key=?",(uid,)).fetchone():continue
            target=ko-timedelta(hours=h);day=target.astimezone(TR).date()
            key=uid+"|"+ko.isoformat()+"|"+str(h)
            if db.execute("SELECT 1 FROM attempts WHERE key=?",(key,)).fetchone():continue
            # Never use a baseline from the decision day or an outdated archive.
            if snapshot["as_of"]>=day.isoformat() or (day-datetime.fromisoformat(snapshot["archive_last_day"]).date()).days>2:
                stats["missing"]+=1;continue
            l=league.get(f["league"],{});b=l.get("checkpoints",{}).get(str(h),{})
            n=b.get("n",0);mean=D(str(l["checkpoint_sums_gbp"][str(h)]))/n if n else D(0);row=None
            if n>=10 and mean.is_finite() and 0<mean<=1000:
                stats["source_reads"]+=1
                cur=pick_at(market_rows(reader,uid,target-timedelta(minutes=15),target),target)
                if cur is None:
                    stats["missing"]+=1;continue
                _,a,o,_=cur;i=0 if a[0]>=a[2] else 2
                if D("1.40")<=o[i]<=3 and a[i]>=1000 and a[i]>=5*mean and a[i]>=D(".9")*sum(a):
                    anchor=ko-timedelta(hours=prior_h)
                    stats["source_reads"]+=1
                    prev=pick_at(market_rows(reader,uid,anchor-timedelta(minutes=15),anchor),anchor)
                    if prev is None:
                        stats["missing"]+=1;continue
                    row=evaluate(cur,prev,mean,n)
            if row:
                latest,match_hash=reader.load_fixture(uid)
                stats["source_reads"]+=1
                if latest.kickoff_utc!=ko or match_hash!=str(f.get("match_id_hash") or "").strip():raise ValueError("fixture identity changed")
                evidence={"ruleset":RULESET,"mode":"PROSPECTIVE","uid":uid,"kickoff":ko.isoformat(),
                    "checkpoint":h,"checkpoint_at":target.isoformat(),"recorded_at":now.isoformat(),
                    "home":f["home_team"],"away":f["away_team"],"league":f["league"],"match_hash":f.get("match_id_hash"),
                    "baseline_n":n,"baseline":str(mean),"baseline_commit":snapshot["source_commit"],
                    "baseline_as_of":snapshot["as_of"],"state":"PASS",**row}
                db.execute("INSERT INTO observations VALUES (?,?)",(uid,json.dumps(evidence)))
                stats["new"]+=1
            db.execute("INSERT INTO attempts VALUES (?)",(key,));db.commit()
    return stats

def main():
    p=argparse.ArgumentParser();p.add_argument("--state",type=Path,default=STATE)
    p.add_argument("--baseline",type=Path,default=Path("/var/lib/smartxflow-league-averages"))
    a=p.parse_args()
    if os.getenv("SXF_UNDER_RADAR_APPROVED")!="yes" or os.getenv("SXF_BASE_COMPOSITE_INDEX_VERIFIED")!="yes":
        p.error("explicit approval and existing index verification required")
    a.state.mkdir(parents=True,exist_ok=True)
    with (a.state/"worker.lock").open("a") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        now=datetime.now(timezone.utc);db=sqlite3.connect(a.state/"observations.sqlite3",timeout=5);init(db)
        try:
            reader=SupabaseMoneywayReader(os.environ["SUPABASE_URL"],os.environ["SUPABASE_SERVICE_ROLE_KEY"],request_timeout_seconds=10)
            stats=scan(reader,db,now,load_window("90",a.baseline))
            rs=settle(db,now,BaseSignalsFeed(os.environ["SUPABASE_URL"],os.environ["SUPABASE_SERVICE_ROLE_KEY"]))
            publish(db,now,stats,"OK",a.state,rs)
            print(json.dumps({"status":"UNDER_RADAR_OK",**stats}),flush=True)
        except Exception as exc:
            try:publish(db,now,{},"ERROR",a.state,"unavailable")
            except Exception:pass
            print(json.dumps({"status":"UNDER_RADAR_ERROR","type":type(exc).__name__}),flush=True)
            raise SystemExit(2)
        finally:db.close()
if __name__=="__main__":main()
