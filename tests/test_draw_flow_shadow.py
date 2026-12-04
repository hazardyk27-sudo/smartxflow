from datetime import datetime,timedelta,timezone
from decimal import Decimal as D
from draw_flow_shadow import evaluate, replay
from scripts.draw_flow_prospective_shadow import candidate,pick_at

NOW=datetime(2026,12,4,10,tzinfo=timezone.utc)

def test_frozen_rule_and_missing_flow():
    current=(NOW,(D(8000),D(1000),D(1000)),(D('1.7'),D('3.7'),D('4.8')),(1,2,3))
    prev=(NOW-timedelta(hours=4),(D(4000),D(100),D(900)),(D('1.7'),D('3.7'),D('4.8')),(4,5,6))
    r=candidate(current,(12,prev))
    assert D(r["drawflow"])==D(".18")
    assert evaluate(r,D(2000),10)=="PASS"
    assert evaluate(r,D(2001),10)=="VOLUME_OR_SHARE_FAIL"
    assert evaluate(r,D(2000),9)=="INSUFFICIENT_LEAGUE_HISTORY"
    r["drawflow"]=".20001"
    assert evaluate(r,D(2000),10)=="DRAW_FLOW_FAIL"
    r["drawflow"]=None
    assert evaluate(r,D(2000),10)=="PASS_FLOW_UNVERIFIED"
    assert evaluate(r,D(2000),10,require_flow=True)=="FLOW_UNVERIFIED"
    r["favorite"]=False
    assert evaluate(r,D(2000),10)=="PRICE_OR_FAVORITE_FAIL"

def test_checkpoint_no_future_no_stale():
    groups={NOW+timedelta(seconds=1):("future",),NOW-timedelta(minutes=16):("stale",),NOW-timedelta(minutes=15):("valid",)}
    assert pick_at(groups,NOW)[1]=="valid"
    assert pick_at({NOW+timedelta(seconds=1):("future",)},NOW) is None

def test_replay_no_same_day_leak():
    base=dict(league="L",home="H",away="A",kickoff=NOW.isoformat(),total=100,observed=None)
    rows=[dict(base,uid=str(i)) for i in range(10)]
    r=dict(base,uid="x",total=500,observed=NOW.isoformat(),odds="1.8",side="1",share=".8",favorite=True,drawflow=".2")
    picks,_=replay({"2026-12-01":rows+[r],"2026-12-02":[dict(r,uid="y",total=700)]},{})
    assert len(picks)==1 and picks[0]["uid"]=="y"


def test_preview_replay_and_freshness(tmp_path):
    import json
    from draw_flow_preview import history_from_report, load_feed
    from league_averages import atomic_json
    row={"uid":"historical","kickoff":"2026-12-03T20:00:00+00:00","observed":"2026-12-03T12:00:00+00:00",
         "home":"Home","away":"Away","league":"L","side":"1","state":"PASS","odds":"1.8","share":".85",
         "total":5000,"baseline":1000,"baseline_n":12,"drawflow":".12","score":"1-1","outcome":"DRAW"}
    history_from_report({"picks":[row,{**row,"uid":"missing","state":"PASS_FLOW_UNVERIFIED","drawflow":None}],
        "last_day":"2026-12-03","summary":{"flow_unverified":1}},tmp_path)
    atomic_json(tmp_path/"current.json",{"schema":"DRAW_FLOW_CURRENT_V1","checked_at":NOW.isoformat(),"status":"OK","items":[]})
    value=load_feed("2026-12-01",tmp_path,NOW)
    assert len(value["items"])==1 and value["items"][0]["is_replay"]
    assert value["items"][0]["outcome"]=="LOSS"
    assert value["items"][0]["uid"]!="historical"
    assert value["draw_flow_health"]["prospective_count"]==0
    assert value["draw_flow_health"]["status"]=="OK"
    assert load_feed("2026-12-01",tmp_path,NOW+timedelta(minutes=13))["draw_flow_health"]["status"]=="STALE"


def test_settlement_separate_from_observation(tmp_path):
    import json, sqlite3
    from scripts.draw_flow_prospective_shadow import settle, publish
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE observations(key TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    row={"uid":"a","match_hash":"123456789abc","kickoff":(NOW-timedelta(hours=4)).isoformat(),
         "observed":(NOW-timedelta(hours=12)).isoformat(),"recorded_at":(NOW-timedelta(hours=11,minutes=50)).isoformat(),
         "home":"H","away":"A","league":"L","state":"PASS","side":"2","odds":"1.8","share":".8","total":"5000","baseline":"1000","baseline_n":12,"drawflow":".1"}
    original=json.dumps(row)
    db.execute("INSERT INTO observations VALUES (?,?)",("key",original))
    class Score:
        calls=0
        def _finished_results(self,items,fixtures):
            self.calls+=1
            items[0].update(result_state="FT",final_score="0-1",outcome="WIN")
            return "ok"
    source=Score()
    assert settle(db,NOW,source)=="ok"
    assert settle(db,NOW+timedelta(minutes=5),source)=="ok" and source.calls==1
    publish(db,NOW,{"fixtures":1},"OK",tmp_path)
    output=json.loads((tmp_path/"current.json").read_text())
    assert output["items"][0]["outcome"]=="WIN"
    assert "match_hash" not in output["items"][0] and "source_ids" not in output["items"][0]
    assert db.execute("SELECT payload FROM observations").fetchone()[0]==original


def test_production_feed_preserves_existing_and_excludes_replay(tmp_path):
    from draw_flow_preview import merge_production_feed, item
    from league_averages import atomic_json
    r={"uid":"a","kickoff":"2026-12-04T18:00:00+00:00","observed":NOW.isoformat(),"recorded_at":NOW.isoformat(),
       "home":"H","away":"A","league":"L","state":"PASS","side":"1","odds":"1.8","share":".85",
       "total":5000,"baseline":1000,"baseline_n":12,"drawflow":".12"}
    live=item(r);live["uid"]="a"
    old={"uid":"old","engine":"EKOL_3","kickoff_utc":"2026-12-04T17:00:00+00:00","id":1}
    def base():return {"engines":["EKOL_3"],"items":[dict(old)],"status":"ok"}
    out=merge_production_feed(base(),"2026-12-04",tmp_path,NOW)
    assert out["items"]==[old] and out["draw_flow_health"]["status"]=="UNAVAILABLE"
    atomic_json(tmp_path/"current.json",{"schema":"DRAW_FLOW_CURRENT_V1","checked_at":NOW.isoformat(),"status":"OK","items":[live],"unverified":0})
    out=merge_production_feed(base(),"2026-12-04",tmp_path,NOW)
    assert out["enabled_engines"]==["EKOL_3","5X_DRAW_FLOW"] and len(out["items"])==2
    assert out["items"][0]==old and out["items"][1]["uid"]=="a"
    assert merge_production_feed(base(),"2026-12-04",tmp_path,NOW+timedelta(minutes=13))["draw_flow_health"]["status"]=="STALE"
    live["is_replay"]=True
    atomic_json(tmp_path/"current.json",{"schema":"DRAW_FLOW_CURRENT_V1","checked_at":NOW.isoformat(),"status":"OK","items":[live],"unverified":0})
    out=merge_production_feed(base(),"2026-12-04",tmp_path,NOW)
    assert out["items"]==[old] and out["draw_flow_health"]["status"]=="UNAVAILABLE"
