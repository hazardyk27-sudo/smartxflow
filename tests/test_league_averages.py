import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from league_averages import (valid_volume, archive_rows, volume_aggregates,
    performance_aggregates, canonical_signals, load_window, atomic_json, SCHEMA)
ROOT=Path(__file__).resolve().parents[1]
KO=datetime(2026,12,1,20,tzinfo=timezone.utc)

def cp(h,lag=0,amount="£ 50.50"):
    target=KO-timedelta(hours=h)
    return {"t_minus_hours":h,"target_at_utc":target.isoformat(),"markets":{"1X2":{
        "status":"PRESENT","actual_at_utc":(target-timedelta(seconds=lag)).isoformat(),
        "data":{"amt1":amount,"amtx":"£ 10","amt2":"£ 20"}}}}

def test_checkpoint_exact_and_missing():
    assert valid_volume(cp(8,900),KO)==(8,80.5)
    assert valid_volume(cp(0,60),KO) is None
    assert valid_volume(cp(0,0),KO) is None
    assert valid_volume(cp(0,901),KO) is None
    for c in (cp(8,901),cp(8,-1),cp(8,0,"NaN"),cp(8,0,"-10"),cp(7)):
        assert valid_volume(c,KO) is None

def test_dedup_windows_and_null():
    row={"fixture_uid":"a","league":"L","kickoff_utc":KO.isoformat(),"checkpoints":[cp(8)]}
    rows=archive_rows((json.dumps(row)+"\n"+json.dumps(row)).encode())
    assert len(rows)==1
    out=volume_aggregates({"2026-11-01":rows,"2026-12-01":rows},date(2026,12,3))
    assert out["30"]==[]
    assert out["all"][0]["checkpoints"]["8"]=={"mean_gbp":80.5,"n":1}
    assert out["all"][0]["checkpoints"]["24"]=={"mean_gbp":None,"n":0}
    assert out["90"] == out["all"]
    assert "0" not in out["90"][0]["checkpoints"]

def test_performance_canonical_and_roi():
    sig={"event":"SIGNAL_RECORDED","event_id":1,"engine":"V1","fixture_uid":"a","league":"L","recorded_at":"2026-12-01T10:00:00Z","odds":1.8}
    st={"event":"SIGNAL_STATUS_OBSERVED","event_id":1,"valid_on_time":True,"selection_status":"ELIGIBLE","review_state":"VALID_PREMATCH_RECORD"}
    settle={"event":"SETTLEMENT_RECORDED","event_id":1,"outcome":"WIN","score_90m":"1-0"}
    corrected={**settle,"event":"SETTLEMENT_CORRECTED","outcome":"LOSS","score_90m":"1-1"}
    result=performance_aggregates(canonical_signals([sig,st,settle,corrected]))[0]
    assert (result["signals"],result["draws"],result["wins"],result["roi_pct"])==(1,1,0,-100)

def test_snapshot_and_invalid_window(tmp_path):
    v={"schema":SCHEMA,"source_commit":"a"*40,"updated_at_utc":KO.isoformat(),"as_of":"2026-12-03","archive_first_day":"2026-10-09","archive_last_day":"2026-12-03","archive_days":56,"checkpoint_hours":[24,12,8,4,1],"windows":{"30":[]}}
    atomic_json(tmp_path/"averages.json",v)
    assert load_window("30",tmp_path)["window_start"]=="2026-11-04"
    import pytest
    with pytest.raises(ValueError):load_window("../",tmp_path)

def test_ui_is_separate_and_nav_order():
    tpl=(ROOT/"templates/index.html").read_text()
    assert tpl.index('data-market="league_averages"')<tpl.index('data-market="live"')
    assert tpl.index('class="matches-section"')<tpl.index('include "partials/league_averages.html"')
    assert 'data-league-open' in tpl
    assert 'stopImmediatePropagation' in (ROOT/"static/js/league-averages.js").read_text()

def test_logo_allowlist():
    from urllib.parse import urlparse
    logos=json.loads((ROOT/"static/league-logos.json").read_text())
    assert "Belgian Pro League" in logos
    assert all(urlparse(x["url"]).scheme=="https" and urlparse(x["url"]).hostname in ("a.espncdn.com","r2.thesportsdb.com","www.thesportsdb.com") for x in logos.values())


def test_snapshot_memory_cache_and_atomic_invalidation(tmp_path, monkeypatch):
    import league_averages as m
    path=tmp_path/"averages.json"
    v={"schema":SCHEMA,"source_commit":"a"*40,"updated_at_utc":KO.isoformat(),
       "as_of":"2026-12-03","archive_first_day":"2026-10-09","archive_last_day":"2026-12-03",
       "archive_days":56,"checkpoint_hours":[24,12,8,4,1],"windows":{"90":[{"league":"A"}]}}
    atomic_json(path,v)
    original=m.json.load
    calls=[]
    def counted(*args,**kwargs):
        calls.append(1)
        return original(*args,**kwargs)
    monkeypatch.setattr(m.json,"load",counted)
    for _ in range(5):
        assert load_window("90",tmp_path)["leagues"]==[{"league":"A"}]
    assert len(calls)==1
    v["windows"]["90"]=[{"league":"B"}]
    atomic_json(path,v)
    assert load_window("90",tmp_path)["leagues"]==[{"league":"B"}]
    assert len(calls)==2


def test_signal_incremental_cache_and_failure_preserves_previous(tmp_path,monkeypatch):
    import league_averages as m
    import hashlib,gzip
    import pytest
    day="2026-12-01"
    root="learning_archive_data/signal_engine_performance"
    path=f"{root}/days/2026/12/01.jsonl.gz"
    sig={"event":"SIGNAL_RECORDED","event_id":1,"engine":"V1","fixture_uid":"a","league":"L","recorded_at":KO.isoformat(),"odds":1.8}
    st={"event":"SIGNAL_STATUS_OBSERVED","event_id":1,"valid_on_time":True,"selection_status":"ELIGIBLE","review_state":"VALID_PREMATCH_RECORD"}
    def payload(outcome):
        return gzip.compress(("\n".join(json.dumps(r) for r in [sig,st,{"event":"SETTLEMENT_RECORDED","event_id":1,"outcome":outcome,"score_90m":"1-1"}])+"\n").encode())
    def blob(raw):
        return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    raw=payload("WIN")
    state={"raw":raw,"sha":blob(raw),"calls":0}
    monkeypatch.setattr(m,"head",lambda *a:"a"*40)
    monkeypatch.setattr(m,"signal_blob_ids",lambda *a:{path:state["sha"]})
    def get(repo,ref,name):
        if name.endswith("index.json"):
            return json.dumps({"schema_version":"SXF_SIGNAL_PERFORMANCE_DAY_V1","days":{day:{}}}).encode()
        state["calls"]+=1
        return state["raw"]
    monkeypatch.setattr(m,"get_bytes",get)
    as_of=date(2026,12,3)
    a=m.refresh_performance(tmp_path,as_of)
    assert a["leagues"][0]["wins"]==1
    b=m.refresh_performance(tmp_path,as_of)
    assert a["leagues"]==b["leagues"] and state["calls"]==1
    state["raw"]=payload("LOSS");state["sha"]=blob(state["raw"])
    c=m.refresh_performance(tmp_path,as_of)
    assert c["leagues"][0]["losses"]==1 and state["calls"]==2
    assert len(list((tmp_path/"signal-days").glob("*.json")))==1
    old=(tmp_path/"performance.json").read_bytes()
    state["sha"]="f"*40
    with pytest.raises(ValueError,match="checksum mismatch"):
        m.refresh_performance(tmp_path,as_of)
    assert (tmp_path/"performance.json").read_bytes()==old


def test_bad_day_cache_rebuilds_and_prune_scoped(tmp_path):
    import league_averages as m
    file=tmp_path/("2026-12-01-"+"a"*64+".json")
    file.write_text("{bad")
    assert m.read_cached_day(file,"a"*64,2) is None
    atomic_json(file,{"version":2,"source_checksum":"a"*64,"rows":[]})
    assert m.read_cached_day(file,"a"*64,2)==[]
    unrelated=tmp_path/"keep.txt";unrelated.write_text("do not remove")
    m.prune_cache(tmp_path,set(),r"\d{4}-\d{2}-\d{2}-[0-9a-f]{64}\.json")
    assert not file.exists() and unrelated.exists()


def test_deploy_commands_exactly_allowlisted():
    sync=(ROOT/"deploy/sync_runtime_units.sh").read_text()
    policy=(ROOT/"deploy/sudoers-smartxflow-deploy").read_text()
    for name in ("smartxflow-league-averages.service","smartxflow-league-averages.timer"):
        assert name in sync
        assert f"/usr/bin/install -m 0644 /opt/smartxflow/deploy/systemd/{name} /etc/systemd/system/{name}" in policy
    assert "/bin/systemctl enable --now smartxflow-league-averages.timer" in policy
