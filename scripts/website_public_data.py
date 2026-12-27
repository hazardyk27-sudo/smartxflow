"""Bounded, read-only website presentation endpoints backed by local snapshots."""
import json,math
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from collections import defaultdict
from flask import jsonify
ENGINES={
 'EM':'EARLY_MONEY_CORE','EM2':'EARLY_MONEY_CORE_V2','V1':'1X2_CONCENTRATION_V1','V2':'1X2_CONCENTRATION_V2','HC':'HEAVY_1X2_CONCENTRATION','ST':'SURPRISE_TEAM','EK3':'EKOL_3','O2':'STABLE_OVER_2_5','PO':'PREMIUM_OVER_2_5','P70':'PREMIUM_OVER_MIN1_70','OVS':'OVER_STRONG','KG':'BTTS_YES'}
def read(name,schema):
    p=(Path('/var/lib/smartxflow-preview-league-refresh')/name if name=='performance.json' else Path('/var/lib/smartxflow-website-preview')/name)
    if p.stat().st_size>2_000_000:raise ValueError('snapshot too large')
    d=json.loads(p.read_text())
    if d.get('schema')!=schema:raise ValueError('snapshot schema')
    return d
def hero_snapshot():
    try:
        d=read('website-hero.json','SXF_WEBSITE_HERO_V1')
        now=datetime.now(timezone.utc);stamp=datetime.fromisoformat(d['captured_at']);d['stale']=not 0<=(now-stamp).total_seconds()<=900 or d['day']!=now.astimezone(ZoneInfo('Europe/Istanbul')).date().isoformat() or datetime.fromisoformat(d['match']['kickoff'])<=now or not 0<=(now-datetime.fromisoformat(d['history'][-1]['ScrapedAt'])).total_seconds()<=900
        return d
    except (OSError,ValueError,TypeError,KeyError):
        raise ValueError('real market export unavailable')
def get_performance():
    d=read('performance.json','SXF_LEAGUE_SIGNAL_PERFORMANCE_V1')
    fields=('signals','settled','wins','losses','pending','unverified')
    totals=defaultdict(lambda:{k:0 for k in fields})
    for row in d['leagues']:
        a=totals[row['engine']]
        for k in fields:
            n=row[k]
            if type(n)!=int or n<0:raise ValueError('invalid count')
            a[k]+=n
    out=[]
    for code,e in ENGINES.items():
        if e not in totals:continue
        v=totals[e]
        if v['wins']+v['losses']!=v['settled'] or v['settled']+v['pending']+v['unverified']!=v['signals']:raise ValueError('inconsistent aggregate')
        out.append({'code':code,**v})
    return {'first':d['archive_first_day'],'last':d['archive_last_day'],'items':out,'source':'canonical on-time eligible archive'}
def install(app):
    @app.get('/api/website/hero')
    def website_hero():
        try:return jsonify(hero_snapshot())
        except (OSError,ValueError,TypeError,KeyError):return jsonify({'history':[]}),503
    @app.get('/api/website/dropping')
    def website_dropping():
        try:return jsonify(read('website-alarms.json','SXF_WEBSITE_ALARMS_V1'))
        except (OSError,ValueError,TypeError,KeyError):return jsonify({'items':[],'captured_at':None}),503
    @app.get('/api/website/performance')
    def website_performance():
        try:return jsonify(get_performance())
        except (OSError,ValueError,TypeError,KeyError):return jsonify({'items':[]}),503
