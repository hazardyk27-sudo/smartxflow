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
    assert valid_volume(cp(0,60),KO)==(0,80.5)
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
    assert out["90"][0]["checkpoints"]["0"] == {"mean_gbp":None,"n":0}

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
    assert tpl.index('class="matches-section"')<tpl.index('include "league_averages.html"')
    assert 'data-league-open' in tpl
    assert 'stopImmediatePropagation' in (ROOT/"static/js/league-averages.js").read_text()

def test_logo_allowlist():
    from urllib.parse import urlparse
    logos=json.loads((ROOT/"static/league-logos.json").read_text())
    assert "Belgian Pro League" in logos
    assert all(urlparse(x["url"]).scheme=="https" and urlparse(x["url"]).hostname in ("a.espncdn.com","r2.thesportsdb.com","www.thesportsdb.com") for x in logos.values())
