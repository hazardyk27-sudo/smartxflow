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
