"""Render public product copy at the server, using the same text as the UI."""
import json
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
@lru_cache(maxsize=1)
def content():
    return json.loads((ROOT/'scripts/website_content.json').read_text())
@lru_cache(maxsize=1)
def translations():
    return json.loads((ROOT/'static/i18n/en.json').read_text())['app']['v4']
def apply_public_content(soup,root,path):
    if path not in ('/','/nedir','/analysis','/pricing','/rehber','/rehber/oran-analizi','/rehber/para-hareketi','/rehber/canli-oran-takibi'):
        return
    words=content()['words']
    def node(tag,key,cls=None):
        e=soup.new_tag(tag)
        if cls:e['class']=cls
        e['data-v13']=key;e['data-no-i18n']='1';e.string=words[key][1]
        return e
    def bind(e,key):
        if e:
            for a in ('data-i18n','data-i18n-html','data-v9','data-v10','data-v6word','data-v8-label'):
                e.attrs.pop(a,None)
            e['data-v13']=key;e['data-no-i18n']='1';e.string=words[key][1]
    if path=='/analysis':
        main=root.select_one('#mainView')
        if main:
            directory=soup.new_tag('div',id='sxf-engines');directory['class']='v6-engine-directory'
            engines=content()['engines'];tr=translations()
            for category in dict.fromkeys(e[3] for e in engines):
                section=soup.new_tag('section');section['class']='v6-engine-group'
                title=soup.new_tag('h3');title['class']='v6-engine-category';title['data-v6translation']='app.v4.'+category;title.string=tr.get(category,category)
                section.append(title)
                for code,name,key,cat in engines:
                    if cat!=category:continue
                    row=soup.new_tag('div');row['class']='v6-engine-row'
                    label=soup.new_tag('span');label['class']='v6-engine-code';label.string=code
                    detail=soup.new_tag('div');strong=soup.new_tag('strong');strong.string=name
                    desc=soup.new_tag('p');desc['data-v6translation']='app.v4.'+key;desc.string=tr.get(key,'')
                    detail.extend([strong,desc]);row.extend([label,detail]);section.append(row)
                directory.append(section)
            main.insert_before(directory)
            guide=soup.new_tag('section',id='signal-guide');guide['class']='v13-reading-note'
            guide.extend([node('h2','signalGuide'),node('p','signal1'),node('p','signal2'),node('p','limit')]);directory.insert_after(guide)
    config={
      '/rehber/oran-analizi':('odds','oddsIntro',[['oddsIntro'],['oddsRead','oddsExample'],['odds3','limit']]),
      '/rehber/para-hareketi':('money','moneyIntro',[['moneyIntro','moneyRead','moneyExample'],['money2','limit']]),
      '/rehber/canli-oran-takibi':('live','liveIntro',[['live1'],['live2'],['live3','limit']])
    }.get(path)
    if config:
        bind(root.select_one('.page-hero h1'),config[0]);bind(root.select_one('.page-hero .hero-desc'),config[1])
        for sec,keys in zip(root.select('.guide-section'),config[2]):
            header=sec.select_one('.guide-section-header')
            if not header:continue
            header.extract();sec.clear();sec.append(header)
            for k in keys:
                p=node('p',k)
                if k.endswith('Example'):
                    box=soup.new_tag('div');box['class']='v13-example';box.extend([node('h3','example'),p]);sec.append(box)
                else:sec.append(p)
    if path=='/':
        graph=[{'@type':'WebSite','name':'SmartXFlow','url':'https://smartxflow.com/'},{'@type':'SoftwareApplication','name':'SmartXFlow','applicationCategory':'BusinessApplication','operatingSystem':'Web','url':'https://smartxflow.com/','description':'Football market data analysis: money flow, odds movements and independent signal engines.'}]
        script=soup.new_tag('script',type='application/ld+json');script.string=json.dumps({'@context':'https://schema.org','@graph':graph});soup.head.append(script)
