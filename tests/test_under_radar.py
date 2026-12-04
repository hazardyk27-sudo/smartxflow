import json,sqlite3
from datetime import datetime,timedelta,timezone,date
from decimal import Decimal as D
from types import SimpleNamespace
import pytest
from under_radar import evaluate,merge_feed,publish,ENGINE
from scripts import under_radar_worker as w
from league_averages import archive_rows,volume_aggregates,atomic_json

NOW=datetime(2026,12,4,10,tzinfo=timezone.utc)
UID="bc30d4ec-c78c-4223-b802-fd4c6e0be2a9"
KO=NOW+timedelta(hours=16,minutes=-15)
def obs(t,amount,other,odds="1.40",side=2):
    a=(D(other)/2,D(other)/2,D(amount))
    o=(D("2.50"),D("2.10"),D(odds))
    if side==0:a=a[::-1];o=o[::-1]
    return t,a,o,(1,2,3)
def good():
    return obs(NOW,5000,500),obs(NOW-timedelta(hours=4),4500,400)
def test_exact_rule_boundary_and_nonfavorite():
    cur,prev=good()
    assert evaluate(cur,prev,D(900),10)["side"]=="2"
    assert evaluate(cur,prev,D(1000),10) is None # earlier amount below 5x
    assert evaluate(cur,prev,D(1001),10) is None
    assert evaluate(cur,prev,D(900),9) is None
    assert evaluate(obs(NOW,5000,500,"1.39"),prev,D(900),10) is None
    assert evaluate(obs(NOW,5000,500,"3.01"),prev,D(900),10) is None
    assert evaluate(obs(NOW,5000,500,"3.00"),prev,D(900),10)
    assert evaluate(cur,obs(NOW-timedelta(hours=4),4500,600),D(900),10) is None
    assert evaluate(cur,obs(NOW-timedelta(hours=4),3499,100),D(500),10) is None
    assert evaluate(cur,obs(NOW-timedelta(hours=4),4500,400,side=0),D(900),10) is None
    assert evaluate(cur,None,D(900),10) is None
    assert evaluate(cur,obs(NOW,4500,400),D(900),10) is None
    assert evaluate(obs(NOW,999,10),prev,D(100),10) is None
    assert evaluate(obs(NOW,5000,555),obs(NOW-timedelta(hours=4),5000,555),D(1000),10)
def snapshot():
    return {"updated_at_utc":(NOW-timedelta(hours=1)).isoformat(),"archive_last_day":"2026-12-03",
        "as_of":"2026-12-03","checkpoint_hours":[24,16,12,8,4,1],"source_commit":"a"*40,
        "leagues":[{"league":"L","checkpoints":{str(h):{"n":10,"mean_gbp":900} for h in (16,12,8)},
            "checkpoint_sums_gbp":{str(h):9000 for h in (16,12,8)}}]}
class Reader:
    def __init__(self):self.calls=0
    def _get(self,table,params):
        self.calls+=1
        q=dict((k,v) for k,v in params if k!="kickoff_utc")
        bounds=[v[4:] for k,v in params if k=="kickoff_utc"]
        from base_signal_engine.reader import _parse_time
        if _parse_time(bounds[0])<=KO<=_parse_time(bounds[1]):
            return [{"fixture_uid":UID,"kickoff_utc":KO.isoformat(),"league":"L","home_team":"H","away_team":"A","match_id_hash":"123456789abc"}]
        return []
    def load_fixture(self,uid):
        return SimpleNamespace(kickoff_utc=KO),"123456789abc"
def test_prospective_first_pick_and_feed(monkeypatch,tmp_path):
    db=sqlite3.connect(":memory:");w.init(db);reader=Reader()
    # T16 odds below minimum; T12 valid. Same fixture can qualify later.
    def markets(reader,uid,start,end):
        price="1.39" if end==KO-timedelta(hours=16) else "1.40"
        a,o,ids=obs(end,5000,500,price)[1:]
        return {end:(a,o,ids)}
    monkeypatch.setattr(w,"market_rows",markets)
    assert w.scan(reader,db,NOW,snapshot())["new"]==0
    assert w.scan(reader,db,NOW+timedelta(hours=4),snapshot())["new"]==1
    assert w.scan(reader,db,NOW+timedelta(hours=4,minutes=5),snapshot())["new"]==0
    assert w.scan(reader,db,NOW+timedelta(hours=8),snapshot())["new"]==0
    assert db.execute("SELECT count(*) FROM observations").fetchone()[0]==1
    row=json.loads(db.execute("SELECT payload FROM observations").fetchone()[0]);assert row["checkpoint"]==12
    publish(db,NOW+timedelta(hours=8),{},"OK",tmp_path)
    def base():return {"engines":["BASE"],"enabled_engines":["BASE","5X_DRAW_FLOW"],"items":[]}
    out=merge_feed(base(),"2026-12-04",tmp_path,NOW+timedelta(hours=8))
    assert out["enabled_engines"]==["BASE","5X_DRAW_FLOW",ENGINE]
    item=out["items"][0]
    assert item["uid"]==UID and item["odds"]==1.4 and item["checkpoint"]==12 and item["multiple"]==5000/900
    assert "source_ids" not in item and "match_hash" not in item
    snap=json.loads((tmp_path/"feed/current.json").read_text());snap["items"][0]["is_replay"]=True
    atomic_json(tmp_path/"feed/current.json",snap)
    assert merge_feed(base(),"2026-12-04",tmp_path,NOW)["items"]==[]
def test_stale_or_missing_t16_baseline():
    db=sqlite3.connect(":memory:");w.init(db);v=snapshot();v["checkpoint_hours"].remove(16)
    with pytest.raises(ValueError):w.scan(Reader(),db,NOW,v)
def test_t16_archive_aggregate():
    t=KO-timedelta(hours=16)
    r={"fixture_uid":UID,"league":"L","kickoff_utc":KO.isoformat(),"checkpoints":[{"t_minus_hours":16,"target_at_utc":t.isoformat(),"markets":{"1X2":{"status":"PRESENT","actual_at_utc":t.isoformat(),"data":{"amt1":"5","amtx":"10","amt2":"20"}}}}]}
    a=volume_aggregates({"2026-12-03":archive_rows(json.dumps(r).encode())},date(2026,12,3))["90"][0]
    assert a["checkpoints"]["16"]=={"n":1,"mean_gbp":35.0} and a["checkpoint_sums_gbp"]["16"]==35.0
