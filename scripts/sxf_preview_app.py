"""Isolated UI preview. Never imports production app, DB clients or credentials."""
from pathlib import Path
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from flask import Flask, jsonify, render_template, request
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from league_averages import load_window

STATE = Path(os.environ.get("SXF_PREVIEW_STATE", "/var/lib/smartxflow-preview"))
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))

@app.context_processor
def assets():
    return {"asset_v": lambda name: str(int((ROOT / "static" / name).stat().st_mtime))}

@app.after_request
def headers(response):
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

@app.get("/")
@app.get("/app")
def index():
    page = render_template("index.html")
    page = re.sub(r"<!-- Google tag \(gtag\.js\) -->.*?</script>\s*<script>.*?</script>", "", page, count=1, flags=re.S)
    banner = """<div style="background:#23322b;color:#b2e8bc;text-align:center;padding:8px 12px;font:600 12px Inter,sans-serif">SXF PREVIEW — isolated test environment · League averages: real archived data · Match rows: demonstration only</div>"""
    page = re.sub(r"(<body\b[^>]*>)", lambda m:m[0]+banner, page, count=1)
    page = page.replace("</body>", """<script>window.addEventListener('load',()=>{if(new URLSearchParams(location.search).get('tab')==='leagues') {const b=document.querySelector('.market-tabs [data-league-open]');if(b)b.click();}});</script></body>""")
    return page

@app.get("/health")
def health():
    return jsonify(status="ok", mode="isolated-preview")

@app.get("/api/league-averages")
def league():
    try:
        return jsonify(load_window(request.args.get("window","90"), STATE))
    except ValueError:
        return jsonify(error="INVALID_WINDOW"),400
    except (OSError,KeyError,TypeError):
        return jsonify(error="LEAGUE_AVERAGES_UNAVAILABLE"),503

@app.get("/api/base-signals/feed")
def preview_draw_flow_feed():
    from draw_flow_preview import load_feed
    try:
        if request.args.get("days","21")!="21":
            raise ValueError("invalid window")
        first=request.args.get("start") or (datetime.now(timezone.utc).date()-timedelta(days=10)).isoformat()
        return jsonify(load_feed(first))
    except ValueError:
        return jsonify(error="INVALID_DATE_WINDOW"),400
    except (OSError,KeyError,TypeError):
        return jsonify(error="SIGNAL_DATA_UNAVAILABLE"),503

@app.get("/api/auth/session-status")
def session_status():
    return jsonify(status="ok",plan="pro",test_mode=False)

@app.get("/api/matches")
def matches():
    rows=[]
    for i,league in enumerate(("English Premier League","Belgian Pro League","German Bundesliga","Spanish La Liga")):
        details={"Odds1":1.65,"OddsX":3.9,"Odds2":5.2,"Amt1":4500,"AmtX":800,"Amt2":400,"Pct1":79,"PctX":14,"Pct2":7,"Volume":5700,
                 "OddsOver":1.9,"OddsUnder":2.1,"AmtOver":3200,"AmtUnder":2500,"PctOver":56,"PctUnder":44,
                 "OddsYes":1.8,"OddsNo":2.2,"AmtYes":3200,"AmtNo":2500,"PctYes":56,"PctNo":44}
        rows.append({"match_id":"preview-"+str(i),"match_id_hash":"preview-"+str(i),"league":league,
                     "home_team":"Demo Home "+str(i+1),"away_team":"Demo Away "+str(i+1),
                     "date":(datetime.now(timezone.utc)+timedelta(hours=8+i)).isoformat(),"details":details})
    return jsonify(matches=rows,total=len(rows),has_more=False,finished_scores={})

@app.get("/api/live/matches")
def live():
    return jsonify(matches=[])

@app.get("/api/<path:path>")
def read_only(path):
    # Deliberately no proxy or live account access. Only harmless stub responses.
    if path in ("favorites","favorites/bootstrap","favorite/all-counts"):
        return jsonify(favorites=[],counts={})
    if path in ("alarms/all","finished-scores"):
        return jsonify(alarms=[],scores={},matches=[])
    return jsonify(status="preview",matches=[],items=[],alarms=[],data=[],signals=[],counts={},success=True)

@app.route("/api/<path:path>",methods=["POST","PUT","PATCH","DELETE"])
def deny_write(path):
    return jsonify(error="PREVIEW_READ_ONLY"),405
