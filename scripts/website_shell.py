"""Single server-rendered website shell. Never applied to application routes."""
from bs4 import BeautifulSoup
from flask import render_template
from copy import copy
APP_PATHS={'/app','/poly','/status','/account'}
def is_app(path,args):
    return path in APP_PATHS or path.startswith('/match/') or (path=='/' and args.get('tab')=='leagues')
def apply_shell(raw,path):
    soup=BeautifulSoup(raw,'html.parser')
    body=soup.body
    if body is None:return raw
    source=BeautifulSoup(render_template('landing.html'),'html.parser')
    oldnav=body.select_one('nav.navbar')
    oldmenu=body.select_one('#mobileMenu')
    oldfooter=body.select_one('footer.footer')
    for item in (oldnav,oldmenu,oldfooter):
        if item:item.decompose()
    header=BeautifulSoup('''<nav class="navbar sxf-web-header" aria-label="Main navigation"><div class="navbar-inner sxf-shell-inner"><a href="/" class="nav-brand sxf-shell-brand" aria-label="SmartXFlow"><span>Smart</span><img src="/static/images/smartxflow_logo.png" alt="X"><span>Flow</span></a><div class="nav-links sxf-shell-nav"></div><div class="sxf-shell-actions"><select id="sxfStandaloneLanguage" class="sxf-shell-language" aria-label="Language" data-no-i18n="1"><option value="en">EN</option><option value="de">DE</option><option value="fr">FR</option><option value="nl">NL</option><option value="it">IT</option><option value="es">ES</option><option value="tr">TR</option></select><a class="sxf-shell-app" href="/app" data-i18n="nav.cta_app">Uygulamaya Git</a><button class="sxf-shell-toggle" type="button" aria-controls="mobileMenu" aria-expanded="false" aria-label="Menu"><span></span><span></span></button></div></div></nav>''','html.parser').nav
    menu=soup.new_tag('div',id='mobileMenu');menu['class']=['mobile-menu','sxf-shell-mobile'];menu['hidden']=''
    items=[('/','nav.home','Ana Sayfa'),('/nedir','nav.what','Nedir?'),('/#features','nav.features','Özellikler'),('/analysis',None,'Sinyal Motorları'),('/pricing','nav.packages','Paketler'),('/rehber','nav.guide','Rehber')]
    def navlink(href,key,label):
        a=soup.new_tag('a',href=href);a.string=label
        if key:a['data-i18n']=key
        else:a['data-v8-label']='signals'
        active=path==href or (href=='/rehber' and path.startswith('/rehber/'))
        if active:a['class']=['active'];a['aria-current']='page'
        return a
    for href,key,label in items:
        header.select_one('.sxf-shell-nav').append(navlink(href,key,label))
        menu.append(navlink(href,key,label))
    a=navlink('/app','nav.cta_app','Uygulamaya Git');a['class']=['sxf-shell-mobile-app'];menu.append(a)
    footer=copy(source.select_one('footer.footer'));footer['class']=['footer','sxf-web-footer']
    first=footer.select_one('.footer-row')
    for a in first.find_all('a',recursive=False):a.decompose()
    for href,key,label in items:first.append(navlink(href,key,label))
    first.append(navlink('/app','footer.app','Uygulama'))
    # Every public route gets the same shell, independent of legacy template markup.
    shell=soup.new_tag('div');shell['class']=['sxf-web-shell']
    content=soup.new_tag('div',id='sxf-page-content');content['class']=['sxf-page-content'];content['role']='main'
    # Preserve source page markup, IDs, controls and forms. Keep modal overlays and scripts outside the layout.
    for node in list(body.find_all(recursive=False)):
        if node.name in ('script','style','link') or node.get('id') in ('timeWarningOverlay','payModalOverlay','proGateOverlay'):continue
        content.append(node.extract())
    shell.append(header);shell.append(menu);shell.append(content);shell.append(footer);body.insert(0,shell)
    body['data-v8-shell']='website'
    if path=='/analysis':
        # Metadata for the public signal page.
        if soup.title:
            soup.title.attrs.pop('data-i18n',None)
            soup.title.string='Signal Engines | SmartXFlow'
        for meta in soup.select('meta[name="description"], meta[property="og:description"]'):
            meta['content']='Explore the independent SmartXFlow signal engines and how they evaluate recorded market data.'
            meta.attrs.pop('data-i18n-attr',None)
        for meta in soup.select('meta[property="og:title"],meta[name="twitter:title"]'):
            meta['content']='Signal Engines | SmartXFlow'
        pc=content.select_one('.page-content')
        if pc:
            oldtitle=pc.select_one('.page-title')
            oldsub=pc.select_one('.page-subtitle')
            # Public signal directory uses the same page header component as every other information page.
            intro=soup.new_tag('section');intro['class']=['page-hero','sxf-v8-signal-header']
            h=soup.new_tag('h1');h['data-v8-label']='signals';h.string='Sinyal Motorları'
            p=soup.new_tag('p');p['data-v8-label']='signalIntro';p.string='Maç öncesi piyasa hareketlerini inceleyen bağımsız sinyal motorları.'
            intro.append(h);intro.append(p);pc.insert_before(intro)
            # Original analyst information remains in its original section, after engine content.
            if oldtitle:oldtitle.name='h2'
    if path in ('/terms','/privacy','/cookies','/disclaimer'):
        legal=content.select_one('.legal-container')
        if legal and legal.h1:
            intro=soup.new_tag('section');intro['class']=['page-hero','sxf-v8-legal-header'];intro.append(legal.h1.extract());legal.insert_before(intro)
    # Public source metadata matches the new product positioning.
    meta_copy={
      '/':('SmartXFlow | Football Market Intelligence','Analyze football money flow, odds movements and independent match signals in one platform.'),
      '/nedir':('What is SmartXFlow? | SmartXFlow','Understand the football market analysis platform, its data and independent signal engines.'),
      '/analysis':('Signal Engines | SmartXFlow','Explore independent signal engines and their recorded market data methodology.'),
      '/pricing':('Plans & Pricing | SmartXFlow','Compare Core and Pro features, including market monitoring and Signal Engine access.'),
      '/rehber':('Market Data Guide | SmartXFlow','Learn about money flow, odds movements, in-play alerts and match signals.'),
      '/rehber/oran-analizi':('Odds Analysis | SmartXFlow','Understand the direction, timing and size of football odds changes.'),
      '/rehber/para-hareketi':('Money Flow | SmartXFlow','Learn to interpret recorded money distribution and volume.'),
      '/rehber/canli-oran-takibi':('In-play Tracking & Alerts | SmartXFlow','Understand market alerts and in-play data coverage.')}
    if soup.head:
        def meta(attr,key,value):
            e=soup.head.find('meta',attrs={attr:key})
            if not e:
                e=soup.new_tag('meta',attrs={attr:key});soup.head.append(e)
            e['content']=value;e.attrs.pop('data-i18n-attr',None)
        if path in meta_copy:
            title,description=meta_copy[path]
            if soup.title:
                soup.title.string=title;soup.title.attrs.pop('data-i18n',None)
            for attr,key,val in [('name','description',description),('property','og:title',title),('property','og:description',description),('name','twitter:title',title),('name','twitter:description',description)]:
                meta(attr,key,val)
            canonical=soup.head.find('link',rel='canonical')
            if not canonical:
                canonical=soup.new_tag('link',rel='canonical');soup.head.append(canonical)
            canonical['href']='https://smartxflow.com'+path
    if path=='/':
        for h in content.select('.hero-title-desktop,.hero-title-mobile'):
            h.clear();h.append('Every match has a market. We decode it.')
        for p in content.select('.hero-text .subtitle'):
            p.string='Analyze football money flow, odds movements and algorithmic signals in one platform.'
    from scripts.website_seo import apply_public_content
    apply_public_content(soup,content,path)
    return str(soup)
