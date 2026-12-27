(function(){
'use strict';
const path=location.pathname;
function initHero(){const host=document.querySelector('.hero-visual');if(!host)return;const card=document.createElement('article');card.className='v4-match';card.hidden=true;host.replaceChildren(card);}
function ready(){
 if(path==='/'&&!new URLSearchParams(location.search).has('tab'))initHero();
 if(document.body.dataset.sxfRedesign==='public'&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
  const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('v4-in');io.unobserve(e.target)}}),{threshold:.08});
  document.querySelectorAll('.feature-card,.alarm-card,.hub-card,.guide-section,.faq-item,.duo-panel,.statsBar,.why-feature,.adv-flow-item').forEach(e=>{if(e.getBoundingClientRect().top>innerHeight){e.classList.add('v4-motion');io.observe(e)}});
 }
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready);else ready();
})();

;
(function(){
'use strict';
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const diagrams=[
'<path class="trace" d="M25 124 L75 116 110 119 145 99 177 103 214 65 251 74 295 30" stroke="#4ade80" stroke-width="2.2" fill="none"/><path d="M25 124 L75 116 110 119 145 99 177 103 214 65 251 74 295 30 V140 H25Z" fill="#4ade80" opacity=".06"/><circle class="ping" cx="295" cy="30" r="15" fill="#4ade80"/><circle cx="295" cy="30" r="3" fill="#4ade80"/>',
'<path class="trace" d="M25 35 H70 L86 52 H132 L151 70 H193 L215 96 H250 L273 122 H295" stroke="#4ade80" stroke-width="2.2" fill="none"/><path d="M25 35 H70 L86 52 H132 L151 70 H193 L215 96 H250 L273 122 H295" stroke="#4ade80" opacity=".12" stroke-width="7" fill="none"/><circle cx="295" cy="122" r="3" fill="#4ade80"/>',
'<circle cx="160" cy="82" r="51" fill="none" stroke="#343934"/><circle cx="160" cy="82" r="34" fill="none" stroke="#343934"/><circle class="ping" cx="160" cy="82" r="40" fill="#4ade80"/><path class="trace" d="M22 82 H88 L106 58 121 107 145 38 160 82 H298" stroke="#4ade80" stroke-width="2" fill="none"/><circle cx="160" cy="82" r="4" fill="#4ade80"/>',
'<g transform="translate(30 27)"><rect width="260" height="29" y="0" fill="#161b17"/><rect width="95" height="29" fill="#3b82f6" opacity=".8"/><rect width="260" height="29" y="39" fill="#161b17"/><rect width="178" height="29" y="39" fill="#22c55e" opacity=".8"/><rect width="260" height="29" y="78" fill="#161b17"/><rect width="122" height="29" y="78" fill="#eab308" opacity=".8"/></g>',
'<path class="trace" d="M25 83H295" stroke="#4ade80" stroke-width="1.5"/>'+[25,79,133,187,241,295].map((x,i)=>'<circle cx="'+x+'" cy="83" r="'+(i===5?5:3)+'" fill="'+(i===5?'#4ade80':'#9aa49b')+'"/><path d="M'+x+' 69V57" stroke="#343934"/><path d="M'+(x-4)+' 112V102H'+(x+4)+'V112" fill="#272b27"/>').join(''),
[18,35,25,56,39,66,48,71,89,63,110,92,127].map((h,i)=>'<rect class="grow" x="'+(27+i*21)+'" y="'+(139-h)+'" width="12" height="'+h+'" rx="1" fill="#4ade80" opacity="'+(.24+i*.045)+'" style="transition-delay:'+i*35+'ms"/>').join('')
];
function enhance(){
 if(location.pathname==='/'&&!new URLSearchParams(location.search).has('tab')){
  const grid=document.querySelector('#cekirdek-ozellikler .features-grid');
  if(grid&&!grid.closest('.v5-feature-layout')){
   const layout=document.createElement('div');layout.className='v5-feature-layout';const nav=document.createElement('nav');nav.className='v5-feature-nav';nav.setAttribute('aria-label','Çekirdek özellikler');grid.before(layout);layout.append(nav,grid);
   const cards=[...grid.querySelectorAll('.feature-card')];
   cards.forEach((card,i)=>{card.id='v5-feature-'+(i+1);const copy=document.createElement('div');copy.className='v5-feature-copy';const ix=document.createElement('span');ix.className='v5-index';ix.textContent=String(i+1).padStart(2,'0');copy.append(ix);const icon=card.querySelector('.feature-icon');if(icon)icon.remove();while(card.firstChild)copy.append(card.firstChild);const diagram=document.createElement('div');diagram.className='v5-diagram';diagram.setAttribute('aria-hidden','true');diagram.innerHTML='<svg viewBox="0 0 320 164">'+diagrams[i%diagrams.length]+'</svg>';card.append(copy,diagram);const a=document.createElement('a');a.href='#'+card.id;const index=document.createElement('span');index.textContent=ix.textContent;a.append(index,document.createTextNode(copy.querySelector('h3').textContent));nav.append(a);if(i===0)a.classList.add('active');});
   if(reduced)cards.forEach(c=>c.classList.add('v5-visible','v4-in'));
   else {const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('v5-visible','v4-in');[...nav.children].forEach(a=>a.classList.toggle('active',a.hash==='#'+e.target.id));}}),{rootMargin:'-12% 0px -25% 0px',threshold:.12});cards.forEach(c=>io.observe(c));}
  }
 }
 const badge=document.querySelector('.v4-preview-link');if(badge)badge.textContent='SXF V5 · ÖNİZLEME ↗';
 const labels={
 tr:['Günün hacim lideri','Toplam para','Son 1X2 oranları','Para','Oran','Kayıtlı veri','Maç detayları','Tasarım önizlemesi · Canlı akış bağlı değil'],
 en:['Daily volume leader','Total money','Latest 1X2 odds','Money','Odds','Recorded data','Match details','Design preview · Live feed disconnected'],
 de:['Volumenführer des Tages','Gesamtvolumen','Letzte 1X2-Quoten','Geld','Quoten','Gespeicherte Daten','Spieldetails','Designvorschau · Kein Live-Feed'],
 fr:['Leader du volume du jour','Volume total','Dernières cotes 1X2','Argent','Cotes','Données enregistrées','Détails du match','Aperçu · Flux direct non connecté'],
 nl:['Dagelijkse volumeleider','Totaal volume','Laatste 1X2-odds','Geld','Odds','Opgeslagen data','Wedstrijddetails','Ontwerpvoorbeeld · Geen live feed'],
 it:['Leader di volume del giorno','Volume totale','Ultime quote 1X2','Denaro','Quote','Dati registrati','Dettagli partita','Anteprima · Feed live non collegato'],
 es:['Líder de volumen del día','Volumen total','Últimas cuotas 1X2','Dinero','Cuotas','Datos registrados','Detalles del partido','Vista previa · Sin datos en directo']};
 function localize(){
  const lang=window.SXFI18n?.current()||document.documentElement.lang||'tr', l=labels[lang]||labels.en,card=document.querySelector('.v4-match');
  document.querySelectorAll('.v5-feature-nav a').forEach(a=>{const title=document.querySelector(a.hash+' h3');if(title&&a.lastChild.nodeType===3)a.lastChild.nodeValue=title.textContent});
 }
 localize();window.addEventListener('i18n:change',localize);window.addEventListener('sxf-v5-chart-mode',localize);
 const track=document.getElementById('landingAlertBandTrack');if(track)new MutationObserver(()=>localize()).observe(track,{childList:true,subtree:true});
 if(location.pathname==='/analysis'){
 }

}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',enhance);else enhance();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)],path=location.pathname;
const lang=()=>window.SXFI18n?.current()||'en';
const words={
tr:['Maç Sinyalleri','Maç başlamadan önce piyasa hareketlerini analiz eden bağımsız sinyal motorları.','Para ve oran verileri','Sinyal motorları','Maç bazlı sinyaller','Motorları keşfet','Sinyaller sonuç garantisi değildir.','İçindekiler','Paket karşılaştırması','Özellik','Piyasa monitörü','Konu','Hesap erişimi','Sinyal motoru dizini','Motor tanımları · Canlı sinyal verisi bağlı değil','Piyasa analiz süreci'],
en:['Match Signals','Independent engines analyze market movements before kickoff.','Money & odds data','Signal engines','Match-level signals','Explore the engines','Signals do not guarantee outcomes.','On this page','Compare plans','Feature','Market monitor','Topic','Account access','Signal engine directory','Engine definitions · Live signal data not connected','Market analysis process'],
de:['Spielsignale','Unabhängige Motoren analysieren Marktbewegungen vor dem Anpfiff.','Geld- und Quotendaten','Signalmotoren','Spielsignale','Motoren entdecken','Signale garantieren keine Ergebnisse.','Inhalt','Tarife vergleichen','Funktion','Marktmonitor','Thema','Kontozugang','Signalübersicht','Motordefinitionen · Keine Live-Signale','Marktanalyse'],
fr:['Signaux de match','Des moteurs indépendants analysent les mouvements avant le coup d’envoi.','Données argent et cotes','Moteurs de signaux','Signaux par match','Explorer les moteurs','Les signaux ne garantissent pas les résultats.','Sommaire','Comparer les offres','Fonction','Moniteur de marché','Sujet','Accès au compte','Répertoire des moteurs','Définitions · Flux live non connecté','Analyse du marché'],
nl:['Wedstrijdsignalen','Onafhankelijke engines analyseren marktbewegingen vóór de aftrap.','Geld- en quotadata','Signaalengines','Wedstrijdsignalen','Bekijk de engines','Signalen garanderen geen uitslag.','Inhoud','Vergelijk abonnementen','Functie','Marktmonitor','Onderwerp','Accounttoegang','Signaalengine-overzicht','Definities · Geen live signalen','Marktanalyse'],
it:['Segnali delle partite','Motori indipendenti analizzano i movimenti prima del calcio d’inizio.','Dati denaro e quote','Motori di segnali','Segnali per partita','Esplora i motori','I segnali non garantiscono risultati.','Indice','Confronta i piani','Funzione','Monitor di mercato','Argomento','Accesso account','Elenco dei motori','Definizioni · Segnali live non collegati','Analisi del mercato'],
es:['Señales de partidos','Motores independientes analizan los movimientos antes del inicio.','Datos de dinero y cuotas','Motores de señales','Señales por partido','Explorar motores','Las señales no garantizan resultados.','Contenido','Comparar planes','Función','Monitor de mercado','Tema','Acceso a la cuenta','Directorio de motores','Definiciones · Sin señales en directo','Análisis del mercado']};
const w=i=>(words[lang()]||words.en)[i], t=(key,fallback)=>{let v=window.SXFI18n?.t(key);return v&&v!==key?v:fallback};
const engines=[["EM","Early Money Core","engine_early_core_desc","cat_money"],["EM2","Early Money Core V2","engine_early_core_v2_desc","cat_money"],["V1","1X2 Concentration V1","engine_v1_desc","cat_1x2"],["V2","1X2 Concentration V2","engine_v2_desc","cat_1x2"],["HC","Heavy Concentration","engine_heavy_desc","cat_1x2"],["ST","Surprise Team","engine_surprise_desc","cat_1x2"],["EK3","EKOL 3","engine_ekol3_desc","cat_1x2"],["O2","Stable Over 2.5","engine_stable_over_desc","cat_over"],["PO","Premium Over 2.5","engine_premium_over_desc","cat_over"],["P70","Premium Over · Min 1.70","engine_premium_min_desc","cat_over"],["OVS","OVER STRONG","engine_over_strong_desc","cat_over"],["KG","BTTS Yes","engine_btts_desc","cat_btts"],["UR","UNDER RADAR","engine_ur_desc","cat_1x2"],["5X","5X DRAW FLOW","engine_5x_desc","cat_1x2"]];
function el(tag,cl,txt){const x=document.createElement(tag);if(cl)x.className=cl;if(txt!==undefined)x.textContent=txt;return x}
function loc(tag,i,cl){const x=el(tag,cl,w(i));x.dataset.v6word=i;return x}
function link(i,url){let a=loc('a',i,'v6-link');a.href=url;return a}
function flow(){
 let div=el('div','v6-flow');[2,3,4].forEach((i,j)=>{let n=el('div','v6-flow-node');n.append(el('span','v6-node-id','0'+(j+1)),loc('strong',i),el('div','v6-flow-graphic'));n.lastChild.innerHTML=['<svg viewBox="0 0 140 60"><path d="M5 51L25 44L42 48L65 28L85 35L105 19L135 6" fill="none" stroke="#4ade80" stroke-width="1.8"/><path d="M5 9L25 15L42 12L65 32L85 26L105 42L135 49" fill="none" stroke="#737d74" stroke-width="1.2"/></svg>','<svg viewBox="0 0 140 60"><path d="M8 12L70 30L132 12M8 48L70 30L132 48" stroke="#566459" fill="none"/><circle cx="70" cy="30" r="16" stroke="#4ade80" fill="#14241a"/><circle cx="70" cy="30" r="4" fill="#4ade80"/><circle cx="8" cy="12" r="3" fill="#858f85"/><circle cx="8" cy="48" r="3" fill="#858f85"/><circle cx="132" cy="12" r="3" fill="#4ade80"/><circle cx="132" cy="48" r="3" fill="#4ade80"/></svg>','<svg viewBox="0 0 140 60"><path d="M9 12H131M9 30H131M9 48H131" stroke="#303a31"/><path d="M12 12H43M12 30H76M12 48H58" stroke="#a4ada5" stroke-width="3"/><circle cx="121" cy="12" r="4" fill="#4ade80"/><circle cx="121" cy="30" r="4" fill="#4ade80"/><circle cx="121" cy="48" r="4" fill="#4ade80"/></svg>'][j];div.append(n);if(j<2)div.append(el('span','v6-flow-arrow','→'))});return div;
}
function signalBlock(){let s=el('section','v6-signals v6-reveal');s.id='mac-sinyalleri';let copy=el('div','v6-signals-copy');copy.append(el('span','v6-eyebrow','SXF / SIGNAL ENGINE'),loc('h2',0),loc('p',1),link(5,path==='/analysis'?'#sxf-engines':'/analysis'),loc('small',6));s.append(copy,flow());return s}
function enginesDirectory(){const existing=$('#sxf-engines');if(existing)return existing;let div=el('div','v6-engine-directory');div.id='sxf-engines';let groups=[...new Set(engines.map(x=>x[3]))];for(const g of groups){let section=el('section','v6-engine-group');let title=el('h3','v6-engine-category');title.dataset.v6translation='app.v4.'+g;title.textContent=t(title.dataset.v6translation,g.replace('cat_','').toUpperCase());section.append(title);for(const [code,name,d,c] of engines.filter(x=>x[3]===g)){let row=el('div','v6-engine-row');row.append(el('span','v6-engine-code',code));let detail=el('div');detail.append(el('strong','',name));let desc=el('p','',t('app.v4.'+d,''));desc.dataset.v6translation='app.v4.'+d;detail.append(desc);row.append(detail);section.append(row)}div.append(section)}return div}
function home(){
 const layout=$('.v5-feature-layout');if(layout){
  // Return to the original V2 spacious feature rows; visual explanations, not a dense list.
  const nav=$('.v5-feature-nav',layout),grid=$('.features-grid',layout);
  let card=el('article','feature-card v5-visible v4-in v6-signal-feature');card.id='v5-feature-7';
  let copy=el('div','v5-feature-copy');copy.append(el('span','v5-index','07'),loc('h3',0),loc('p',1,'feat-desc'),loc('p',6,'feat-why'));card.append(copy,flow());grid.append(card);
  let a=el('a');a.href='#'+card.id;a.append(el('span','','07'),document.createTextNode(w(0)));a.dataset.v6signalnav='1';nav.append(a);
  const G='#4ade80',M='#637568',L='#2b342c',line=(d,c=G)=>'<path class="trace" d="'+d+'" stroke="'+c+'" stroke-width="1.6" fill="none"/>';
  const charts=[
  '<path d="M20 110H280" stroke="'+L+'"/>'+[20,29,24,42,40,54,65,82,71,93].map((h,i)=>'<rect class="grow" x="'+(28+i*24)+'" y="'+(110-h)+'" width="12" height="'+h+'" fill="'+G+'" opacity="'+(h>50?.55:.18)+'"/>').join('')+line('M34 88L58 75L82 79L106 62L130 63L154 49L178 40L202 22L226 32L250 11'),
  '<path d="M15 30H285M15 65H285M15 100H285" stroke="'+L+'" stroke-dasharray="3 5"/>'+line('M15 22H60L70 37H114L125 51H165L178 70H222L235 97H285')+'<circle class="v6-chart-pulse" cx="235" cy="97" r="9" fill="'+G+'"/><circle cx="235" cy="97" r="3" fill="'+G+'"/>',
  '<g stroke="'+L+'" fill="none"><rect x="10" y="18" width="83" height="32"/><rect x="10" y="79" width="83" height="32"/><rect x="205" y="46" width="83" height="38"/></g><text x="51" y="38" text-anchor="middle" fill="#b7c0b7" font-size="10">Moneyway</text><text x="51" y="99" text-anchor="middle" fill="#b7c0b7" font-size="10">Dropping</text>'+line('M93 34H132V65H205')+line('M93 95H132V65',M)+'<circle class="v6-travel-dot" cx="105" cy="65" r="2.5" fill="'+G+'"/><text x="247" y="69" text-anchor="middle" fill="'+G+'" font-size="11">SHARP</text>',
  ['1','X','2'].map((k,i)=>'<text x="14" y="'+(29+i*37)+'" fill="#bbc5bb" font-size="10">'+k+'</text><rect x="35" y="'+(16+i*37)+'" width="245" height="18" fill="'+L+'"/><rect class="v6-grow-x" x="35" y="'+(16+i*37)+'" width="'+[170,42,86][i]+'" height="18" fill="'+(i===0?G:M)+'" opacity=".8"/>').join(''),
  '<path d="M20 65H280" stroke="'+L+'" stroke-width="2"/>'+line('M20 65H280',M)+[25,85,145,205,265].map((x,i)=>'<circle cx="'+x+'" cy="65" r="'+(i===3?5:3)+'" fill="'+(i===3?G:M)+'"/><path d="M'+x+' 45V55M'+x+' 76V86" stroke="'+L+'"/><text x="'+x+'" y="102" text-anchor="middle" fill="#9fa99f" font-size="9">'+['T-72','T-60','T-40','T-24','T-0'][i]+'</text>').join('')+'<circle class="v6-chart-pulse" cx="205" cy="65" r="12" fill="'+G+'"/>',
  '<path d="M15 35H285M15 75H285M15 115H285" stroke="'+L+'" stroke-dasharray="3 5"/>'+line('M15 87L41 78L68 83L90 60L115 68L144 42L169 52L197 31L221 39L250 18L285 24')+line('M15 33L42 40L69 35L90 56L115 53L144 73L169 65L197 87L221 80L250 98L285 92',M)+'<path class="v6-sweep" d="M35 10V120" stroke="'+G+'" opacity=".25"/>'];
  $$('.v5-diagram',grid).forEach((d,i)=>{d.innerHTML='<svg viewBox="0 0 300 130" aria-hidden="true">'+charts[i]+'</svg>'});
  $$('.v5-index',grid).forEach((d,i)=>d.textContent=String(i+1).padStart(2,'0')+' / 07');
  const cards=$$('.feature-card',grid);const scroll=()=>{let current=0;cards.forEach((c,i)=>{if(c.getBoundingClientRect().top<innerHeight*.48)current=i});$$('a',nav).forEach((a,i)=>a.classList.toggle('active',i===current))};addEventListener('scroll',scroll,{passive:true});scroll();
  layout.closest('section').after(signalBlock());
 }
}
function about(){
 let hero=$('.page-hero'),content=$('.content-section');if(!hero||!content)return;
 const intro=el('div','v6-about-intro');while(hero.firstChild)intro.append(hero.firstChild);const visual=el('div','v6-about-visual');visual.append(el('span','v6-eyebrow','SXF / DATA SYSTEM'),loc('h2',15),flow());hero.append(intro,visual);hero.classList.add('v6-about-hero');
 let why=$('.why-section'), features=$('.why-features');if(why&&features){let head=$('.why-left',why);why.classList.add('v6-about-benefits');if(head)head.classList.add('v6-benefit-intro');$$('.why-feature',features).forEach((c,i)=>{c.prepend(el('span','v6-eyebrow',String(i+1).padStart(2,'0')));c.classList.add('v6-reveal')});}
 let adv=$('.adv-flow');if(adv){adv.classList.add('v6-adv-grid');$$('.adv-flow-item',adv).forEach((c,i)=>{c.prepend(el('span','v6-eyebrow',String(i+1).padStart(2,'0')));c.classList.add('v6-reveal')})}
 content.after(signalBlock());
}
function pricing(){
 let grid=$('.pricing-grid');if(!grid)return;let cards=$$('.pricing-card',grid);if(cards.length!==2)return;
 let row=el('div','v6-price-intro');let hero=$('.page-header');while(hero.firstChild)row.append(hero.firstChild);hero.append(row,el('div','v6-price-graphic'));hero.lastChild.innerHTML='<svg viewBox="0 0 300 110"><path d="M0 100H300M0 65H300M0 30H300" stroke="#273027" stroke-dasharray="3 6"/><path d="M8 98L55 81L110 84L169 46L210 55L292 10" stroke="#4ade80" stroke-width="1.5" fill="none"/><circle cx="292" cy="10" r="3" fill="#4ade80"/></svg>';hero.classList.add('v6-pricing-hero');
 const lists=cards.map(c=>$('.features',c));let table=el('div','v6-comparison');table.append(loc('h2',8));let tEl=el('table','v6-compare-table');let head=el('thead'),tr=el('tr');tr.append(loc('th',9),el('th','','CORE'),el('th','','PRO'));head.append(tr);tEl.append(head);let body=el('tbody');
 // Derive comparison entirely from the existing plan feature lists.
 const map=new Map();lists.forEach((list,j)=>$$('li',list).forEach(li=>{let key=li.dataset.i18n||li.textContent;let a=map.get(key)||{li,yes:[false,false]};a.yes[j]=true;map.set(key,a)}));
 map.forEach(({li,yes})=>{let r=el('tr');let th=el('th');th.scope='row';let text=el('span','',li.textContent);if(li.dataset.i18n)text.dataset.i18n=li.dataset.i18n;th.append(text);r.append(th);yes.forEach(ok=>r.append(el('td',ok?'v6-yes':'v6-no',ok?'✓':'—')));body.append(r)});tEl.append(body);table.append(tEl);grid.after(table);lists.forEach(l=>l.remove());cards.forEach((c,i)=>{c.classList.add('v6-plan');c.prepend(el('div','v6-plan-number','0'+(i+1)))});
 let faq=$('.faq-section');if(faq){let title=$('.faq-title',faq);let body=el('div','v6-faq-body');$$('.faq-item',faq).forEach(e=>body.append(e));faq.append(body);faq.classList.add('v6-faq-layout')}
}
function hub(){
 let grid=$('.hub-cards');if(!grid)return;grid.classList.add('v6-guide-grid');$$('.hub-card',grid).forEach((c,i)=>{let art=el('div','v6-guide-art');art.innerHTML='<svg viewBox="0 0 280 130" aria-hidden="true"><path d="M12 20H268M12 65H268M12 110H268" stroke="#2a302b" stroke-dasharray="3 5"/>' + ['<path d="M12 26L70 38L100 37L150 76L190 75L268 106" stroke="#4ade80" fill="none" stroke-width="2"/>','<path d="M12 110L58 100L102 102L146 76L183 82L232 34L268 20" stroke="#4ade80" fill="none" stroke-width="2"/>','<path d="M12 70H98L113 35L132 98L150 18L167 70H268" stroke="#4ade80" fill="none" stroke-width="2"/>'][i]+'</svg>';c.prepend(art);let idx=el('span','v6-eyebrow','0'+(i+1));$('.hub-card-body',c).prepend(idx);c.classList.add('v6-reveal')});
 $('.hub-summary')?.after(signalBlock());
}
function article(){
 let content=$('.guide-content');if(!content)return;let sections=$$('.guide-section',content);if(!sections.length)return;let wrapper=el('div','v6-reading-layout');content.before(wrapper);let nav=el('aside','v6-reading-nav');nav.append(loc('h3',7));sections.forEach((s,i)=>{s.id='section-'+(i+1);let h=$('h2',s);let a=el('a','',h?.textContent||String(i+1));a.href='#'+s.id;a.dataset.v6toc='1';nav.append(a)});wrapper.append(nav,content);sections.forEach(s=>s.classList.add('v6-reveal'));let select=()=>{let index=0;sections.forEach((s,i)=>{if(s.getBoundingClientRect().top<innerHeight*.45)index=i});$$('a',nav).forEach((a,i)=>a.classList.toggle('active',i===index))};addEventListener('scroll',select,{passive:true});select()
}
function auth(){
 if($('.sxf-auth-shell')){let visual=$('.sxf-market-visual');if(visual){visual.replaceChildren(flow());visual.classList.add('v6-login-flow')}return}
 let card=$('.sxf-auth-card');if(!card)return;let shell=el('div','v6-auth-layout'),brand=el('aside','v6-auth-side');let back=el('a','v6-home-link','SmartXFlow ↗');back.href='/';brand.append(back,el('span','v6-eyebrow','SXF / ACCOUNT'),loc('h1',12),loc('p',1),flow());card.before(shell);let right=el('div','v6-auth-right');right.append(card);shell.append(brand,right)
}
function analysis(){
 let main=$('#mainView');if(!main)return;let shell=el('section','v6-analysis-layout');shell.append(signalBlock(),loc('h2',13),loc('p',14,'v6-analysis-note'),enginesDirectory());main.before(shell);
 // Preserve the existing analyst component below the new product information.
 const a=el('a','v6-link',w(0)+' ↗');a.href='/app?view=signals';shell.append(a)
}
function app(){
 let nav=$('nav.market-tabs.desktop-only'),main=$('main.main-content');if(!nav||!main)return;
 let sidebar=el('aside','v6-app-sidebar');let home=el('a','v6-home-link','SmartXFlow ↗');home.href='/';sidebar.append(home,loc('span',10,'v6-eyebrow'));nav.before(sidebar);sidebar.append(nav);
 let links=el('div','v6-app-links');let b=loc('button',0);b.type='button';b.onclick=()=>{const x=$('button[onclick*="_testGuardAnalysis"]');if(x)x.click()};links.append(b);for(const [name,url] of [['Polymarket','/poly'],['League Averages','/app?tab=leagues'],['Account','/account'],['System Status','/status']]){let a=el('a','',name);a.href=url;links.append(a)}sidebar.append(links);
 let heading=el('div','v6-app-heading');heading.append(loc('h1',10),el('span','v6-eyebrow','SXF / WORKSPACE'));main.prepend(heading);document.body.classList.add('v6-workspace');
 if(new URLSearchParams(location.search).get('view')==='signals')setTimeout(()=>b.click(),900)
}
function operational(){
 if(path==='/status'){let c=$('.container');if(c){c.classList.add('v6-status-grid');$$('.status-card',c).forEach((e,i)=>{e.dataset.v6index=String(i+1).padStart(2,'0')})}}
 if(path==='/poly'){let c=$('.wrap');if(c){c.classList.add('v6-poly-workspace');let a=el('a','v6-home-link','← SmartXFlow');a.href='/app';c.prepend(a)}}
 if(path.startsWith('/match/')){document.documentElement.classList.add('v6-match-page');document.documentElement.style.setProperty('overflow-x','clip','important');document.body.style.setProperty('overflow-x','clip','important')}
}
function refresh(){ $$('[data-v6word]').forEach(e=>e.textContent=w(+e.dataset.v6word));$$('[data-v6translation]').forEach(e=>{let v=t(e.dataset.v6translation,'');if(v)e.textContent=v});let a=$('[data-v6signalnav]');if(a)a.lastChild.nodeValue=w(0);$$('[data-v6toc]').forEach(a=>{let h=$(a.hash+' h2');if(h)a.textContent=h.textContent})}
function init(){
 document.body.dataset.v6path=path;
 if(path==='/')home();else if(path==='/nedir')about();else if(path==='/pricing')pricing();else if(path==='/rehber')hub();else if(path.startsWith('/rehber/'))article();else if(path==='/analysis')analysis();else if(path==='/app')app();else if(document.body.dataset.sxfRedesign==='auth')auth();
 operational();refresh();window.addEventListener('i18n:change',refresh);

 const reveal=$$('.v6-reveal');if(matchMedia('(prefers-reduced-motion: reduce)').matches)reveal.forEach(x=>x.classList.add('v6-in'));else{const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('v6-in');io.unobserve(e.target)}}),{threshold:.06});reveal.forEach(x=>io.observe(x))}
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)], path=location.pathname;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const lang=()=>window.SXFI18n?.current()||'en';
const dict={tr:['Kayıtlı piyasa akışı','Geçmişi oynat','Duraklat','Son kayıt','Tüm motorlar','Hacim','Oran','Kayıtlı maç','Maç detayları','Özellikleri keşfet'],en:['Recorded market flow','Replay history','Pause','Latest snapshot','All engines','Volume','Odds','Recorded match','Match details','Explore features'],de:['Aufgezeichneter Marktfluss','Verlauf abspielen','Pause','Letzte Aufnahme','Alle Motoren','Volumen','Quoten','Aufgezeichnetes Spiel','Spieldetails','Funktionen entdecken'],fr:['Flux de marché enregistré','Rejouer','Pause','Dernier relevé','Tous les moteurs','Volume','Cotes','Match enregistré','Détails du match','Explorer les fonctions'],nl:['Opgenomen marktstroom','Geschiedenis afspelen','Pauze','Laatste opname','Alle engines','Volume','Odds','Opgenomen wedstrijd','Wedstrijddetails','Bekijk functies'],it:['Flusso di mercato registrato','Riproduci storico','Pausa','Ultimo dato','Tutti i motori','Volume','Quote','Partita registrata','Dettagli partita','Esplora funzionalità'],es:['Flujo de mercado registrado','Reproducir historial','Pausa','Último registro','Todos los motores','Volumen','Cuotas','Partido registrado','Detalles del partido','Explorar funciones']};
const word=i=>(dict[lang()]||dict.en)[i];
const format=n=>'£'+Number(n).toLocaleString(lang(),{minimumFractionDigits:2,maximumFractionDigits:2});
const pct=n=>(Number(n)/100).toLocaleString(lang(),{style:'percent',minimumFractionDigits:1,maximumFractionDigits:1});
function localize(){ $$('[data-v7-text]').forEach(e=>e.textContent=word(+e.dataset.v7Text)); }
async function hero(){
 const card=$('.v4-match');if(!card)return;
 let data,source;
 try{const r=await fetch('/api/website/hero');if(!r.ok)throw Error('unavailable');source=await r.json();data=source.history;if(!Array.isArray(data)||data.length<2||!source.match)throw Error('invalid source');}catch{card.remove();return}
 let info=source.match;
 const dates={timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',year:'numeric'};
 const clock={timeZone:'Europe/Istanbul',hour:'2-digit',minute:'2-digit',hour12:false};
 const descriptions={
 tr:['Hacim lideri · Kayıtlı','Tam verili maç','Son kayıt','Arşiv örneği'],
 en:['Volume leader · Recorded','Complete-data matches','Last snapshot','Archived example'],
 de:['Volumenführer · Archiv','Spiele mit vollständigen Daten','Letzter Stand','Archivbeispiel'],
 fr:['Leader du volume · Archive','Matchs aux données complètes','Dernier relevé','Exemple archivé'],
 nl:['Volumeleider · Archief','Wedstrijden met volledige data','Laatste opname','Archiefvoorbeeld'],
 it:['Leader del volume · Archivio','Partite con dati completi','Ultimo dato','Esempio storico'],
 es:['Líder de volumen · Archivo','Partidos con datos completos','Último registro','Ejemplo archivado']};
 const desc=i=>(descriptions[lang()]||descriptions.en)[i];
 // Use the existing archived sample, never generate intermediate market values.
 data.sort((a,b)=>Date.parse(a.ScrapedAt)-Date.parse(b.ScrapedAt));
 card.hidden=false;card.classList.add('v7-market');card.innerHTML='<div class="v7-market-head"><span class="v7-record"><i></i><span class="v14-hero-label"></span></span><span class="v14-hero-date"></span></div><div class="v7-market-team"><h2></h2><small></small></div><div class="v7-market-value"><div><span data-v7-text="5" id="v7-unit"></span><strong id="v7-value"></strong></div><div class="v7-modes" role="group"><button data-v7-mode="money" aria-pressed="true" data-v7-text="5"></button><button data-v7-mode="odds" aria-pressed="false" data-v7-text="6"></button></div></div><div class="v7-chart"></div><div class="v7-scrub"><button id="v7-play" type="button" aria-label="Replay">▷</button><input id="v7-range" type="range" min="0" step="1" aria-label="Snapshot timeline"><time id="v7-time"></time></div><div class="v7-sharebar"></div><div class="v7-market-splits"></div><div class="v7-market-foot"><span class="v14-hero-source"></span></div>';
 const heading=$('.v7-market-team h2',card),vs=document.createElement('span');vs.textContent='vs';function teams(){heading.replaceChildren(document.createTextNode(info.home+' '),vs,document.createTextNode(' '+info.away))}teams();
 function describe(){
 $('.v14-hero-label',card).textContent=source.fallback||source.stale?desc(3):desc(0);
 $('.v14-hero-date',card).textContent='1X2 / '+new Date(info.kickoff).toLocaleDateString(lang(),dates);
 $('.v7-market-team small',card).textContent=info.league+' · '+new Date(info.kickoff).toLocaleTimeString(lang(),clock)+' UTC+3';
 $('.v14-hero-source',card).textContent=source.fallback?desc(3):desc(1)+': '+source.coverage+'/'+source.fixtures+' · '+new Date(data.at(-1).ScrapedAt).toLocaleString(lang(),source.stale?{...dates,...clock}:clock);
 }
 describe();
 const range=$('#v7-range',card),play=$('#v7-play',card),chart=$('.v7-chart',card),value=$('#v7-value',card),unit=$('#v7-unit',card);
 range.max=data.length-1;let index=data.length-1,selected=index,mode='money',timer=null;
 let times=data.map(r=>Date.parse(r.ScrapedAt));const W=600,H=202,margin=8,chartH=172;
 const x=i=>margin+(times[i]-times[0])/Math.max(1,times.at(-1)-times[0])*(W-margin*2);
 const colors=['#5a91ec','#4ade80','#d4b85d'];
 function draw(){
 const row=data[index],money=mode==='money',keys=money?['Volume']:['Odds1','OddsX','Odds2'],cs=money?['#4ade80']:colors;
 const values=data.flatMap(r=>keys.map(k=>+r[k])),min=money?0:Math.floor(Math.min(...values)*2)/2,max=money?Math.max(1,Math.ceil(Math.max(...values)/2000)*2000):Math.ceil(Math.max(...values)*2)/2+.25;
 const y=v=>margin+(max-v)/(max-min)*chartH;
 const full=k=>data.map((r,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(+r[k]).toFixed(2)).join(' ');
 const series=k=>data.slice(0,index+1).map((r,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(+r[k]).toFixed(2)).join(' ');
 let svg='<svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" role="img" aria-label="'+word(0)+'"><defs><linearGradient id="v7-area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#4ade80" stop-opacity=".15"/><stop offset="1" stop-color="#4ade80" stop-opacity="0"/></linearGradient></defs>';
 [0,1,2,3,4].forEach(i=>{const yy=margin+chartH*i/4;svg+='<path d="M0 '+yy+'H'+W+'" stroke="#303630" stroke-dasharray="2 6" opacity=".75"/>'});
 if(money&&index>0)svg+='<path d="'+series('Volume')+' L'+x(index)+' '+(margin+chartH)+' L'+x(0)+' '+(margin+chartH)+'Z" fill="url(#v7-area)"/>';
 keys.forEach((k,i)=>{svg+='<path d="'+full(k)+'" fill="none" stroke="'+cs[i]+'" stroke-width="1" opacity=".15"/><path d="'+series(k)+'" fill="none" stroke="'+cs[i]+'" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/><circle cx="'+x(index)+'" cy="'+y(+row[k])+'" r="8" fill="'+cs[i]+'" opacity=".12"/><circle cx="'+x(index)+'" cy="'+y(+row[k])+'" r="3.5" fill="'+cs[i]+'"/>'});
 svg+='<path d="M'+x(index)+' '+margin+'V'+(margin+chartH)+'" stroke="#9da89d" stroke-dasharray="3 5" opacity=".45"/></svg>';const tick=(time)=>new Intl.DateTimeFormat(lang(),{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit'}).format(new Date(time));svg=svg.replace('</svg>',[0,.5,1].map((f,i)=>'<text x="'+(margin+f*(W-2*margin))+'" y="199" text-anchor="'+['start','middle','end'][i]+'" font-size="10" fill="#99a399">'+tick(times[0]+f*(times.at(-1)-times[0]))+'</text>').join('')+'</svg>');chart.innerHTML=svg;
 if(money)value.textContent=format(row.Volume);else value.replaceChildren(...['1','X','2'].map((k,i)=>{const span=document.createElement('span');span.className='v13-odds-quote';const label=document.createElement('span');label.className='v15-odds-label';label.style.color=colors[i];label.textContent=i===0?info.home:i===2?info.away:({tr:'Beraberlik',en:'Draw',de:'Unentschieden',fr:'Match nul',nl:'Gelijkspel',it:'Pareggio',es:'Empate'}[lang()]||'Draw');const number=document.createElement('span');number.className='v15-odds-number';number.textContent=Number(row['Odds'+k]).toLocaleString(lang(),{minimumFractionDigits:2,maximumFractionDigits:2});span.append(label,number);return span}));value.classList.toggle('v7-odds',!money);unit.dataset.v7Text=money?5:6;unit.textContent=word(money?5:6);
 range.value=selected;range.style.setProperty('--v7-progress',(100*selected/(data.length-1))+'%');
 $('#v7-time',card).textContent=new Date(row.ScrapedAt).toLocaleString(lang(),{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false});
 const keys2=['1','X','2'];
 $('.v7-sharebar',card).innerHTML=keys2.map((k,i)=>'<i style="flex:'+Number(row['Pct'+k])+';background:'+colors[i]+'"></i>').join('');
 const split=$('.v7-market-splits',card);split.replaceChildren(...keys2.map((k,i)=>{let d=document.createElement('div');let l=document.createElement('span');l.textContent=k;l.style.color=colors[i];let n=document.createElement('b');n.textContent=pct(row['Pct'+k]);d.title=format(row['Amt'+k]);d.append(l,n);return d}));
 }
 function stop(){if(timer){clearInterval(timer);timer=null}play.textContent='▷';play.setAttribute('aria-label',word(1));play.title=word(1)}
 function toggle(){if(timer){stop();return}index=selected;if(index===data.length-1)index=0;selected=index;draw();play.textContent='Ⅱ';play.setAttribute('aria-label',word(2));play.title=word(2);timer=setInterval(()=>{index++;selected=index;draw();if(index>=data.length-1)stop()},reduced?1000:480)}
 play.addEventListener('click',toggle);range.addEventListener('input',()=>{stop();index=Number(range.value);selected=index;draw()});
 $$('[data-v7-mode]',card).forEach(b=>b.addEventListener('click',()=>{index=selected;mode=b.dataset.v7Mode;$$('[data-v7-mode]',card).forEach(x=>x.setAttribute('aria-pressed',String(x===b)));draw()}));
 chart.addEventListener('pointermove',e=>{if(e.pointerType==='touch'||timer)return;const bounds=chart.getBoundingClientRect(),pos=(e.clientX-bounds.left)/bounds.width*W;let i=0;times.forEach((_,j)=>{if(Math.abs(x(j)-pos)<Math.abs(x(i)-pos))i=j});if(i!==index){index=i;draw()}});
 const restore=()=>{if(!timer&&index!==selected){index=selected;draw()}};chart.addEventListener('pointerleave',restore);chart.addEventListener('pointercancel',restore);window.addEventListener('blur',restore);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});window.addEventListener('i18n:change',()=>{localize();describe();draw();if(!timer)stop()});localize();draw();stop();
 let refreshing=false;async function refreshHero(){if(refreshing||document.hidden||timer||selected!==data.length-1||index!==selected||card.matches(':hover')||card.contains(document.activeElement))return;refreshing=true;try{const r=await fetch('/api/website/hero',{cache:'no-store'});if(!r.ok)return;const next=await r.json();if(!next.match||!Array.isArray(next.history)||next.history.length<2||next.captured_at===source.captured_at)return;if(timer||selected!==data.length-1||index!==selected||card.matches(':hover')||card.contains(document.activeElement))return;source=next;info=next.match;data=next.history.sort((a,b)=>Date.parse(a.ScrapedAt)-Date.parse(b.ScrapedAt));times=data.map(r=>Date.parse(r.ScrapedAt));range.max=data.length-1;selected=index=data.length-1;teams();describe();draw()}catch{}finally{refreshing=false}}setInterval(refreshHero,60000);
 // Existing V5 localizer expects legacy DOM; keep it from running against the replaced card.
 card.classList.remove('v4-match');
}
function features(){
 const layout=$('.v5-feature-layout');if(!layout)return;const rows=$$('.feature-card',layout),nav=$('.v5-feature-nav',layout);
 if(nav){const tracker=document.createElement('div');tracker.className='v7-feature-progress';tracker.innerHTML='<span></span>';nav.prepend(tracker);const onScroll=()=>{let i=0;rows.forEach((r,j)=>{if(r.getBoundingClientRect().top<innerHeight*.46)i=j});tracker.style.setProperty('--v7-feature-progress',((i+1)/rows.length*100)+'%');rows.forEach((r,j)=>r.classList.toggle('v7-focus',i===j))};addEventListener('scroll',onScroll,{passive:true});onScroll()}
 rows.forEach(r=>{let vis=$('.v5-diagram',r);if(!vis)return;vis.addEventListener('pointerenter',()=>{vis.classList.add('v7-diagram-hover')});vis.addEventListener('pointerleave',()=>vis.classList.remove('v7-diagram-hover'))});
}
function engines(){
 const directory=$('.v6-engine-directory');if(!directory)return;const groups=$$('.v6-engine-group',directory);let nav=document.createElement('div');nav.className='v7-engine-tabs';nav.setAttribute('role','group');
 const all=document.createElement('button');all.dataset.v7Text=4;all.textContent=word(4);nav.append(all);const buttons=[all];
 groups.forEach((g,i)=>{const b=document.createElement('button');b.textContent=$('h3',g).textContent;b.dataset.engineIndex=i;nav.append(b);buttons.push(b)});
 function select(i){groups.forEach((g,j)=>g.hidden=i!==-1&&j!==i);buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===i+1)));directory.classList.toggle('v7-filtered',i!==-1)}
 buttons.forEach((b,i)=>b.addEventListener('click',()=>select(i-1)));directory.before(nav);select(-1);
 window.addEventListener('i18n:change',()=>{localize();groups.forEach((g,i)=>buttons[i+1].textContent=$('h3',g).textContent)});
}
function initialize(){
 document.documentElement.classList.add('sxf-v7');document.body.dataset.v7='true';
 if(path==='/'){features();hero()}
 engines();

 localize();
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initialize);else initialize();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const labels={
tr:['Sinyal Motorları','Maç öncesi piyasa hareketlerini inceleyen bağımsız sinyal motorları.'],
en:['Signal Engines','Independent signal engines analyzing pre-match market movements.'],
de:['Signalmotoren','Unabhängige Signalmotoren analysieren Marktbewegungen vor dem Spiel.'],
fr:['Moteurs de signaux','Des moteurs indépendants analysent les mouvements du marché avant le match.'],
nl:['Signaalengines','Onafhankelijke engines analyseren marktbewegingen vóór de wedstrijd.'],
it:['Motori di segnali','Motori indipendenti analizzano i movimenti di mercato prima della partita.'],
es:['Motores de señales','Motores independientes analizan los movimientos del mercado antes del partido.']};
function init(){
 const nav=$('.sxf-web-header'),menu=$('#mobileMenu'),toggle=$('.sxf-shell-toggle'),picker=$('#sxfStandaloneLanguage');
 if(!nav||!menu||!toggle||!picker)return;
 function setOpen(open){menu.hidden=!open;menu.classList.toggle('open',open);toggle.setAttribute('aria-expanded',String(open))}
 toggle.addEventListener('click',()=>setOpen(menu.hidden));menu.addEventListener('click',e=>{if(e.target.closest('a'))setOpen(false)});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){setOpen(false);toggle.focus()}});
 document.addEventListener('pointerdown',e=>{if(!menu.hidden&&!nav.contains(e.target)&&!menu.contains(e.target))setOpen(false)});
 matchMedia('(min-width:951px)').addEventListener('change',e=>{if(e.matches)setOpen(false)});
 function sync(){const lang=window.SXFI18n?.current()||'en';picker.value=lang;const v=labels[lang]||labels.en;$$('[data-v8-label]').forEach(e=>e.textContent=v[e.dataset.v8Label==='signals'?0:1])}
 picker.addEventListener('change',()=>window.SXFI18n?.set(picker.value).then(sync).catch(sync));window.addEventListener('i18n:change',sync);sync();

 // Shared shell owns active navigation on every page including the homepage section.
 function active(){const path=location.pathname;const f=$('#features'),end=$('#features-end');const inside=path==='/'&&f&&f.getBoundingClientRect().top<=100&&(!end||end.getBoundingClientRect().bottom>100);$$('.sxf-shell-nav a,.sxf-shell-mobile a').forEach(a=>{const href=a.getAttribute('href');const on=href==='/#features'?inside:href==='/'?path==='/'&&!inside:href==='/rehber'?path.startsWith('/rehber'):href===path;a.classList.toggle('active',Boolean(on));if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')})}
 addEventListener('scroll',active,{passive:true});active();
 // Keep engine directory at the top, retain the legacy analyst heading below it.
 if(location.pathname==='/analysis'){const layout=$('.v6-analysis-layout'),pc=$('.page-content'),old=$('.page-title'),sub=$('.page-subtitle');if(layout&&pc){pc.prepend(layout);if(old&&sub){layout.after(old,sub)}const appLink=layout.querySelector('a[href="/app?view=signals"]');if(appLink){appLink.href='/app';appLink.dataset.i18n='nav.cta_app';const v=window.SXFI18n?.t('nav.cta_app');if(v&&v!=='nav.cta_app')appLink.textContent=v}}}
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();

;
(()=>{'use strict';
const lang=()=>window.SXFI18n?.current()||'en';
const langs=['tr','en','de','fr','nl','it','es'];
const entries={
hero1:['Her maçın bir piyasası vardır.','Every match has a market.','Jedes Spiel hat einen Markt.','Chaque match a son marché.','Elke wedstrijd heeft een markt.','Ogni partita ha un mercato.','Cada partido tiene su mercado.'],
hero2:['Biz onu analiz ediyoruz.','We decode it.','Wir analysieren ihn.','Nous le décryptons.','Wij analyseren die.','Noi lo decifriamo.','Nosotros lo analizamos.'],
heroDesc:['Futbol maçlarındaki para akışını, oran değişimlerini ve algoritmik sinyalleri tek bir analiz platformunda inceleyin.','Analyze football money flow, odds movements and algorithmic signals in one platform.','Analysieren Sie Geldflüsse, Quotenbewegungen und algorithmische Signale auf einer Plattform.','Analysez les flux d’argent, les variations de cotes et les signaux algorithmiques du football sur une seule plateforme.','Analyseer geldstromen, quotebewegingen en algoritmische signalen in één voetbalplatform.','Analizza flussi di denaro, movimenti delle quote e segnali algoritmici in un’unica piattaforma.','Analiza flujos de dinero, cambios de cuotas y señales algorítmicas del fútbol en una plataforma.'],
identity:['Futbol Piyasa Analizi','Football Market Intelligence','Fußball-Marktanalyse','Analyse des marchés du football','Voetbalmarktanalyse','Analisi dei mercati calcistici','Análisis de mercados de fútbol'],
explore:['Platformu Keşfet','Explore the platform','Plattform entdecken','Découvrir la plateforme','Ontdek het platform','Esplora la piattaforma','Explorar la plataforma'],
signals:['Maç Sinyalleri','Match Signals','Spielsignale','Signaux de match','Wedstrijdsignalen','Segnali delle partite','Señales de partidos'],
featureTitle:['Piyasanın hareketini anlayın.','Understand market movements.','Marktbewegungen verstehen.','Comprendre les mouvements du marché.','Begrijp marktbewegingen.','Comprendi i movimenti del mercato.','Comprende los movimientos del mercado.'],
featureSub:['Para, oran ve zaman verilerini birlikte değerlendiren analiz araçları.','Tools that bring money, odds and timing together.','Werkzeuge für Geld-, Quoten- und Zeitdaten.','Des outils qui combinent argent, cotes et chronologie.','Tools die geld, odds en timing combineren.','Strumenti che uniscono denaro, quote e tempi.','Herramientas que combinan dinero, cuotas y tiempo.'],
moneyDesc:['Maçlara yönelen toplam hacmi ve her seçeneğin para payını inceleyin.','Examine total volume and the money share of each selection.','Untersuchen Sie Gesamtvolumen und Geldanteile der Auswahlen.','Examinez le volume total et la part d’argent de chaque sélection.','Bekijk het totale volume en het geldaandeel per selectie.','Esamina il volume totale e la quota di denaro per selezione.','Examina el volumen total y la distribución por selección.'],
moneyWhy:['Hacim ve dağılım, piyasa davranışını gösterir; sonucu belirlemez.','Volume and distribution describe market behavior, not match outcomes.','Volumen und Verteilung zeigen Marktverhalten, keine Spielergebnisse.','Le volume et la répartition décrivent le marché, pas le résultat.','Volume en verdeling tonen marktgedrag, niet de uitslag.','Volume e distribuzione descrivono il mercato, non il risultato.','El volumen y la distribución describen el mercado, no el resultado.'],
oddsDesc:['Oran değişimlerinin yönünü, büyüklüğünü ve zamanını karşılaştırın.','Compare the direction, size and timing of odds changes.','Vergleichen Sie Richtung, Stärke und Zeitpunkt von Quotenänderungen.','Comparez le sens, l’ampleur et le moment des variations de cotes.','Vergelijk richting, omvang en timing van quotewijzigingen.','Confronta direzione, entità e momento delle variazioni delle quote.','Compara dirección, magnitud y momento de los cambios de cuotas.'],
oddsWhy:['Oran hareketini para akışıyla birlikte değerlendirin.','Read odds movements alongside money flow.','Quotenbewegungen gemeinsam mit Geldflüssen betrachten.','Interprétez les cotes avec les flux d’argent.','Beoordeel odds samen met geldstromen.','Valuta le quote insieme ai flussi di denaro.','Evalúa las cuotas junto con el flujo de dinero.'],
alarmDesc:['Belirlenen piyasa hareketleri otomatik olarak işaretlenir.','Defined market movements are flagged automatically.','Definierte Marktbewegungen werden automatisch markiert.','Les mouvements définis sont signalés automatiquement.','Vastgelegde marktbewegingen worden automatisch gemarkeerd.','I movimenti definiti vengono segnalati automaticamente.','Los movimientos definidos se señalan automáticamente.'],
alarmWhy:['Her alarm, incelemeye değer belirli bir değişimi gösterir.','Each alert highlights a specific change for review.','Jeder Alarm markiert eine konkrete Änderung zur Prüfung.','Chaque alerte signale une variation à examiner.','Elke melding markeert een specifieke wijziging.','Ogni avviso evidenzia una variazione da esaminare.','Cada alerta destaca un cambio concreto para revisar.'],
shareTitle:['Para Dağılımı','Money Distribution','Geldverteilung','Répartition de l’argent','Geldverdeling','Distribuzione del denaro','Distribución del dinero'],
shareDesc:['1, X ve 2 dahil her seçeneğe yönelen tutarı ve yüzdesini karşılaştırın.','Compare the amount and percentage allocated to each selection, including 1, X and 2.','Vergleichen Sie Betrag und Anteil je Auswahl, einschließlich 1, X und 2.','Comparez le montant et le pourcentage de chaque sélection, dont 1, X et 2.','Vergelijk bedrag en percentage per selectie, inclusief 1, X en 2.','Confronta importo e percentuale di ogni selezione, inclusi 1, X e 2.','Compara importe y porcentaje de cada selección, incluidos 1, X y 2.'],
shareWhy:['Toplam hacim ile para yoğunlaşmasını birbirinden ayırın.','Distinguish total volume from money concentration.','Unterscheiden Sie Gesamtvolumen und Geldkonzentration.','Distinguez volume total et concentration de l’argent.','Maak onderscheid tussen totaal volume en geldconcentratie.','Distingui il volume totale dalla concentrazione del denaro.','Distingue el volumen total de la concentración de dinero.'],
timeDesc:['Zaman damgalı geçmiş kayıtlarla piyasanın nasıl değiştiğini inceleyin.','Review how markets evolved using timestamped historical records.','Untersuchen Sie den Marktverlauf anhand datierter Aufzeichnungen.','Étudiez l’évolution du marché avec des relevés horodatés.','Bekijk marktontwikkelingen met historische gegevens en tijdstempels.','Esamina l’evoluzione del mercato con dati storici e orari.','Examina la evolución del mercado con registros fechados.'],
timeWhy:['Değişimin yalnızca yönü değil, ne zaman gerçekleştiği de önemlidir.','Timing matters as much as the direction of a change.','Der Zeitpunkt ist ebenso wichtig wie die Richtung.','Le moment compte autant que le sens du mouvement.','Timing is net zo belangrijk als de richting.','Il momento conta quanto la direzione del cambiamento.','El momento importa tanto como la dirección del cambio.'],
liveDesc:['Maç sırasında mevcut canlı oran ve para verilerini takip edin.','Follow available in-play odds and money data.','Verfolgen Sie verfügbare Live-Quoten und Gelddaten.','Suivez les cotes et flux disponibles en direct.','Volg beschikbare live odds en geldgegevens.','Segui quote e flussi disponibili durante la partita.','Sigue los datos disponibles de cuotas y dinero en directo.'],
liveWhy:['Maç öncesi ve maç içi hareketleri ayrı değerlendirin.','Evaluate pre-match and in-play movements separately.','Bewerten Sie Bewegungen vor und während des Spiels getrennt.','Évaluez séparément les mouvements avant et pendant le match.','Beoordeel bewegingen vóór en tijdens de wedstrijd afzonderlijk.','Valuta separatamente i movimenti pre-partita e live.','Evalúa por separado los movimientos previos y en directo.'],
alarmIntro:['Alarmlar belirli piyasa değişimlerini bildirir; sinyal motorları ise tanımlı analiz koşullarını değerlendirir.','Alerts flag specific market changes; signal engines evaluate defined analytical conditions.','Alarme melden konkrete Marktänderungen; Signalmotoren prüfen definierte Analysebedingungen.','Les alertes signalent des variations précises ; les moteurs évaluent des conditions définies.','Meldingen markeren specifieke wijzigingen; engines toetsen vastgelegde analysevoorwaarden.','Gli avvisi segnalano variazioni; i motori valutano condizioni analitiche definite.','Las alertas señalan cambios concretos; los motores evalúan condiciones de análisis definidas.'],
sharpDesc:['Para hacmi ve oran hareketi birlikte belirlenen koşulları karşıladığında işaretlenir.','Flags combined volume and odds movements that meet defined conditions.','Markiert gemeinsame Volumen- und Quotenbewegungen nach definierten Bedingungen.','Signale les mouvements conjoints de volume et de cotes selon des critères définis.','Markeert gezamenlijke volume- en oddsbewegingen volgens criteria.','Segnala volume e quote quando rispettano condizioni definite.','Señala movimientos conjuntos de volumen y cuotas según criterios definidos.'],
sharpWhy:['Bu etiket, parayı kimin yatırdığını kanıtlamaz.','This label does not establish who placed the money.','Das Label belegt nicht, wer das Geld eingesetzt hat.','Ce label ne prouve pas qui a placé l’argent.','Dit label bewijst niet wie het geld heeft ingezet.','L’etichetta non dimostra chi ha puntato il denaro.','Esta etiqueta no demuestra quién aportó el dinero.'],
riskTitle:['Analizin sınırları','Limits of analysis','Grenzen der Analyse','Limites de l’analyse','Grenzen van analyse','Limiti dell’analisi','Límites del análisis'],
risk1:['SXF piyasa verisini analiz eder; kesin maç sonucu üretmez.','SXF analyzes market data; it does not determine match outcomes.','SXF analysiert Marktdaten, nicht sichere Spielergebnisse.','SXF analyse le marché, sans déterminer les résultats.','SXF analyseert marktdata en bepaalt geen uitslagen.','SXF analizza il mercato, non determina i risultati.','SXF analiza el mercado, no determina resultados.'],
risk2:['Sinyaller, tanımlanmış kriterlere uyan veri örüntüleridir.','Signals are data patterns that meet defined criteria.','Signale sind Datenmuster, die definierte Kriterien erfüllen.','Les signaux sont des motifs de données répondant à des critères.','Signalen zijn datapatronen die aan criteria voldoen.','I segnali sono schemi di dati conformi a criteri definiti.','Las señales son patrones de datos que cumplen criterios definidos.'],
risk3:['Hiçbir sinyal kazanç veya başarı garantisi vermez.','No signal guarantees profit or success.','Kein Signal garantiert Gewinn oder Erfolg.','Aucun signal ne garantit un gain ou un succès.','Geen signaal garandeert winst of succes.','Nessun segnale garantisce profitto o successo.','Ninguna señal garantiza ganancias ni éxito.'],
aboutDesc:['SmartXFlow, futbol piyasalarındaki para akışını, oran değişimlerini ve geçmiş kayıtları bir araya getiren bir analiz platformudur.','SmartXFlow is a football market analysis platform combining money flow, odds changes and historical records.','SmartXFlow vereint Geldflüsse, Quotenänderungen und historische Daten im Fußball.','SmartXFlow réunit flux d’argent, variations de cotes et historiques du football.','SmartXFlow combineert geldstromen, quotewijzigingen en historische voetbaldata.','SmartXFlow unisce flussi, variazioni delle quote e dati storici del calcio.','SmartXFlow reúne flujos, cambios de cuotas y registros históricos del fútbol.'],
aboutDesc2:['Bağımsız sinyal motorları, maç öncesi verileri tanımlanmış koşullarla değerlendirir. Kullanıcılar sonuçları grafikler ve zaman damgalı kayıtlarla inceleyebilir.','Independent engines evaluate pre-match data against defined conditions. Users can review charts and timestamped records.','Unabhängige Motoren prüfen Vorabdaten anhand definierter Bedingungen. Diagramme und Zeitstempel machen sie nachvollziehbar.','Des moteurs indépendants évaluent les données avant match selon des critères définis, avec graphiques et relevés horodatés.','Onafhankelijke engines toetsen data vóór de aftrap aan criteria, met grafieken en tijdstempels.','Motori indipendenti valutano i dati pre-partita secondo criteri definiti, con grafici e orari.','Motores independientes evalúan datos previos con criterios definidos, gráficos y registros fechados.'],
advTitle:['Analiz sürecinizi nasıl destekler?','How does it support your analysis?','Wie unterstützt es Ihre Analyse?','Comment facilite-t-il votre analyse ?','Hoe ondersteunt het je analyse?','Come supporta la tua analisi?','¿Cómo apoya tu análisis?'],
earlyTitle:['Önemli değişimleri belirleyin','Identify significant changes','Wichtige Änderungen erkennen','Repérer les variations importantes','Herken belangrijke wijzigingen','Individua variazioni rilevanti','Identifica cambios relevantes'],
earlyDesc:['Para ve oran değişimlerini aynı zaman çizelgesinde inceleyin.','Review money and odds changes on the same timeline.','Geld- und Quotenänderungen auf einer Zeitachse prüfen.','Examinez l’argent et les cotes sur une même chronologie.','Bekijk geld en odds op dezelfde tijdlijn.','Esamina denaro e quote sulla stessa linea temporale.','Examina dinero y cuotas en una misma cronología.'],
liveTitle:['Maç içi verileri ayrı inceleyin','Review in-play data separately','Live-Daten getrennt prüfen','Analyser les données en direct séparément','Bekijk live data afzonderlijk','Esamina separatamente i dati live','Examina los datos en directo por separado'],
planSub:['Core: temel piyasa takibi. Pro: gelişmiş maç verileri ve Sinyal Motoru erişimi.','Core: market monitoring. Pro: advanced match data and Signal Engine access.','Core: Marktüberwachung. Pro: erweiterte Spieldaten und Signalmotoren.','Core : suivi du marché. Pro : données avancées et moteurs de signaux.','Core: marktmonitoring. Pro: uitgebreide wedstrijddata en signaalengines.','Core: monitoraggio del mercato. Pro: dati avanzati e motori di segnali.','Core: seguimiento del mercado. Pro: datos avanzados y motores de señales.'],
coreDesc:['Para, oran ve alarm takibi','Money, odds and alert monitoring','Geld-, Quoten- und Alarmüberwachung','Suivi de l’argent, des cotes et des alertes','Geld-, odds- en meldingsmonitoring','Monitoraggio di denaro, quote e avvisi','Seguimiento de dinero, cuotas y alertas'],
proDesc:['Core özellikleri + canlı maç verisi ve Sinyal Motoru','Core features + in-play data and Signal Engine','Core-Funktionen + Live-Daten und Signalmotoren','Fonctions Core + données en direct et moteurs de signaux','Core-functies + live data en signaalengines','Funzioni Core + dati live e motori di segnali','Funciones Core + datos en directo y motores de señales'],
deviceAnswer:['Cihaz limiti pakette belirtilir ve lisansınıza bağlıdır. Cihaz değişikliği için destekle iletişime geçin.','The device limit is shown in the plan and depends on your license. Contact support for device changes.','Das Gerätelimit steht im Tarif und hängt von der Lizenz ab. Bei Wechseln hilft der Support.','La limite figure dans l’offre et dépend de votre licence. Contactez le support pour changer d’appareil.','De apparaatlimiet staat bij het abonnement en hangt af van je licentie. Neem contact op met support.','Il limite è indicato nel piano e dipende dalla licenza. Contatta il supporto per cambiare dispositivo.','El límite figura en el plan y depende de la licencia. Contacta con soporte para cambiar de dispositivo.'],
telegramAnswer:['Telegram bildirimleri planlanan bir özelliktir. Aktif paket özelliklerine dahil değildir.','Telegram notifications are planned and are not included in the active plan features.','Telegram-Benachrichtigungen sind geplant und derzeit nicht enthalten.','Les notifications Telegram sont prévues et ne sont pas incluses actuellement.','Telegram-meldingen zijn gepland en nu niet inbegrepen.','Le notifiche Telegram sono previste e non ancora incluse.','Las notificaciones de Telegram están previstas y aún no se incluyen.'],
planQ:['Core ve Pro arasındaki fark nedir?','What is the difference between Core and Pro?','Was unterscheidet Core und Pro?','Quelle est la différence entre Core et Pro ?','Wat is het verschil tussen Core en Pro?','Qual è la differenza tra Core e Pro?','¿Cuál es la diferencia entre Core y Pro?'],
planA:['Core para, oran ve alarm takibini içerir. Pro ayrıca canlı maç verilerine ve Sinyal Motoruna erişim sağlar.','Core includes money, odds and alerts. Pro adds in-play data and Signal Engine access.','Core umfasst Geld, Quoten und Alarme. Pro ergänzt Live-Daten und Signalmotoren.','Core comprend argent, cotes et alertes. Pro ajoute les données en direct et les moteurs.','Core omvat geld, odds en meldingen. Pro voegt live data en signaalengines toe.','Core include denaro, quote e avvisi. Pro aggiunge dati live e motori di segnali.','Core incluye dinero, cuotas y alertas. Pro añade datos en directo y motores de señales.'],
signalAccess:['Sinyal Motoru erişimi','Signal Engine access','Zugang zu Signalmotoren','Accès aux moteurs de signaux','Toegang tot signaalengines','Accesso ai motori di segnali','Acceso a motores de señales'],
guideTitle:['Piyasa Verilerini Okuma Rehberi','Guide to Reading Market Data','Leitfaden für Marktdaten','Guide de lecture des données de marché','Gids voor marktdata','Guida alla lettura dei dati di mercato','Guía de lectura de datos de mercado'],
guideDesc:['Para akışı, oran hareketleri, alarmlar ve sinyallerin neyi gösterdiğini ve nasıl yorumlanabileceğini öğrenin.','Learn what money flow, odds movements, alerts and signals represent and how to interpret them.','Lernen Sie Geldflüsse, Quotenbewegungen, Alarme und Signale zu interpretieren.','Apprenez à interpréter les flux, les cotes, les alertes et les signaux.','Leer geldstromen, oddsbewegingen, meldingen en signalen te interpreteren.','Impara a interpretare flussi, quote, avvisi e segnali.','Aprende a interpretar flujos, cuotas, alertas y señales.'],
technology:['Veriden analize.','From data to analysis.','Von Daten zur Analyse.','Des données à l’analyse.','Van data naar analyse.','Dai dati all’analisi.','De los datos al análisis.'],
techDesc:['SXF para hacmi, para yüzdesi ve oranları zaman damgalı kayıtlar halinde toplar. Motorlar bu verileri kendi kurallarıyla değerlendirir; yeterli veri yoksa sinyal oluşturulmayabilir.','SXF collects volume, money share and odds as timestamped records. Engines evaluate these against their own rules; insufficient data may mean no signal.','SXF erfasst Volumen, Geldanteile und Quoten mit Zeitstempel. Motoren prüfen ihre Regeln; bei fehlenden Daten kann ein Signal ausbleiben.','SXF collecte volume, répartition et cotes horodatés. Les moteurs appliquent leurs règles ; des données insuffisantes peuvent empêcher un signal.','SXF verzamelt volume, geldaandeel en odds met tijdstempels. Engines toetsen hun regels; bij onvoldoende data kan een signaal uitblijven.','SXF raccoglie volume, percentuali e quote con orari. I motori applicano le proprie regole; dati insufficienti possono impedire un segnale.','SXF registra volumen, porcentajes y cuotas con fecha. Los motores aplican sus reglas; si faltan datos puede no haber señal.'],
signalDesc:['Farklı motorlar para yoğunlaşması, oran davranışı ve belirli zaman noktalarındaki değişimleri kendi kriterlerine göre inceler. Koşulları karşılayan maçlar işaretlenir.','Different engines examine money concentration, odds behavior and changes at defined checkpoints. Matches that meet their criteria are flagged.','Motoren prüfen Geldkonzentration, Quotenverhalten und Änderungen an definierten Zeitpunkten. Passende Spiele werden markiert.','Les moteurs examinent concentration, cotes et variations à des moments définis. Les matchs répondant aux critères sont signalés.','Engines toetsen geldconcentratie, odds en wijzigingen op vaste meetpunten. Passende wedstrijden worden gemarkeerd.','I motori esaminano concentrazione, quote e variazioni in momenti definiti. Le partite conformi vengono segnalate.','Los motores examinan concentración, cuotas y cambios en momentos definidos. Se señalan los partidos que cumplen los criterios.'],
transparency:['Veriyi bağlamıyla inceleyin.','Review data in context.','Daten im Kontext prüfen.','Examiner les données dans leur contexte.','Bekijk data in context.','Esamina i dati nel loro contesto.','Examina los datos en contexto.'],
transDesc:['Yukarıdaki maç örneği kayıtlı bir piyasa geçmişidir. Grafik üzerindeki zaman çizelgesi, hacim ve oranların nasıl değiştiğini gösterir. Tek başına bir sinyalin başarısını kanıtlamaz.','The match example above is a recorded market history. Its timeline shows how volume and odds changed. It does not by itself establish signal performance.','Das Beispiel oben zeigt einen aufgezeichneten Marktverlauf. Die Zeitachse zeigt Volumen- und Quotenänderungen, nicht den Nachweis einer Signalleistung.','L’exemple ci-dessus est un historique enregistré. La chronologie montre volume et cotes, sans prouver la performance d’un signal.','Het voorbeeld toont opgeslagen marktdata. De tijdlijn toont volume en odds, maar bewijst geen signaalprestatie.','L’esempio è uno storico registrato. La cronologia mostra volume e quote, ma non dimostra la performance di un segnale.','El ejemplo muestra un historial registrado. La cronología refleja volumen y cuotas, sin demostrar el rendimiento de una señal.'],
engineIntro:['Tanımlı kurallar. Bağımsız motorlar.','Defined rules. Independent engines.','Definierte Regeln. Unabhängige Motoren.','Règles définies. Moteurs indépendants.','Vaste regels. Onafhankelijke engines.','Regole definite. Motori indipendenti.','Reglas definidas. Motores independientes.'],
guideSignal:['Sinyal Motorları Nasıl Çalışır?','How do Signal Engines work?','Wie funktionieren Signalmotoren?','Comment fonctionnent les moteurs de signaux ?','Hoe werken signaalengines?','Come funzionano i motori di segnali?','¿Cómo funcionan los motores de señales?'],
leagueTitle:['Lig Ortalamaları','League Averages','Ligadurchschnitte','Moyennes par championnat','Competitiegemiddelden','Medie dei campionati','Medias de ligas'],
leagueDesc:['Lig bazındaki geçmiş ortalamaları inceleyerek maç verilerini daha geniş bir bağlamda değerlendirin.','Review historical league averages to put match data in broader context.','Historische Ligadurchschnitte geben Spieldaten einen breiteren Kontext.','Comparez les données aux moyennes historiques des championnats.','Bekijk historische competitiegemiddelden voor bredere context.','Consulta le medie storiche dei campionati per contestualizzare i dati.','Consulta medias históricas de ligas para contextualizar los datos.']
};
const map={'hero.subtitle_desktop':'heroDesc','hero.subtitle_mobile':'heroDesc','hero.pill':'identity','hero.cta_primary':'explore','hero.feat_3':'signals','hero.mini_4':'signals','feath.title':'featureTitle','feath.sub':'featureSub','core.subtitle':'featureSub','feat.money_desc':'moneyDesc','feat.money_why':'moneyWhy','feat.odds_desc':'oddsDesc','feat.odds_why':'oddsWhy','feat.alarm_desc':'alarmDesc','feat.alarm_why':'alarmWhy','feat.market_title':'shareTitle','feat.market_desc':'shareDesc','feat.market_why':'shareWhy','feat.time_desc':'timeDesc','feat.time_why':'timeWhy','feat.live_desc':'liveDesc','feat.live_why':'liveWhy','alarm.section_sub':'alarmIntro','alarm.sharp_desc':'sharpDesc','alarm.sharp_why':'sharpWhy','not.title':'riskTitle','not.l1':'risk1','not.l2':'risk2','not.l3':'risk3','cta.title':'explore','cta.desc':'heroDesc','nedir.hero_desc1':'aboutDesc','nedir.hero_desc2':'aboutDesc2','nedir.why_intro':'aboutDesc2','nedir.why_f1_title':'earlyTitle','nedir.why_f1_desc':'earlyDesc','nedir.adv_title':'advTitle','nedir.adv_1_title':'earlyTitle','nedir.adv_1_desc':'earlyDesc','nedir.adv_6_title':'liveTitle','nedir.adv_6_desc':'liveDesc','nedir.cta_title':'explore','nedir.cta_desc':'heroDesc','pricing.header.sub':'planSub','pricing.core.desc':'coreDesc','pricing.pro.desc':'proDesc','pricing.faq.a1':'deviceAnswer','pricing.faq.a4':'telegramAnswer','pricing.faq.q6':'planQ','pricing.faq.a6':'planA','rehber.hero_title':'guideTitle','rehber.hero_desc':'guideDesc','rehber.cta_desc':'heroDesc'};
const q=(s,r=document)=>r.querySelector(s),qa=(s,r=document)=>[...r.querySelectorAll(s)];
const txt=k=>entries[k]?.[langs.indexOf(lang())]||entries[k]?.[1]||'';
function bind(el,k){if(!el)return;el.removeAttribute('data-i18n');el.removeAttribute('data-i18n-html');el.dataset.v9=k;el.setAttribute('data-no-i18n','1');el.textContent=txt(k)}
function newEl(tag,k,cl){let el=document.createElement(tag);if(cl)el.className=cl;bind(el,k);return el}
function section(k,d,eyebrow){let s=document.createElement('section');s.className='v9-editorial';let l=document.createElement('div');l.className='v6-eyebrow';l.textContent=eyebrow;let c=document.createElement('div');c.append(newEl('h2',k),newEl('p',d));s.append(l,c);return s}
function update(){
 qa('[data-v9]').forEach(e=>{let t=txt(e.dataset.v9);if(e.textContent!==t)e.textContent=t});
 qa('.v5-feature-nav a').forEach(a=>{let id=a.getAttribute('href');if(!id?.startsWith('#'))return;let h=q(id+' h3');if(h&&a.lastChild?.nodeType===3&&a.lastChild.nodeValue!==h.textContent)a.lastChild.nodeValue=h.textContent});
}
function init(){
 for(const [key,k] of Object.entries(map))qa('[data-i18n="'+key+'"],[data-i18n-html="'+key+'"]').forEach(e=>bind(e,k));
 let path=location.pathname;
 if(path==='/'){
 qa('.hero-title-desktop,.hero-title-mobile').forEach(h=>{h.removeAttribute('data-i18n-html');h.setAttribute('data-no-i18n','1');h.replaceChildren(newEl('span','hero1','accent'),newEl('span','hero2','v9-hero-second'))});
 let main=q('.sxf-page-content main'),feat=q('#features'),signal=q('#mac-sinyalleri');
 if(main&&feat){if(signal)feat.before(signal)}
 let signalFeature=q('#v5-feature-7 .feat-desc');bind(signalFeature,'signalDesc');

 let cta=q('.cta-section');if(cta)cta.before(section('transparency','transDesc','SXF / DATA TRANSPARENCY'));
 }
 qa('.v6-signals-copy p').forEach(e=>bind(e,'signalDesc'));
 if(path==='/analysis'){let title=q('.v6-signals-copy h2');bind(title,'engineIntro')}
 if(path==='/pricing'){
 let tbody=q('.v6-compare-table tbody');if(tbody){let tr=document.createElement('tr'),th=newEl('th','signalAccess');th.scope='row';tr.append(th);['—','✓'].forEach((t,i)=>{let td=document.createElement('td');td.textContent=t;td.className=i?'v6-yes':'v6-no';tr.append(td)});tbody.append(tr)}
 }
 if(path==='/rehber'){let block=q('#mac-sinyalleri .v6-signals-copy h2');bind(block,'guideSignal')}
 // Only website content; leave app and transactional data untouched.
 const label=q('.v4-preview-link');if(label)label.textContent='SXF V9 · PREVIEW ↗';
 update();window.addEventListener('i18n:change',update);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();

;
(()=>{'use strict';
const langs=['tr','en','de','fr','nl','it','es'], lang=()=>window.SXFI18n?.current()||'en';
const words={
benefits:['Analiziniz için tasarlandı.','Built for your analysis.','Für Ihre Analyse.','Pensé pour votre analyse.','Gebouwd voor je analyse.','Progettato per la tua analisi.','Diseñado para tu análisis.'],
b1:['Değişimleri görün','Spot changes','Änderungen erkennen','Repérer les variations','Herken veranderingen','Individua i cambiamenti','Detecta cambios'],
d1:['Para ve oranı aynı zaman çizelgesinde inceleyin.','Review money and odds on one timeline.','Geld und Quoten auf einer Zeitachse prüfen.','Examinez argent et cotes sur une chronologie.','Bekijk geld en odds op één tijdlijn.','Esamina denaro e quote su una linea temporale.','Examina dinero y cuotas en una cronología.'],
b2:['Riskleri değerlendirin','Assess risk','Risiken bewerten','Évaluer les risques','Beoordeel risico’s','Valuta i rischi','Evalúa los riesgos'],
d2:['Piyasa yönünü verilerle değerlendirin.','Assess market direction with data.','Marktrichtung anhand von Daten bewerten.','Évaluez la direction du marché avec les données.','Beoordeel de marktrichting met data.','Valuta la direzione del mercato con i dati.','Evalúa la dirección del mercado con datos.'],
b3:['Daha hızlı analiz','Faster analysis','Schneller analysieren','Analyser plus vite','Snellere analyse','Analisi più rapida','Análisis más rápido'],
d3:['İlgili verileri tek panelde karşılaştırın.','Compare relevant data in one view.','Relevante Daten in einer Ansicht vergleichen.','Comparez les données dans une seule vue.','Vergelijk relevante data in één overzicht.','Confronta i dati in un’unica vista.','Compara datos en una sola vista.'],
b4:['Sistematik takip','Structured monitoring','Systematische Beobachtung','Suivi structuré','Gestructureerde monitoring','Monitoraggio strutturato','Seguimiento estructurado'],
d4:['Kayıtlarla tutarlı bir analiz süreci oluşturun.','Build a consistent process with historical records.','Mit historischen Daten systematisch analysieren.','Structurez votre analyse avec les historiques.','Bouw een consistent proces met historische data.','Crea un processo coerente con i dati storici.','Crea un proceso coherente con datos históricos.'],
b5:['Piyasayı anlayın','Understand the market','Den Markt verstehen','Comprendre le marché','Begrijp de markt','Comprendi il mercato','Comprende el mercado'],
d5:['Para ve oran ilişkisini zaman içinde inceleyin.','Study how money and odds interact over time.','Das Zusammenspiel von Geld und Quoten untersuchen.','Étudiez les liens entre argent et cotes.','Bestudeer de relatie tussen geld en odds.','Studia la relazione tra denaro e quote.','Estudia la relación entre dinero y cuotas.'],
b6:['Canlı veriler','In-play data','Live-Daten','Données en direct','Live data','Dati live','Datos en directo'],
d6:['Maç içi hareketleri ayrı değerlendirin.','Review in-play movements separately.','Live-Bewegungen getrennt bewerten.','Analysez les mouvements en direct séparément.','Beoordeel live bewegingen afzonderlijk.','Valuta separatamente i movimenti live.','Evalúa por separado los movimientos en directo.'],
guideIntro:['Üç temel konu. Piyasa verilerini adım adım keşfedin.','Three topics. Explore market data step by step.','Drei Themen. Marktdaten Schritt für Schritt entdecken.','Trois thèmes. Découvrez les données pas à pas.','Drie onderwerpen. Ontdek marktdata stap voor stap.','Tre temi. Esplora i dati passo dopo passo.','Tres temas. Explora los datos paso a paso.'],
g1:['Oran Analizi','Odds Analysis','Quotenanalyse','Analyse des cotes','Odds-analyse','Analisi delle quote','Análisis de cuotas'],
gd1:['Oran değişimlerinin yönünü, zamanını ve büyüklüğünü okuyun.','Read the direction, timing and size of odds changes.','Richtung, Zeitpunkt und Stärke von Quotenänderungen verstehen.','Comprenez le sens, le moment et l’ampleur des variations.','Lees richting, timing en omvang van oddsveranderingen.','Comprendi direzione, tempi e ampiezza delle variazioni.','Comprende dirección, momento y magnitud de los cambios.'],
g2:['Para Akışı','Money Flow','Geldflüsse','Flux d’argent','Geldstromen','Flussi di denaro','Flujo de dinero'],
gd2:['Para dağılımını oran hareketleriyle birlikte inceleyin.','Read money distribution alongside odds movements.','Geldverteilung zusammen mit Quotenbewegungen lesen.','Lisez la répartition de l’argent avec les cotes.','Bekijk geldverdeling naast oddsbewegingen.','Leggi la distribuzione del denaro insieme alle quote.','Analiza la distribución del dinero junto con las cuotas.'],
g3:['Canlı Takip ve Alarmlar','Live Tracking & Alerts','Live-Tracking und Alarme','Suivi en direct et alertes','Live tracking en meldingen','Monitoraggio live e avvisi','Seguimiento en directo y alertas'],
gd3:['Maç içi verileri ve otomatik alarmları keşfedin.','Explore in-play data and automated alerts.','Live-Daten und automatische Alarme entdecken.','Découvrez les données en direct et les alertes.','Ontdek live data en automatische meldingen.','Esplora dati live e avvisi automatici.','Explora datos en directo y alertas automáticas.'],
read:['Rehberi oku','Read guide','Leitfaden lesen','Lire le guide','Lees de gids','Leggi la guida','Leer guía'],
tech:['Para, oran ve zaman verileri tek sistemde toplanır. Bağımsız motorlar kendi kriterlerine uyan maçları işaretler.','Money, odds and timing data are collected in one system. Independent engines flag matches that meet their criteria.','Geld-, Quoten- und Zeitdaten in einem System. Unabhängige Motoren markieren passende Spiele.','Argent, cotes et temps dans un système. Les moteurs signalent les matchs répondant à leurs critères.','Geld, odds en timing in één systeem. Engines markeren wedstrijden die aan hun criteria voldoen.','Denaro, quote e tempi in un sistema. I motori segnalano le partite conformi ai criteri.','Dinero, cuotas y tiempos en un sistema. Los motores señalan partidos que cumplen sus criterios.'],
signal:['Motorlar para yoğunlaşmasını, oran davranışını ve zaman içindeki değişimleri kendi kurallarına göre değerlendirir.','Engines evaluate money concentration, odds behavior and changes over time against their own rules.','Motoren prüfen Geldkonzentration, Quotenverhalten und zeitliche Änderungen nach eigenen Regeln.','Les moteurs évaluent la concentration, les cotes et leur évolution selon leurs règles.','Engines toetsen geldconcentratie, odds en veranderingen aan hun eigen regels.','I motori valutano concentrazione, quote e variazioni secondo le proprie regole.','Los motores evalúan concentración, cuotas y cambios según sus reglas.'],
signalShort:['Kriterlere uyan maçları otomatik olarak işaretler.','Automatically flags matches that meet defined criteria.','Markiert automatisch Spiele nach definierten Kriterien.','Signale les matchs répondant aux critères.','Markeert automatisch wedstrijden die aan criteria voldoen.','Segnala automaticamente le partite conformi ai criteri.','Señala automáticamente partidos que cumplen criterios.'],
about:['Futbol piyasalarındaki para akışı, oran hareketleri ve geçmiş kayıtlar tek platformda.','Football money flow, odds movements and historical records in one platform.','Geldflüsse, Quotenbewegungen und historische Daten auf einer Plattform.','Flux d’argent, variations de cotes et historiques sur une plateforme.','Geldstromen, oddsbewegingen en historische data op één platform.','Flussi di denaro, quote e dati storici in una piattaforma.','Flujos de dinero, cuotas e históricos en una plataforma.'],
about2:['Bağımsız motorlar maç öncesi verileri değerlendirir. Sonuçları grafiklerle inceleyin.','Independent engines evaluate pre-match data. Review results with charts.','Unabhängige Motoren prüfen Vorabdaten. Ergebnisse in Diagrammen ansehen.','Des moteurs indépendants évaluent les données avant match. Consultez les graphiques.','Engines toetsen pre-matchdata. Bekijk de resultaten in grafieken.','Motori indipendenti valutano i dati pre-partita. Consulta i grafici.','Motores independientes evalúan datos previos. Consulta los gráficos.'],
more:['Daha fazla bilgi','Learn more','Mehr erfahren','En savoir plus','Meer informatie','Scopri di più','Más información']
};
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||'';
function bind(e,k){if(!e)return;['data-i18n','data-i18n-html','data-v9','data-v6word','data-v8-label'].forEach(a=>e.removeAttribute(a));e.dataset.v10=k;e.textContent=t(k)}
function make(tag,k,cl){const e=document.createElement(tag);if(cl)e.className=cl;bind(e,k);return e}
function update(){ $$('[data-v10]').forEach(e=>{if(e.textContent!==t(e.dataset.v10))e.textContent=t(e.dataset.v10)})}
function about(){
 let grid=$('.adv-flow');if(!grid)return;
 const items=$$('.adv-flow-item',grid);
 bind($('[data-v9="advTitle"]'),'benefits');
 items.forEach((e,i)=>{bind($('h4',e),'b'+(i+1));bind($('p',e),'d'+(i+1));$('.adv-flow-dot',e)?.remove();});
 const first=document.createElement('div'),second=document.createElement('div');first.className='v10-benefit-primary';second.className='v10-benefit-secondary';
 const icons=['<path d="M2 20L10 12L17 15L28 4M21 4h7v7"/>','<path d="M3 7h24M3 15h16M3 23h10"/><circle cx="25" cy="22" r="3"/>','<path d="M3 24L10 17L15 20L27 5M20 5h7v7"/><path d="M3 4v20h24" opacity=".35"/>'];
 [0,2,4,1,3,5].forEach((i,j)=>{const e=items[i];if(!e)return;$('.v6-eyebrow',e).textContent=String(j+1).padStart(2,'0');if(j<3){let art=document.createElement('div');art.className='v10-benefit-icon';art.innerHTML='<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[j]+'</svg>';e.insertBefore(art,$('.adv-flow-text',e));first.append(e)}else second.append(e)});
 grid.classList.add('v10-benefits');grid.append(first,second);
 $$('[data-v9="aboutDesc"]').forEach(e=>bind(e,'about'));$$('[data-v9="aboutDesc2"]').forEach(e=>bind(e,'about2'));
}
function guide(){
 const grid=$('.hub-cards');if(!grid)return;grid.classList.add('v10-guide');
 bind($('.hub-content [data-i18n-html="rehber.intro"]'),'guideIntro');
 $$('.hub-card',grid).forEach((e,i)=>{bind($('h3',e),'g'+(i+1));bind($('.hub-card-body p',e),'gd'+(i+1));$('.hub-card-tags',e)?.remove();let footer=document.createElement('div');footer.className='v10-guide-footer';footer.append(make('span','read'));const arrow=$('.hub-card-arrow',e);if(arrow)footer.append(arrow);e.append(footer)});
}
function home(){
 $$('[data-v9="techDesc"]').forEach(e=>bind(e,'tech'));$$('.v6-signals-copy [data-v9="signalDesc"]').forEach(e=>bind(e,'signal'));
 bind($('#v5-feature-7 .feat-desc'),'signalShort');
 // Avoid repeating the same analysis pitch in every feature; retain the main descriptions and the risk caveat.
 for(const id of [2,3,4,5,6])$('#v5-feature-'+id+' .feat-why')?.remove();
 // The second sentence on money flow is an important limitation; retain it.
 const section=$('#cekirdek-ozellikler');if(section)section.classList.add('v10-features');
}
function init(){let path=location.pathname;if(path==='/nedir')about();if(path==='/rehber')guide();if(path==='/')home();if(path==='/analysis')$$('.v6-signals-copy [data-v9="signalDesc"]').forEach(e=>bind(e,'signal'));update();window.addEventListener('i18n:change',update)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();

;
(()=>{'use strict';
function init(){
const root=document.querySelector('#features'),old=root?.querySelector('.statsBar');if(!old||location.pathname!=='/')return;
const langs=['tr','en','de','fr','nl','it','es'];
const copy={
features:['Özellikler','Features','Funktionen','Fonctions','Functies','Funzionalità','Funciones'],
alerts:['Alarmlar','Alerts','Alarme','Alertes','Meldingen','Avvisi','Alertas'],
markets:['Temel market','Core markets','Kernmärkte','Marchés clés','Kernmarkten','Mercati principali','Mercados principales'],
engines:['Motor tanımı','Engine definitions','Motordefinitionen','Moteurs définis','Enginedefinities','Motori definiti','Motores definidos'],
engineDesc:['Bağımsız maç analizi','Independent match analysis','Unabhängige Spielanalyse','Analyse indépendante','Onafhankelijke wedstrijdanalyse','Analisi indipendente','Análisis independiente'],
monitor:['Takip hedefi','Monitoring goal','Überwachungsziel','Objectif de suivi','Monitoringdoel','Obiettivo di monitoraggio','Objetivo de seguimiento'],
monitorDesc:['Kesintisiz piyasa takibi','Continuous market monitoring','Kontinuierliche Marktbeobachtung','Suivi continu du marché','Continue marktmonitoring','Monitoraggio continuo','Seguimiento continuo'],
match:['Maç içi takip','In-play tracking','Live-Spielverfolgung','Suivi en direct','Live wedstrijdtracking','Monitoraggio live','Seguimiento en directo'],
matchDesc:['Oran ve para hareketleri','Odds & money movements','Quoten und Geldbewegungen','Cotes et flux d’argent','Odds en geldstromen','Quote e flussi di denaro','Cuotas y flujos de dinero'],
types:['Alarm türü','Alert types','Alarmtypen','Types d’alertes','Meldingstypen','Tipi di avviso','Tipos de alerta'],
typesDesc:['Sharp · Big Money · MIM','Sharp · Big Money · MIM','Sharp · Big Money · MIM','Sharp · Big Money · MIM','Sharp · Big Money · MIM','Sharp · Big Money · MIM','Sharp · Big Money · MIM'],
volume:['Hacim artışı','Volume changes','Volumenänderungen','Variations de volume','Volumeveranderingen','Variazioni di volume','Cambios de volumen'],
volumeDesc:['Olağan dışı para girişi','Unusual money inflow','Ungewöhnlicher Geldzufluss','Flux inhabituels','Ongewone geldinstroom','Flussi insoliti','Flujos inusuales'],
odds:['Oran düşüşü','Odds drops','Quotenrückgang','Baisses de cotes','Dalende odds','Calo delle quote','Caídas de cuotas'],
oddsDesc:['Belirlenen oran hareketleri','Defined odds movements','Definierte Quotenbewegungen','Variations définies','Vastgelegde oddsbewegingen','Movimenti definiti','Movimientos definidos'],
share:['Para yönü','Money direction','Geldrichtung','Direction des flux','Geldrichting','Direzione dei flussi','Dirección del dinero'],
shareDesc:['Hacim lideri değişimi','Volume leader changes','Wechsel des Volumenführers','Changement de leader','Wisseling volumeleider','Cambio del leader','Cambio de líder'],
exploreFeatures:['Tüm özellikleri keşfet','Explore all features','Alle Funktionen entdecken','Explorer les fonctions','Bekijk alle functies','Esplora le funzionalità','Explorar funciones'],
exploreAlerts:['Alarm türlerini incele','Explore alert types','Alarmtypen entdecken','Explorer les alertes','Bekijk meldingstypen','Esplora gli avvisi','Explorar alertas'],
note:['İşlevlerin şematik gösterimi','Illustration of platform features','Schematische Funktionsübersicht','Illustration des fonctionnalités','Schematische weergave','Schema delle funzionalità','Ilustración de funciones'],
live:['CANLI','LIVE','LIVE','LIVE','LIVE','LIVE','LIVE'],
};
const tr=k=>copy[k]?.[langs.indexOf(window.SXFI18n?.current()||'en')]||copy[k]?.[1]||'';
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const art={
markets:'<path d="M8 15H102M8 35H102M8 55H102" stroke="#343e36"/><path class="v11-trace" d="M8 15H50L65 8H102M8 35H35L57 43H102M8 55H41L64 48H102" stroke="#4ade80" fill="none" stroke-width="1.6"/><circle cx="102" cy="8" r="2" fill="#4ade80"/><circle cx="102" cy="43" r="2" fill="#4ade80"/><circle cx="102" cy="48" r="2" fill="#4ade80"/>',
engines:Array.from({length:14},(_,i)=>'<rect class="v11-node" x="'+(12+i%5*19)+'" y="'+(8+Math.floor(i/5)*18)+'" width="11" height="11" rx="1" style="--delay:'+i*95+'ms" fill="'+(i%4===2?'#4ade80':'#2d4934')+'"/>').join(''),
monitor:'<circle cx="55" cy="32" r="24" stroke="#2e3d30" fill="none"/><circle cx="55" cy="32" r="16" stroke="#2e3d30" fill="none" stroke-dasharray="2 4"/><path class="v11-orbit" d="M55 8A24 24 0 0 1 79 32" fill="none" stroke="#4ade80" stroke-width="2" stroke-linecap="round"/><circle cx="55" cy="32" r="3" fill="#4ade80"/><circle class="v11-pulse" cx="55" cy="32" r="10" fill="#4ade80"/>',
live:'<path d="M8 32H102" stroke="#314034" stroke-dasharray="2 4"/><path class="v11-trace" d="M8 32H23L33 20L43 43L53 12L63 32H102" stroke="#4ade80" stroke-width="1.8" fill="none" stroke-linejoin="round"/><circle class="v11-pulse" cx="102" cy="32" r="8" fill="#4ade80"/><circle cx="102" cy="32" r="2.7" fill="#4ade80"/>',
types:Array.from({length:6},(_,i)=>'<rect class="v11-node" x="'+(20+i%3*26)+'" y="'+(13+Math.floor(i/3)*23)+'" width="17" height="14" rx="2" fill="#233729" stroke="#4ade80" stroke-width=".6" style="--delay:'+i*125+'ms"/>').join(''),
volume:[12,17,22,16,29,43,53].map((h,i)=>'<rect class="v11-bar" x="'+(10+i*14)+'" y="'+(59-h)+'" width="8" height="'+h+'" fill="#4ade80" opacity="'+(.22+i*.12)+'" style="--delay:'+i*80+'ms"/>').join(''),
odds:'<path class="v11-trace" d="M8 12H27L36 23H54L63 35H79L89 52H102" fill="none" stroke="#4ade80" stroke-width="1.8"/><circle cx="102" cy="52" r="3" fill="#4ade80"/>',
share:'<path d="M8 18L27 23L48 32L67 42L102 49" fill="none" stroke="#718275" stroke-width="1.6"/><path class="v11-trace" d="M8 49L27 43L48 32L67 20L102 12" fill="none" stroke="#4ade80" stroke-width="1.8"/><circle class="v11-pulse" cx="48" cy="32" r="9" fill="#4ade80"/><circle cx="48" cy="32" r="2.7" fill="#4ade80"/>'
};
const sets=[
[['03','markets','1X2 · O/U 2.5 · BTTS','markets',3],['14','engines','engineDesc','engines',14],['24/7','monitor','monitorDesc','monitor'],['live','match','matchDesc','live']],
[['06','types','typesDesc','types',6],['↑','volume','volumeDesc','volume'],['↓','odds','oddsDesc','odds'],['↔','share','shareDesc','share']]
];
const band=document.createElement('div');band.className='v11-band';band.innerHTML='<div class="v11-top"><div class="v11-tabs" role="tablist" aria-label="SXF"><span class="v11-tab-indicator"></span><button id="v11-features-tab" type="button" role="tab" aria-controls="v11-panel" data-tab="0"></button><button id="v11-alerts-tab" type="button" role="tab" aria-controls="v11-panel" data-tab="1"></button></div><a class="v11-explore" href="#cekirdek-ozellikler"><span></span><b aria-hidden="true">↗</b></a></div><div class="v11-panel" id="v11-panel" role="tabpanel" aria-labelledby="v11-features-tab"></div><div class="v11-foot"><span class="v11-foot-line"></span><span class="v11-note"></span></div>';
old.replaceWith(band);root.querySelector('.mobile-shortcut-nav')?.remove();
const panel=band.querySelector('.v11-panel'),buttons=[...band.querySelectorAll('[role=tab]')],explore=band.querySelector('.v11-explore');
let active=0,seen=false,raf=0;
function count(){cancelAnimationFrame(raf);const nums=[...panel.querySelectorAll('[data-count]')];if(reduced){nums.forEach(n=>n.textContent=String(+n.dataset.count).padStart(2,'0'));return}let start=performance.now();const frame=now=>{let f=Math.min(1,(now-start)/780);nums.forEach(n=>n.textContent=String(Math.round(+n.dataset.count*(1-Math.pow(1-f,3)))).padStart(2,'0'));if(f<1)raf=requestAnimationFrame(frame)};raf=requestAnimationFrame(frame)}
function localize(){buttons[0].textContent=tr('features');buttons[1].textContent=tr('alerts');explore.firstElementChild.textContent=tr(active?'exploreAlerts':'exploreFeatures');band.querySelector('.v11-note').textContent=tr('note');panel.querySelectorAll('[data-copy]').forEach(e=>e.textContent=tr(e.dataset.copy))}
function select(i){active=i;band.dataset.tab=i;buttons.forEach((b,j)=>{b.setAttribute('aria-selected',String(i===j));b.tabIndex=i===j?0:-1});panel.setAttribute('aria-labelledby',buttons[i].id);explore.href=i?'#alarms':'#cekirdek-ozellikler';
panel.innerHTML=sets[i].map(([n,title,desc,graphic,num],j)=>'<article class="v11-metric'+(!i&&j===1?' v11-highlight':'')+'"><div class="v11-art" aria-hidden="true"><svg viewBox="0 0 110 64">'+art[graphic]+'</svg></div><div class="v11-number" '+(num?'data-count="'+num+'"':n==='live'?'data-copy="live"':'')+'>'+ (n==='live'?tr('live'):n)+'</div><h3 data-copy="'+title+'"></h3><p '+(copy[desc]?'data-copy="'+desc+'"':'')+'>'+(copy[desc]?'':desc)+'</p></article>').join('');
localize();panel.classList.remove('v11-enter');void panel.offsetWidth;panel.classList.add('v11-enter');if(seen)count()}
buttons.forEach((b,i)=>{b.addEventListener('click',()=>select(i));b.addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();const j=e.key==='Home'?0:e.key==='End'?1:1-active;select(j);buttons[j].focus()}})});
window.addEventListener('i18n:change',localize);
select(0);
if(reduced){seen=true;count()}else{const observer=new IntersectionObserver(es=>{for(const e of es){band.classList.toggle('v11-visible',e.isIntersecting);if(e.isIntersecting&&!seen){seen=true;count()}}},{threshold:.12});observer.observe(band)}
const badge=document.querySelector('.v4-preview-link');if(badge)badge.textContent='SXF V11 · PREVIEW ↗';
}
if(document.readyState==='loading'||document.readyState==='interactive')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();

;
(()=>{'use strict';
async function init(){
 if(location.pathname!=='/')return;
 const old=document.getElementById('landingAlertBand');if(!old)return;
 const langs=['tr','en','de','fr','nl','it','es'];
 const words={
 selection:['Seçim','Selection','Auswahl','Sélection','Selectie','Selezione','Selección'],
 draw:['Beraberlik','Draw','Unentschieden','Match nul','Gelijkspel','Pareggio','Empate'],
 over:['Üst 2.5','Over 2.5','Über 2,5','Plus de 2,5','Meer dan 2,5','Over 2,5','Más de 2,5'],
 goals:['Toplam gol','Total goals','Gesamttore','Total de buts','Totaal goals','Totale gol','Total de goles'],
 notice:['Temsili oran düşüşü alarmları','Illustrative odds drop alerts','Beispiel-Quotenalarme','Exemples de baisses de cotes','Voorbeeld van oddsalarms','Esempi di calo quote','Ejemplos de caídas de cuotas'],
 pause:['Duraklat','Pause','Pause','Pause','Pauze','Pausa','Pausa'],
 play:['Devam et','Resume','Fortsetzen','Reprendre','Hervatten','Riprendi','Reanudar'],
 next:['Sonraki alarmlar','Next alerts','Nächste Alarme','Alertes suivantes','Volgende meldingen','Avvisi successivi','Siguientes alertas'],
 prev:['Önceki alarmlar','Previous alerts','Vorherige Alarme','Alertes précédentes','Vorige meldingen','Avvisi precedenti','Alertas anteriores']
 };
 const lang=()=>window.SXFI18n?.current()||'en';
 const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||k;
 words.under=['Alt 2.5','Under 2.5','Unter 2,5','Moins de 2,5','Onder 2,5','Under 2,5','Menos de 2,5'];
 words.yes=['KG Var','BTTS Yes','Beide treffen: Ja','Les deux marquent : oui','Beide scoren: ja','Gol: sì','Ambos marcan: sí'];
 words.no=['KG Yok','BTTS No','Beide treffen: Nein','Les deux marquent : non','Beide scoren: nee','Gol: no','Ambos marcan: no'];
 words.notice=['Kayıtlı oran düşüşü alarmları','Recorded odds drop alerts','Archivierte Quotenalarme','Alertes de baisse enregistrées','Opgenomen oddsalerts','Avvisi di calo registrati','Alertas de caída registradas'];
 words.empty=['Kayıtlı alarm bulunamadı','No recorded alerts available','Keine archivierten Alarme','Aucune alerte enregistrée','Geen opgenomen meldingen','Nessun avviso registrato','Sin alertas registradas'];
 let data=[],captured=null;
 async function refreshData(){try{const r=await fetch('/api/website/dropping');if(r.ok){const snapshot=await r.json();if(snapshot.captured_at===captured)return false;captured=snapshot.captured_at;data=(snapshot.items||[]).filter(a=>['L1','L2','L3'].includes(a.level)&&['1','2','X','O2.5','U2.5','YES','NO'].includes(a.selection)&&Number.isFinite(a.drop_pct)&&a.drop_pct>0).map(a=>[a.level,a.home,a.away,a.selection,a.drop_pct,a.trigger_at]);return true}}catch{}return false}
 await refreshData();
 const band=document.createElement('section');band.className='v12-alert-band';band.setAttribute('aria-label',t('notice'));
 band.innerHTML='<div class="v12-feed-label"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6l6 6 4-3 8 9m-6 0h6v-6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg><div><span class="v12-feed-title">DROPPING ODDS</span><span class="v12-demo"></span></div></div><div class="v12-feed-window" tabindex="0"><div class="v12-feed-track"></div></div><button class="v12-feed-pause" type="button"></button>';
 old.replaceWith(band);
 const track=band.querySelector('.v12-feed-track'),win=band.querySelector('.v12-feed-window'),pause=band.querySelector('button');
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 let paused=reduced.matches;
 function state(){
 band.classList.toggle('v12-paused',paused);
 pause.title=t(paused?'play':'pause');pause.setAttribute('aria-label',pause.title);pause.setAttribute('aria-pressed',String(paused));
 pause.innerHTML=paused?'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 4l9 6-9 6z" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>':'<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 5v10M13 5v10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
 }
 const el=(tag,cl,txt)=>{const e=document.createElement(tag);if(cl)e.className=cl;if(txt!==undefined)e.textContent=txt;return e};
 function render(){
 band.setAttribute('aria-label',t('notice'));const tag=band.querySelector('.v12-demo');tag.title=t('notice');tag.textContent=captured?({tr:'KAYIT',en:'ARCHIVE',de:'ARCHIV',fr:'ARCHIVE',nl:'ARCHIEF',it:'ARCHIVIO',es:'ARCHIVO'}[lang()]||'ARCHIVE'):'';if(captured)tag.title=t('notice')+' · '+new Date(captured).toLocaleString(lang(),{timeZone:'Europe/Istanbul'});tag.setAttribute('aria-label',t('notice'));
 const group=el('div','v12-feed-group');
 for(const [level,home,away,sel,drop,trigger] of data){
 const market=sel==='O2.5'?'O/U 2.5':'1X2';
 const choice=sel==='1'?home+' (1)':sel==='2'?away+' (2)':sel==='X'?t('draw')+' (X)':t({'O2.5':'over','U2.5':'under','YES':'yes','NO':'no'}[sel]);
 const value='−'+drop.toLocaleString(lang(),{minimumFractionDigits:1,maximumFractionDigits:1})+'%';
 const item=el('article','v12-feed-item');item.dataset.alarmType='dropping';item.dataset.level=level;item.title=new Date(trigger).toLocaleString(lang(),{timeZone:'Europe/Istanbul'});
 const main=el('div','v12-item-main');
 main.append(el('span','v12-match',home+' – '+away));
 const meta=el('div','v12-meta');
 meta.append(el('span','v12-selection',t('selection')+': '+choice));main.append(meta);
 const result=el('div','v12-result');result.append(el('strong','v12-value',value),el('span','v12-kind',level));
 item.append(main,result);group.append(item);
 }
 if(!data.length){track.replaceChildren(el('span','v14-ticker-empty',t('empty')));pause.hidden=true;band.classList.add('v12-paused');return}pause.hidden=false;const clone=group.cloneNode(true);clone.setAttribute('aria-hidden','true');track.replaceChildren(group,clone);
 function speed(){const width=group.getBoundingClientRect().width;track.style.setProperty('--v12-duration',Math.max(48,width/30)+'s')}
 speed();state();
 }
 pause.onclick=()=>{paused=!paused;if(!paused)win.scrollLeft=0;state()};
 reduced.addEventListener('change',e=>{paused=e.matches;state()});
 window.addEventListener('i18n:change',render);render();
 let refreshing=false;setInterval(async()=>{if(refreshing||document.hidden||paused||band.matches(':hover')||band.contains(document.activeElement))return;refreshing=true;try{if(await refreshData())render()}finally{refreshing=false}},60000);
 if('IntersectionObserver'in window)new IntersectionObserver(es=>band.classList.toggle('v12-offscreen',!es[0].isIntersecting)).observe(band);
 const badge=document.querySelector('.v4-preview-link');if(badge)badge.textContent='SXF V14 · PREVIEW ↗';
}
if(document.readyState==='loading'||document.readyState==='interactive')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],path=location.pathname;
const langs=['tr','en','de','fr','nl','it','es'];
const words={
about:['SmartXFlow nedir?','What is SmartXFlow?','Was ist SmartXFlow?','Qu’est-ce que SmartXFlow ?','Wat is SmartXFlow?','Cos’è SmartXFlow?','¿Qué es SmartXFlow?'],
odds:['Oran analizi','Odds analysis','Quotenanalyse','Analyse des cotes','Odds-analyse','Analisi delle quote','Análisis de cuotas'],
money:['Para akışı','Money flow','Geldflüsse','Flux d’argent','Geldstromen','Flussi di denaro','Flujo de dinero'],
live:['Canlı takip ve alarmlar','In-play tracking & alerts','Live-Tracking und Alarme','Suivi en direct et alertes','Live tracking en meldingen','Monitoraggio live e avvisi','Seguimiento en directo y alertas'],
signal:['Sinyal Motorları','Signal Engines','Signalmotoren','Moteurs de signaux','Signaalengines','Motori di segnali','Motores de señales'],
signalGuide:['Sinyalleri anlamak','Understanding signals','Signale verstehen','Comprendre les signaux','Signalen begrijpen','Comprendere i segnali','Comprender las señales'],
signalDesc:['Motorların neyi işaretlediğini ve verileri nasıl değerlendirdiğini öğrenin.','Learn what engines flag and how they evaluate data.','Erfahren Sie, was Motoren markieren und wie sie Daten bewerten.','Comprenez ce que les moteurs signalent et comment ils évaluent les données.','Leer wat engines markeren en hoe ze data beoordelen.','Scopri cosa segnalano i motori e come valutano i dati.','Aprende qué señalan los motores y cómo evalúan los datos.'],
signal1:['Motorlar farklı veri örüntülerini tanımlı kurallarla değerlendirir. Bir sinyal, maçın bu koşulları karşıladığı anlamına gelir.','Engines evaluate different data patterns against defined rules. A signal means a match meets those conditions.','Motoren prüfen Datenmuster anhand fester Regeln. Ein Signal zeigt, dass ein Spiel diese Bedingungen erfüllt.','Les moteurs évaluent des motifs selon des règles définies. Un signal indique qu’un match remplit ces conditions.','Engines toetsen datapatronen aan vaste regels. Een signaal betekent dat een wedstrijd aan die voorwaarden voldoet.','I motori valutano schemi di dati secondo regole definite. Un segnale indica che una partita soddisfa tali condizioni.','Los motores evalúan patrones con reglas definidas. Una señal indica que un partido cumple esas condiciones.'],
signal2:['Sinyal, alarmdan farklıdır: alarm belirli bir hareketi, motor ise bir analiz kuralını işaretler. Eksik veri sinyal oluşmasını engelleyebilir.','A signal differs from an alert: alerts flag a movement, engines evaluate a rule. Missing data may prevent a signal.','Ein Alarm markiert eine Bewegung; ein Motor prüft eine Regel. Fehlende Daten können ein Signal verhindern.','Une alerte signale un mouvement ; un moteur vérifie une règle. Des données manquantes peuvent empêcher un signal.','Een melding markeert een beweging; een engine toetst een regel. Ontbrekende data kunnen een signaal verhinderen.','Un avviso segnala un movimento; un motore verifica una regola. Dati mancanti possono impedire un segnale.','Una alerta señala un movimiento; un motor evalúa una regla. La falta de datos puede impedir una señal.'],
limit:['Bu veriler maç sonucunu veya kazancı garanti etmez.','These data do not guarantee outcomes or profit.','Diese Daten garantieren weder Ergebnisse noch Gewinne.','Ces données ne garantissent ni résultat ni gain.','Deze data garanderen geen uitslag of winst.','Questi dati non garantiscono risultati o profitti.','Estos datos no garantizan resultados ni ganancias.'],
guideCount:['Piyasa verilerini adım adım keşfedin.','Explore market data step by step.','Marktdaten Schritt für Schritt entdecken.','Découvrez les données étape par étape.','Ontdek marktdata stap voor stap.','Esplora i dati passo dopo passo.','Explora los datos paso a paso.'],
read:['Rehberi oku','Read guide','Leitfaden lesen','Lire le guide','Lees de gids','Leggi la guida','Leer guía'],
record:['Kayıtlı örnek · Güncel akış değil','Archived example · Not a live feed','Archivbeispiel · Kein Live-Feed','Exemple archivé · Pas de flux direct','Archiefvoorbeeld · Geen live feed','Esempio storico · Non in diretta','Ejemplo archivado · No en directo'],
signalNote:['Motor tanımları · Önizleme','Engine definitions · Preview','Motordefinitionen · Vorschau','Définitions · Aperçu','Enginedefinities · Voorbeeld','Definizioni · Anteprima','Definiciones · Vista previa'],
coreSummary:['Piyasa takibi','Market monitoring','Marktüberwachung','Suivi du marché','Marktmonitoring','Monitoraggio del mercato','Seguimiento del mercado'],
proSummary:['Core özellikleri dahil','All Core features included','Alle Core-Funktionen enthalten','Toutes les fonctions Core incluses','Alle Core-functies inbegrepen','Tutte le funzioni Core incluse','Todas las funciones Core incluidas'],
plans:['Paketleri karşılaştır','Compare plans','Tarife vergleichen','Comparer les offres','Vergelijk abonnementen','Confronta i piani','Comparar planes'],
planTitle:['İhtiyacınıza uygun paket','Choose your plan','Wählen Sie Ihren Tarif','Choisissez votre offre','Kies je abonnement','Scegli il tuo piano','Elige tu plan'],
oddsIntro:['Oran, bir seçeneğin fiyatıdır. Değişimi zaman içinde izleyin; tek bir hareket sonucu açıklamaz.','Odds are the price of a selection. Track changes over time; one move does not explain an outcome.','Quoten sind der Preis einer Auswahl. Verfolgen Sie Änderungen im Zeitverlauf; eine Bewegung erklärt kein Ergebnis.','Une cote est le prix d’une sélection. Suivez son évolution ; un mouvement ne suffit pas à expliquer un résultat.','Odds zijn de prijs van een selectie. Volg veranderingen; één beweging verklaart geen uitslag.','La quota è il prezzo di una selezione. Osservane le variazioni; un movimento non spiega un risultato.','La cuota es el precio de una selección. Observa sus cambios; un movimiento no explica un resultado.'],
oddsRead:['Oran düştüğünde fiyat azalır; yükseldiğinde artar. Haberler, talep veya risk yönetimi etkili olabilir. Tek başına oran, parayı kimin yatırdığını göstermez.','A falling price means shorter odds; a rising price means longer odds. News, demand or risk management may contribute. Odds alone do not identify who placed money.','Sinkende Quoten bedeuten einen niedrigeren Preis; steigende einen höheren. Nachrichten, Nachfrage oder Risikomanagement können wirken. Quoten zeigen nicht, wer Geld eingesetzt hat.','Une baisse réduit la cote, une hausse l’augmente. Actualité, demande ou gestion du risque peuvent intervenir. La cote seule n’identifie pas les parieurs.','Dalende odds betekenen een lagere prijs; stijgende een hogere. Nieuws, vraag of risicobeheer kan meespelen. Odds tonen niet wie geld inzet.','Quote in calo indicano un prezzo minore, quote in aumento uno maggiore. Notizie, domanda o gestione del rischio possono incidere. Le quote non identificano chi punta.','Una bajada reduce el precio y una subida lo aumenta. Noticias, demanda o gestión de riesgo pueden influir. Las cuotas no identifican quién apuesta.'],
oddsExample:['Örnek: 2,00 → 1,80. Oran %10 düşmüştür. Bu değişim, maç sonucunun kesinleştiği anlamına gelmez.','Example: 2.00 → 1.80. The odds fell by 10%. This does not determine the match outcome.','Beispiel: 2,00 → 1,80. Die Quote sank um 10 %. Das bestimmt nicht den Spielausgang.','Exemple : 2,00 → 1,80. La cote baisse de 10 %. Cela ne détermine pas le résultat.','Voorbeeld: 2,00 → 1,80. De odds dalen 10%. Dat bepaalt de uitslag niet.','Esempio: 2,00 → 1,80. La quota scende del 10%. Ciò non determina il risultato.','Ejemplo: 2,00 → 1,80. La cuota baja un 10%. Esto no determina el resultado.'],
odds3:['Düşüşün büyüklüğünü, zamanını ve geçmiş hacmi birlikte inceleyin. Düşüşün nedeni yalnızca bu verilerden kesin olarak belirlenemez.','Compare the size and timing of the drop with recorded volume. The reason cannot be established from these data alone.','Vergleichen Sie Stärke und Zeitpunkt mit dem Volumen. Die Ursache lässt sich daraus allein nicht bestimmen.','Comparez l’ampleur et le moment de la baisse au volume. Ces seules données ne suffisent pas à en établir la cause.','Vergelijk omvang en timing met het volume. De oorzaak kan hiermee niet zeker worden vastgesteld.','Confronta entità e tempi del calo con il volume. Questi dati da soli non ne stabiliscono la causa.','Compara magnitud y momento de la caída con el volumen. Estos datos por sí solos no determinan su causa.'],
moneyIntro:['Moneyway, kaydedilen toplam tutarı ve seçeneklere dağılımını gösterir. Tüm bahis piyasasının eksiksiz görünümü değildir.','Moneyway shows recorded volume and its distribution by selection. It is not a complete view of the entire betting market.','Moneyway zeigt erfasstes Volumen und dessen Verteilung. Es bildet nicht den gesamten Wettmarkt ab.','Moneyway indique le volume enregistré et sa répartition. Il ne représente pas l’ensemble du marché.','Moneyway toont geregistreerd volume en verdeling. Het omvat niet de hele markt.','Moneyway mostra volume registrato e distribuzione. Non rappresenta l’intero mercato.','Moneyway muestra volumen registrado y distribución. No representa todo el mercado.'],
moneyRead:['Yüksek para yüzdesi, toplam hacim bilinmeden yeterli değildir. Pay ve tutarı ayrı ayrı okuyun.','A high money share is not sufficient without total volume. Read share and amount separately.','Ein hoher Geldanteil reicht ohne Gesamtvolumen nicht aus. Anteil und Betrag getrennt betrachten.','Une part élevée ne suffit pas sans volume total. Examinez part et montant séparément.','Een hoog geldaandeel is niet genoeg zonder totaal volume. Lees aandeel en bedrag apart.','Una quota elevata non basta senza il volume totale. Leggi percentuale e importo separatamente.','Un porcentaje alto no basta sin el volumen total. Lee porcentaje e importe por separado.'],
moneyExample:['Örnek: £1.000 toplam hacmin %60’ı £600’dür. £10.000 hacimde aynı pay £6.000 eder.','Example: 60% of £1,000 is £600. The same share of £10,000 is £6,000.','Beispiel: 60 % von £1.000 sind £600. Bei £10.000 sind es £6.000.','Exemple : 60 % de £1 000 font £600. Sur £10 000, cela fait £6 000.','Voorbeeld: 60% van £1.000 is £600. Bij £10.000 is dat £6.000.','Esempio: il 60% di £1.000 è £600. Su £10.000 è £6.000.','Ejemplo: el 60% de £1.000 son £600. De £10.000 son £6.000.'],
money2:['Para payı ile oran aynı veya farklı yönde değişebilir. Bu ilişki, inceleme için bir veri örüntüsüdür; içeriden bilgi veya manipülasyon kanıtı değildir.','Money share and odds can move together or diverge. This is a pattern to examine, not proof of insider information or manipulation.','Geldanteile und Quoten können sich gemeinsam oder unterschiedlich entwickeln. Das ist ein Datenmuster, kein Beweis für Insiderwissen oder Manipulation.','Parts d’argent et cotes peuvent converger ou diverger. C’est un motif à examiner, pas une preuve d’information privilégiée ou de manipulation.','Geldaandeel en odds kunnen samen of uiteen bewegen. Dit is een patroon, geen bewijs van voorkennis of manipulatie.','Percentuali e quote possono convergere o divergere. È uno schema da esaminare, non una prova di informazioni riservate o manipolazione.','Porcentaje y cuotas pueden converger o divergir. Es un patrón, no prueba de información privilegiada o manipulación.'],
liveIntro:['Alarmlar belirli hacim, oran veya para dağılımı değişikliklerini işaretler. Canlı veriler mevcut olduğunda ayrıca incelenebilir.','Alerts flag defined changes in volume, odds or money distribution. In-play data can be reviewed when available.','Alarme markieren definierte Änderungen von Volumen, Quoten oder Geldverteilung. Live-Daten können bei Verfügbarkeit geprüft werden.','Les alertes signalent des variations définies de volume, de cotes ou de répartition. Les données en direct sont consultables lorsqu’elles sont disponibles.','Meldingen markeren vastgelegde veranderingen in volume, odds of verdeling. Live data is te bekijken indien beschikbaar.','Gli avvisi segnalano variazioni definite di volume, quote o distribuzione. I dati live sono consultabili quando disponibili.','Las alertas señalan cambios definidos de volumen, cuotas o distribución. Los datos en directo se consultan cuando están disponibles.'],
live1:['Dropping Odds oran düşüşünü, Big Money olağan dışı para girişini, Volume Shock hacimdeki ani değişimi işaretler. Alarmın anlamı kullanılan kurala bağlıdır.','Dropping Odds flags a price drop; Big Money flags unusually large inflows; Volume Shock flags sudden volume changes. Meaning depends on the rule.','Dropping Odds markiert Quotenrückgänge, Big Money große Zuflüsse und Volume Shock plötzliche Volumenänderungen. Die Bedeutung hängt von der Regel ab.','Dropping Odds signale une baisse, Big Money un afflux important et Volume Shock une variation soudaine de volume. Le sens dépend de la règle.','Dropping Odds markeert een daling, Big Money grote instroom en Volume Shock plotselinge volumewijzigingen. De betekenis hangt af van de regel.','Dropping Odds segnala un calo, Big Money flussi elevati e Volume Shock variazioni improvvise di volume. Il significato dipende dalla regola.','Dropping Odds señala caídas, Big Money entradas grandes y Volume Shock cambios bruscos de volumen. El significado depende de la regla.'],
live2:['Maç içindeki oran değişimlerini skor ve maç zamanı ile birlikte okuyun. Kayıtların güncelliğini ve veri kapsamını kontrol edin.','Read in-play changes alongside score and match time. Check data freshness and coverage.','Live-Änderungen zusammen mit Spielstand und Spielzeit betrachten. Aktualität und Abdeckung prüfen.','Lisez les variations en direct avec le score et le temps de jeu. Vérifiez la fraîcheur et la couverture des données.','Bekijk live wijzigingen naast stand en speeltijd. Controleer actualiteit en dekking.','Leggi le variazioni live insieme a punteggio e tempo di gioco. Verifica aggiornamento e copertura.','Lee cambios en directo junto al marcador y el tiempo de juego. Comprueba actualidad y cobertura.'],
live3:['Alarmı açın, ilgili maçın geçmişini inceleyin ve hareketin bağlamını kontrol edin. Bir alarm kesin sonuç tahmini değildir.','Open the alert, review the match history and check the context. An alert is not a certain outcome prediction.','Öffnen Sie den Alarm, prüfen Sie den Spielverlauf und Kontext. Ein Alarm ist keine sichere Prognose.','Ouvrez l’alerte, examinez l’historique et le contexte. Une alerte n’est pas une prédiction certaine.','Open de melding, bekijk de wedstrijdhistorie en context. Een melding is geen zekere voorspelling.','Apri l’avviso, esamina lo storico e il contesto. Un avviso non è una previsione certa.','Abre la alerta, revisa el historial y contexto. Una alerta no es una predicción segura.'],
example:['Temsili örnek','Illustrative example','Rechenbeispiel','Exemple illustratif','Rekenvoorbeeld','Esempio illustrativo','Ejemplo ilustrativo'],
};
const lang=()=>window.SXFI18n?.current()||'en';
const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||'';
function bind(e,k){if(!e)return;['data-i18n','data-i18n-html','data-v9','data-v10','data-v6word','data-v8-label'].forEach(a=>e.removeAttribute(a));e.dataset.v13=k;e.dataset.noI18n='1';e.textContent=t(k)}
function make(tag,k,cl){let e=document.createElement(tag);if(cl)e.className=cl;bind(e,k);return e}
function plain(tag,text,cl){let e=document.createElement(tag);if(cl)e.className=cl;e.textContent=text;return e}
function refresh(){
 $$('[data-v13]').forEach(e=>e.textContent=t(e.dataset.v13));
 let k=path==='/analysis'?'signal':path==='/nedir'?'about':path==='/rehber/oran-analizi'?'odds':path==='/rehber/para-hareketi'?'money':path==='/rehber/canli-oran-takibi'?'live':null;
 if(k)document.title=t(k)+' | SmartXFlow';
}
function home(){
 const original=$('.v6-signal-feature .v6-flow');
 if(original){
  const holder=document.createElement('div');holder.className='v13-signal-preview';
  holder.innerHTML='<svg viewBox="0 0 300 130" aria-hidden="true"><g stroke="#303830" fill="none"><path d="M15 30H285M15 65H285M15 100H285" stroke-dasharray="3 5"/><path d="M20 90L65 85L110 61L155 68L200 29L280 20" stroke="#4ade80" stroke-width="2"/></g><circle cx="200" cy="29" r="5" fill="#4ade80"/><circle cx="200" cy="29" r="12" fill="#4ade80" opacity=".12"/><rect x="169" y="43" width="62" height="18" fill="#102017" stroke="#384c3c"/><text x="200" y="55" text-anchor="middle" font-size="9" fill="#d6e7d7">SIGNAL</text></svg>';
  original.replaceWith(holder);
 }

 // Keep the mobile product preview closer to the main introduction.
 const pricing=document.createElement('section');pricing.className='v13-plan-teaser';
 const left=document.createElement('div');left.append(make('h2','planTitle'));
 const body=document.createElement('div');body.className='v13-plan-mini';
 [['CORE','coreSummary'],['PRO','proSummary']].forEach(([name,k])=>{const a=document.createElement('a');a.href='/pricing';a.append(plain('strong',name),make('span',k));body.append(a)});
 let link=make('a','plans','v6-link');link.href='/pricing';left.append(link);pricing.append(left,body);
 const cta=$('.cta-section');if(cta)cta.before(pricing);

}
function about(){
 bind($('.v6-about-intro h1'),'about');
 $('.why-section')?.remove();$('#mac-sinyalleri')?.remove();
}
function analysis(){
 // Keep the original live analyst view and access controls.
 for(const e of $$('.v6-data-note')){e.hidden=true;e.setAttribute('aria-hidden','true');e.classList.add('v13-legacy-hidden')}
 bind($('.v6-analysis-note'),'signalNote');
 const dir=$('.v6-engine-directory');if(!dir)return;
 const existing=$('#signal-guide');if(existing){dir.after(existing);return}const guide=document.createElement('section');guide.id='signal-guide';guide.className='v13-reading-note';guide.append(make('h2','signalGuide'),make('p','signal1'),make('p','signal2'),make('p','limit'));dir.after(guide);
}
function pricing(){
 const cards=$$('.v6-plan'),rows=$$('.v6-compare-table tbody tr');if(cards.length!==2||!rows.length)return;
 cards.forEach((c,i)=>{
  let ul=document.createElement('ul');ul.className='v13-plan-benefits';
  // Derive from the existing table rather than maintaining a second entitlement list.
  const picks=i===0?[0,1,2,4]:[5,6,7,9];
  if(i===1){let li=make('li','proSummary');ul.append(li)}
  picks.forEach(j=>{const row=rows[j];if(!row||row.cells[i+1]?.textContent.trim()!=='✓')return;let li=document.createElement('li');const label=row.cells[0].firstElementChild||row.cells[0];let clone=document.createElement('span');for(const attr of label.attributes)if(attr.name.startsWith('data-'))clone.setAttribute(attr.name,attr.value);clone.textContent=label.textContent;li.append(clone);ul.append(li)});
  const cta=$('.cta',c);if(cta)cta.before(ul);
 });
 // Make legacy FAQ controls keyboard accessible without changing payment flow.
 $$('.faq-question').forEach(e=>{e.setAttribute('role','button');e.tabIndex=0;const sync=()=>e.setAttribute('aria-expanded',String(e.closest('.faq-item')?.classList.contains('open')));e.addEventListener('click',()=>queueMicrotask(sync));e.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();e.click()}});sync()});
}
function guide(){
 bind($('[data-v10="guideIntro"]'),'guideCount');
 const grid=$('.v10-guide');if(!grid)return;
 const card=document.createElement('a');card.href='/analysis#signal-guide';card.className='hub-card v13-guide-signal';
 const art=document.createElement('div');art.className='v6-guide-art';art.innerHTML='<svg viewBox="0 0 280 130" aria-hidden="true"><path d="M15 25H265M15 65H265M15 105H265" stroke="#303630" stroke-dasharray="3 5"/><path d="M15 95L65 79L110 82L150 40L200 49L265 20" stroke="#4ade80" stroke-width="2" fill="none"/><circle cx="150" cy="40" r="5" fill="#4ade80"/></svg>';
 const body=document.createElement('div');body.className='hub-card-body';body.append(plain('span','04','v6-eyebrow'),make('h3','signalGuide'),make('p','signalDesc'));
 const foot=document.createElement('div');foot.className='v10-guide-footer';foot.append(make('span','read'),plain('span','↗'));card.append(art,body,foot);grid.append(card);
 $('.hub-summary')?.remove();$('#mac-sinyalleri')?.remove();
}
function article(){
 const config={
 '/rehber/oran-analizi':['odds','oddsIntro',[['oddsIntro'],['oddsRead','oddsExample'],['odds3','limit']]],
 '/rehber/para-hareketi':['money','moneyIntro',[['moneyIntro','moneyRead','moneyExample'],['money2','limit']]],
 '/rehber/canli-oran-takibi':['live','liveIntro',[['live1'],['live2'],['live3','limit']]]
 }[path];if(!config)return;
 bind($('.page-hero h1'),config[0]);bind($('.page-hero .hero-desc'),config[1]);
 $$('.guide-section').forEach((sec,i)=>{
  const header=$('.guide-section-header',sec);if(!header||!config[2][i])return;
  for(const child of [...sec.children])if(child!==header)child.remove();
  config[2][i].forEach(k=>{const p=make('p',k);if(k.endsWith('Example')){const box=document.createElement('div');box.className='v13-example';box.append(make('h3','example'),p);sec.append(box)}else sec.append(p)});
 });
}
function init(){
 if(path==='/')home();if(path==='/nedir')about();if(path==='/analysis')analysis();if(path==='/pricing')pricing();if(path==='/rehber')guide();if(path.startsWith('/rehber/'))article();
 refresh();window.addEventListener('i18n:change',refresh);
}
if(document.readyState==='loading'||document.readyState==='interactive')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();

;
(()=>{'use strict';
const langs=['tr','en','de','fr','nl','it','es'],lang=()=>window.SXFI18n?.current()||'en';
const words={
 title:['Kayıtlı motor performansı','Recorded engine performance','Archivierte Motorleistung','Performance archivée des moteurs','Geregistreerde engineprestaties','Prestazioni storiche dei motori','Rendimiento histórico de motores'],
 note:['Yalnız zamanında ve geçerli kaydedilen sinyaller. Başarı oranı, sonuçları doğrulanmış sinyaller üzerinden hesaplanır; sonuçlanmamış kayıtlar dahil edilmez. Geçmiş performans gelecek sonuçları garanti etmez.','Only eligible, on-time recorded signals. Hit rate uses verified outcomes; unresolved records are excluded. Past performance does not guarantee future outcomes.','Nur gültige, rechtzeitig erfasste Signale. Die Trefferquote nutzt verifizierte Ergebnisse; offene Fälle bleiben ausgeschlossen. Vergangene Ergebnisse garantieren keine zukünftigen.','Uniquement les signaux valides enregistrés à temps. Le taux utilise les résultats vérifiés ; les cas non résolus sont exclus. Les performances passées ne garantissent pas les résultats futurs.','Alleen geldige, tijdig geregistreerde signalen. Het resultaatpercentage gebruikt geverifieerde uitslagen; openstaande registraties tellen niet mee. Historische prestaties bieden geen garantie.','Solo segnali validi registrati in tempo. Il tasso usa esiti verificati, escludendo i casi irrisolti. I risultati passati non garantiscono quelli futuri.','Solo señales válidas registradas a tiempo. La tasa usa resultados verificados y excluye casos sin resolver. El rendimiento pasado no garantiza resultados futuros.'],
 engine:['Motor','Engine','Motor','Moteur','Engine','Motore','Motor'],
 recorded:['Kayıt','Recorded','Erfasst','Enregistrés','Geregistreerd','Registrati','Registradas'],
 verified:['Doğrulanan','Verified','Verifiziert','Vérifiés','Geverifieerd','Verificati','Verificadas'],
 pending:['Bekleyen / doğrulanmamış','Pending / unverified','Offen / ungeprüft','En attente / non vérifiés','Open / niet geverifieerd','In attesa / non verificati','Pendientes / no verificadas'],
 rate:['Başarı oranı','Hit rate','Trefferquote','Taux de réussite','Resultaatpercentage','Tasso di successo','Tasa de acierto'],
 sample:['Doğrulanan örneklem','Verified sample','Verifizierte Stichprobe','Échantillon vérifié','Geverifieerde steekproef','Campione verificato','Muestra verificada'],
 archive:['Arşiv dönemi','Archive period','Archivzeitraum','Période d’archive','Archiefperiode','Periodo di archivio','Periodo de archivo'],
 grade:['Motorların başarı tanımları aynı olmayabilir.','Engine success definitions may differ.','Erfolgskriterien können je Motor abweichen.','Les critères de réussite peuvent varier selon le moteur.','Succescriteria kunnen per engine verschillen.','I criteri di successo possono variare per motore.','Los criterios de éxito pueden variar según el motor.'],
};
const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||k;
const fmt=n=>Number(n).toLocaleString(lang());
function el(tag,value,cl){const e=document.createElement(tag);if(cl)e.className=cl;if(value!==undefined)e.textContent=value;return e}
async function perf(){
 const root=document.querySelector('#signal-guide');if(!root)return;
 let data;try{const r=await fetch('/api/website/performance');if(!r.ok)return;data=await r.json();if(!data.items?.length)return}catch{return}
 const names=new Map([...document.querySelectorAll('.v6-engine-row')].map(e=>[e.querySelector('.v6-engine-code')?.textContent,e.querySelector('strong')?.textContent]));
 const details=el('details',undefined,'v14-performance');root.after(details);
 const summary=el('summary');details.append(summary);const content=el('div',undefined,'v14-perf-content');details.append(content);
 function render(){
 const total=data.items.reduce((a,r)=>({recorded:a.recorded+r.signals,verified:a.verified+r.settled}),{recorded:0,verified:0});
 summary.replaceChildren(el('strong',t('title')),el('span',fmt(total.verified)+' / '+fmt(total.recorded)+' · '+t('sample')));
 const table=el('table',undefined,'v14-perf-table'),thead=el('thead'),head=el('tr');
 ['engine','recorded','verified','pending','rate'].forEach(k=>head.append(el('th',t(k))));thead.append(head);table.append(thead);const body=el('tbody');
 for(const r of data.items){const row=el('tr');const cells=[names.get(r.code)||r.code,fmt(r.signals),fmt(r.settled),fmt(r.pending+r.unverified),r.settled?new Intl.NumberFormat(lang(),{style:'percent',maximumFractionDigits:1}).format(r.wins/r.settled)+' ('+fmt(r.wins)+'/'+fmt(r.settled)+')':'—'];cells.forEach((c,i)=>row.append(el(i===0?'th':'td',c)));body.append(row)}
 table.append(body);const wrap=el('div',undefined,'v14-perf-scroll');wrap.append(table);
 content.replaceChildren(el('p',t('archive')+': '+data.first+' — '+data.last),wrap,el('p',t('note')+' '+t('grade')));
 }
 render();window.addEventListener('i18n:change',render);
}
function init(){if(location.pathname==='/analysis')perf();const badge=document.querySelector('.v4-preview-link');if(badge)badge.textContent='SXF V14 · PREVIEW ↗'}
if(document.readyState!=='complete')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const langs=['tr','en','de','fr','nl','it','es'],lang=()=>window.SXFI18n?.current()||'en';
const words={
pay:['Banka havalesi','Bank transfer','Banküberweisung','Virement bancaire','Bankoverschrijving','Bonifico bancario','Transferencia bancaria'],
payNote:['Paketinizi seçin, havale bilgilerini görüntüleyin ve ödeme bildiriminizi gönderin. Bildirim, ödemenin doğrulandığı anlamına gelmez.','Choose a plan, view bank details and submit your payment notice. A notice does not confirm payment.','Tarif wählen, Bankdaten ansehen und Zahlung melden. Die Meldung bestätigt keine Zahlung.','Choisissez une offre, consultez les coordonnées bancaires et signalez votre paiement. Le signalement ne confirme pas le paiement.','Kies een plan, bekijk bankgegevens en meld je betaling. Een melding is geen betalingsbevestiging.','Scegli un piano, consulta le coordinate e invia la notifica di pagamento. La notifica non conferma il pagamento.','Elige un plan, consulta los datos bancarios y envía el aviso de pago. El aviso no confirma el pago.'],
support:['Üyelik ve ödeme desteği','Membership & payment support','Mitgliedschaft und Zahlungshilfe','Assistance abonnement et paiement','Lidmaatschap en betaalhulp','Assistenza abbonamento e pagamento','Ayuda con suscripción y pago'],
test:['TEST','TEST','TEST','TEST','TEST','TEST','PRUEBA'],
definitions:['14 motor tanımı · Test motoru dahil','14 engine definitions · Includes test engine','14 Motordefinitionen · Inkl. Testmotor','14 moteurs définis · Test inclus','14 enginedefinities · Inclusief test','14 motori definiti · Test incluso','14 motores definidos · Incluye prueba'],
};
const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||'';
function el(tag,cls,key){let e=document.createElement(tag);if(cls)e.className=cls;if(key){e.dataset.v15=key;e.textContent=t(key)}return e}
function localize(){$$('[data-v15]').forEach(e=>e.textContent=t(e.dataset.v15))}
function home(){
 const core=$('#cekirdek-ozellikler');if(core)core.classList.add('v15-compact');
 // Keep all seven features, reduce repeated prose rather than removing information.
 const header=$('#cekirdek-ozellikler .section-heading p');if(header)header.hidden=true;
 const duplicate=$$('.v9-editorial').find(e=>e.querySelector('.v6-eyebrow')?.textContent.includes('DATA TRANSPARENCY'));
 if(duplicate)duplicate.remove(); // The archive caveat remains in the hero and analysis-limits section.
 const featureIntro=$('#features>p');if(featureIntro)featureIntro.hidden=true;
 // Keep the signal engine, with a distinct topology instead of another rising line.
 const diagram=$('.v13-signal-preview');
 if(diagram)diagram.innerHTML='<svg viewBox="0 0 300 130" aria-hidden="true"><g fill="#101710" stroke="#334336"><rect x="15" y="17" width="60" height="38"/><rect x="15" y="75" width="60" height="38"/><rect x="113" y="42" width="74" height="46"/><rect x="225" y="42" width="60" height="46"/></g><g fill="none" stroke="#4ade80" stroke-width="1.5"><path d="M75 36H94V65H113M75 94H94V65M187 65H225"/><path d="M136 64l9 9 18-18" stroke-width="2"/></g><g fill="#a3b8a7" font-size="9" text-anchor="middle"><text x="45" y="39">MONEY</text><text x="45" y="97">ODDS</text><text x="255" y="68">SIGNAL</text></g><circle class="v15-pulse" cx="206" cy="65" r="3" fill="#4ade80"/></svg>';
}
function analysis(){
 const note=$('.v6-analysis-note');if(note){note.removeAttribute('data-v13');note.removeAttribute('data-v6word');note.dataset.v15='definitions'}
 const rows=$$('.v6-engine-row');rows.forEach(row=>{
 const code=$('.v6-engine-code',row)?.textContent.trim();
 if(code==='5X'){const badge=el('span','v15-test','test');$('strong',row)?.after(badge)}
 const art=document.createElement('div');art.className='v15-engine-art';art.setAttribute('aria-hidden','true');
 const group=row.closest('.v6-engine-group');const category=$('.v6-engine-category',group)?.dataset.v6translation||'';
 const svg=category.endsWith('cat_money')?'<path d="M5 28V21M13 28V15M21 28V18M29 28V8M37 28V3" stroke="#4ade80" stroke-width="3"/>':category.endsWith('cat_1x2')?'<path d="M4 7H38M4 16H25M4 25H16" stroke="#445348" stroke-width="3"/><path d="M4 7H29" stroke="#4ade80" stroke-width="3"/>':category.endsWith('cat_btts')?'<circle cx="16" cy="15" r="10" fill="none" stroke="#4ade80"/><circle cx="28" cy="15" r="10" fill="none" stroke="#738d77"/>':'<path d="M4 26H40M4 14H40" stroke="#344038" stroke-dasharray="2 3"/><path d="M4 24L14 20L24 21L34 9L40 5" fill="none" stroke="#4ade80" stroke-width="1.5"/>';
 art.innerHTML='<svg viewBox="0 0 44 32">'+svg+'</svg>';row.append(art);
 });
}
function pricing(){
 const grid=$('.pricing-grid');if(!grid||grid.dataset.whopCheckout==='1')return;
 const note=el('section','v15-payment-note');
 const head=el('div','v15-payment-title');head.append(el('h3','', 'pay'));
 const detail=el('div','v15-payment-copy');detail.append(el('p','', 'payNote'));
 const support=el('a','v6-link','support');const existing=$('a[href^="mailto:"]');if(existing){support.href=existing.getAttribute('href');detail.append(support)}
 note.append(head,detail);grid.after(note);
}
function auth(){
 const map={
 '.sxf-brand-copy h1':'read_market','.sxf-brand-copy h1 em':'see_movement','.sxf-btn-label':'sign_in','#licenseLoginToggle':'sign_in_license','.sxf-license-btn-label':'continue_license','.sxf-create-account a':'create_account','.sxf-divider span':'continue_guest','.sxf-legacy span':'already_license','.sxf-footer-link a':'sign_in','.sxf-auth-title':'new_account',
 };
 function bindText(e,k){if(!e)return;e.setAttribute('data-i18n','app.auth.'+k)}
 function leading(e,k){if(!e)return;const text=[...e.childNodes].find(n=>n.nodeType===3&&n.textContent.trim());if(text){let s=document.createElement('span');s.textContent=text.textContent;bindText(s,k);text.replaceWith(s);s.after(document.createTextNode(' '))}}
 for(const [sel,key] of Object.entries(map)){const e=$(sel);if(sel.endsWith(' h1'))leading(e,key);else bindText(e,key)}
 leading($('.sxf-create-account'),'new_to_site');leading($('.sxf-footer-link'),'have_account');leading($('#testModeBtn'),'explore_test');leading($('.sxf-legacy a'),'move_account');
 const password=$('#password');if(password&&location.pathname==='/login'){password.setAttribute('data-i18n-attr','placeholder:app.auth.enter_password')}
 // Explicit bindings for mixed-content buttons survive the automatic text translator.
 function update(){for(const e of $$('[data-i18n^="app.auth."]')){if(e.closest('button')?.disabled)continue;const k=e.dataset.i18n,v=window.SXFI18n?.t(k);if(v&&v!==k&&e.textContent!==v)e.textContent=v}
 const ph=window.SXFI18n?.t('app.auth.enter_password');if(password&&ph&&ph!=='app.auth.enter_password'&&location.pathname==='/login')password.placeholder=ph;}
 window.addEventListener('i18n:change',update);update();
}
function init(){
 const p=location.pathname;
 if(p==='/')home();if(p==='/analysis')analysis();if(p==='/pricing')pricing();if(p==='/login'||p==='/signup')auth();

 localize();window.addEventListener('i18n:change',localize)
}
if(document.readyState!=='complete')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();

;
(()=>{'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],langs=['tr','en','de','fr','nl','it','es'];
const lang=()=>window.SXFI18n?.current()||'en';
const words={
intro:["Para akışı, oran hareketleri ve maç sinyalleri. Tek platformda.", "Money flow, odds movements and match signals. In one platform.", "Geldflüsse, Quoten und Spielsignale. Eine Plattform.", "Flux d’argent, cotes et signaux. Une seule plateforme.", "Geldstromen, odds en wedstrijdsignalen. Eén platform.", "Flussi di denaro, quote e segnali. Un’unica piattaforma.", "Flujos de dinero, cuotas y señales. Una sola plataforma."],
demo:["Ücretsiz Dene", "Try for Free", "Kostenlos testen", "Essayer gratuitement", "Gratis proberen", "Prova gratis", "Prueba gratis"],
demoNote:["Uygulamaya gidip giriş ekranındaki deneme seçeneğini kullanabilirsiniz.","Open the app and use the trial option on the sign-in page.","Öffnen Sie die App und nutzen Sie die Testoption auf der Anmeldeseite.","Ouvrez l’application et utilisez l’option d’essai sur la page de connexion.","Open de app en gebruik de testoptie op de inlogpagina.","Apri l’app e usa l’opzione di prova nella pagina di accesso.","Abre la app y usa la opción de prueba en la página de inicio de sesión."],
compare:['Skorun ötesindeki veriler.','Beyond the score.','Mehr als der Spielstand.','Au-delà du score.','Meer dan de uitslag.','Oltre il risultato.','Más allá del marcador.'],
compareSub:['Maç istatistiklerine piyasa verilerini ekleyerek farklı bir bakış açısı kazanın.','Add a market-data perspective to match statistics.','Ergänzen Sie Spielstatistiken um Marktdaten.','Ajoutez les données de marché aux statistiques du match.','Voeg marktdata toe aan wedstrijdstatistieken.','Aggiungi i dati di mercato alle statistiche.','Añade datos de mercado a las estadísticas del partido.'],
traditional:['Geleneksel maç verileri','Traditional match data','Klassische Spieldaten','Données classiques','Traditionele wedstrijddata','Dati tradizionali','Datos tradicionales'],
scores:['Skorlar','Scores','Spielstände','Scores','Uitslagen','Risultati','Marcadores'],
stats:['Takım istatistikleri','Team statistics','Teamstatistiken','Statistiques des équipes','Teamstatistieken','Statistiche delle squadre','Estadísticas de equipos'],
results:['Geçmiş sonuçlar','Past results','Vergangene Ergebnisse','Résultats passés','Eerdere uitslagen','Risultati passati','Resultados anteriores'],
money:['Para akışı','Money flow','Geldfluss','Flux d’argent','Geldstroom','Flusso di denaro','Flujo de dinero'],
odds:['Oran hareketleri','Odds movements','Quotenbewegungen','Variations des cotes','Oddsbewegingen','Movimenti delle quote','Movimientos de cuotas'],
signals:['Algoritmik maç sinyalleri','Rule-based match signals','Regelbasierte Signale','Signaux de match','Regelgebaseerde signalen','Segnali basati su regole','Señales basadas en reglas'],
story:['Bir maç. Üç veri katmanı.','One match. Three data layers.','Ein Spiel. Drei Datenebenen.','Un match. Trois niveaux de données.','Eén wedstrijd. Drie datalagen.','Una partita. Tre livelli di dati.','Un partido. Tres capas de datos.'],
storySub:['Gerçek kayıtlar üzerinden piyasa hareketinin nasıl incelendiğini görün.','See how market movements are examined using recorded data.','Sehen Sie, wie Marktbewegungen anhand echter Aufzeichnungen untersucht werden.','Découvrez l’analyse des mouvements à partir de relevés réels.','Bekijk hoe marktbewegingen met vastgelegde data worden onderzocht.','Scopri come si esaminano i movimenti con dati registrati.','Descubre cómo se examinan los movimientos con datos registrados.'],
vol:['Toplam hacimdeki değişim','Change in total volume','Änderung des Gesamtvolumens','Variation du volume total','Verandering in totaal volume','Variazione del volume totale','Cambio del volumen total'],
price:['Aynı dönemde oran değişimi','Odds change over the same period','Quotenänderung im selben Zeitraum','Variation des cotes sur la même période','Oddsverandering in dezelfde periode','Variazione delle quote nello stesso periodo','Cambio de cuota en el mismo periodo'],
rule:['Veriler motor kurallarıyla karşılaştırılır','Data are evaluated against engine rules','Daten werden anhand von Motorregeln geprüft','Les données sont évaluées selon les règles','Data worden getoetst aan regels','I dati vengono valutati secondo le regole','Los datos se evalúan según reglas'],
ruleNote:["Kurallar eşleşirse sinyal oluşur. Bu maçta sinyal doğrulanmadı.", "Matching rules generate signals. No signal verified for this match.", "Passende Regeln erzeugen Signale. Kein Signal für dieses Spiel verifiziert.", "Les règles déclenchent les signaux. Aucun signal vérifié pour ce match.", "Bij passende regels ontstaat een signaal. Geen signaal geverifieerd voor deze wedstrijd.", "Le regole generano segnali. Nessun segnale verificato per questa partita.", "Las reglas generan señales. Ninguna señal verificada para este partido."],
source:['Kayıtlı maç verisi','Recorded match data','Aufgezeichnete Spieldaten','Données enregistrées','Vastgelegde wedstrijddata','Dati registrati','Datos registrados'],
unavailable:['Şu anda kayıtlı örnek bulunamadı.','Recorded example is currently unavailable.','Derzeit kein Beispiel verfügbar.','Exemple indisponible actuellement.','Voorbeeld momenteel niet beschikbaar.','Esempio non disponibile.','Ejemplo no disponible.'],
draw:['Beraberlik','Draw','Unentschieden','Match nul','Gelijkspel','Pareggio','Empate'],
archive:['Sinyalleri geçmiş kayıtlarla inceleyin.','Review signals against historical records.','Signale anhand historischer Daten prüfen.','Examinez les signaux dans les archives.','Bekijk signalen met historische data.','Esamina i segnali nello storico.','Revisa las señales con datos históricos.'],
all:['Toplam sinyal kaydı','Recorded signals','Erfasste Signale','Signaux enregistrés','Geregistreerde signalen','Segnali registrati','Señales registradas'],
settled:['Sonucu doğrulanan','Verified outcomes','Verifizierte Ergebnisse','Résultats vérifiés','Geverifieerde uitslagen','Esiti verificati','Resultados verificados'],
wins:['Başarılı kayıt','Successful records','Erfolgreiche Einträge','Enregistrements réussis','Geslaagde registraties','Registrazioni riuscite','Registros acertados'],
losses:['Başarısız kayıt','Unsuccessful records','Nicht erfolgreiche Einträge','Enregistrements non réussis','Niet-geslaagde registraties','Registrazioni non riuscite','Registros fallidos'],
pending:['Bekleyen / doğrulanmamış','Pending / unverified','Offen / ungeprüft','En attente / non vérifiés','Open / niet geverifieerd','In attesa / non verificati','Pendientes / no verificados'],
archiveNote:["Başarı hesabı yalnız doğrulanmış sonuçlara dayanır. Geçmiş performans garanti değildir.", "Only verified outcomes count toward hit rate. Past performance is no guarantee.", "Nur bestätigte Ergebnisse zählen. Vergangene Leistung ist keine Garantie.", "Seuls les résultats vérifiés comptent. Les performances passées ne garantissent rien.", "Alleen geverifieerde uitslagen tellen mee. Eerdere prestaties bieden geen garantie.", "Contano solo gli esiti verificati. I risultati passati non sono una garanzia.", "Solo cuentan los resultados verificados. El rendimiento pasado no garantiza resultados."],
review:['Motor performanslarını incele','Review engine performance','Motorleistung ansehen','Voir les performances','Bekijk prestaties','Vedi le prestazioni','Ver rendimiento'],
plans:['İhtiyacınıza uygun paket.','Choose the right plan.','Den passenden Tarif wählen.','Choisissez votre offre.','Kies je abonnement.','Scegli il piano giusto.','Elige tu plan.'],
core:['Piyasa verilerini takip edin.','Monitor market data.','Marktdaten verfolgen.','Suivez les données de marché.','Volg marktdata.','Monitora i dati di mercato.','Sigue los datos de mercado.'],
pro:['Sinyaller ve maç içi verilerle daha ayrıntılı analiz.','Explore signals and in-play data in more detail.','Signale und Live-Daten genauer analysieren.','Analysez signaux et données en direct.','Analyseer signalen en live data.','Analizza segnali e dati live.','Analiza señales y datos en directo.'],
alarms:['Tüm alarm türleri','All alert types','Alle Alarmtypen','Tous les types d’alertes','Alle meldingstypen','Tutti i tipi di avvisi','Todos los tipos de alertas'],
coreAll:['Tüm Core özellikleri','All Core features','Alle Core-Funktionen','Toutes les fonctions Core','Alle Core-functies','Tutte le funzioni Core','Todas las funciones Core'],
live:['Canlı maç verileri','In-play match data','Live-Spieldaten','Données en direct','Live wedstrijddata','Dati live','Datos en directo'],
month:['/ay','/month','/Monat','/mois','/maand','/mese','/mes'],
planLink:['Paketi incele','View plan','Tarif ansehen','Voir l’offre','Bekijk abonnement','Vedi piano','Ver plan'],
faq:['Merak edilenler','Common questions','Häufige Fragen','Questions fréquentes','Veelgestelde vragen','Domande frequenti','Preguntas frecuentes'],
q1:['SmartXFlow ne yapıyor?','What does SmartXFlow do?','Was macht SmartXFlow?','Que fait SmartXFlow ?','Wat doet SmartXFlow?','Cosa fa SmartXFlow?','¿Qué hace SmartXFlow?'],
a1:['Futbol maçlarında kaydedilen para ve oran hareketlerini, alarmları ve kural tabanlı sinyalleri analiz etmenizi sağlar.','It lets you examine recorded football money and odds movements, alerts and rule-based signals.','Es ermöglicht die Analyse von Geldflüssen, Quoten, Alarmen und regelbasierten Signalen.','Il permet d’examiner flux d’argent, cotes, alertes et signaux.','Het helpt geldstromen, odds, meldingen en signalen te onderzoeken.','Permette di esaminare flussi, quote, avvisi e segnali.','Permite examinar flujos, cuotas, alertas y señales.'],
q2:['Hesap açmadan inceleyebilir miyim?','Can I explore without an account?','Kann ich ohne Konto testen?','Puis-je explorer sans compte ?','Kan ik zonder account kijken?','Posso esplorare senza account?','¿Puedo explorar sin cuenta?'],
q3:['Core ve Pro arasındaki fark nedir?','How do Core and Pro differ?','Was unterscheidet Core und Pro?','Quelle différence entre Core et Pro ?','Wat is het verschil tussen Core en Pro?','Qual è la differenza tra Core e Pro?','¿En qué se diferencian Core y Pro?'],
a3:['Core para, oran ve alarm takibi sunar. Pro bunlara canlı maç verilerini ve sinyal motoru erişimini ekler.','Core includes money, odds and alerts. Pro adds in-play data and signal engine access.','Core umfasst Geldflüsse, Quoten und Alarme. Pro ergänzt Live-Daten und Signalmotoren.','Core inclut flux, cotes et alertes. Pro ajoute données live et moteurs de signaux.','Core omvat geld, odds en meldingen. Pro voegt live data en signaalengines toe.','Core include flussi, quote e avvisi. Pro aggiunge dati live e motori di segnali.','Core incluye dinero, cuotas y alertas. Pro añade datos en directo y motores de señales.'],
q4:['Sinyaller ne anlama gelir?','What does a signal mean?','Was bedeutet ein Signal?','Que signifie un signal ?','Wat betekent een signaal?','Cosa significa un segnale?','¿Qué significa una señal?'],
a4:['Bir maçın tanımlı analiz koşullarını karşıladığını gösterir. Kesin maç sonucu veya kazanç garantisi değildir.','It indicates that a match meets defined analytical conditions, not a guaranteed outcome or profit.','Es zeigt erfüllte Analysebedingungen, keine Ergebnis- oder Gewinngarantie.','Il indique des conditions remplies, sans garantie de résultat ni de gain.','Het toont vervulde analysevoorwaarden, geen garantie op uitslag of winst.','Indica condizioni soddisfatte, non un risultato o profitto garantito.','Indica condiciones cumplidas, no garantiza resultados ni ganancias.'],
more:['Tüm paketleri karşılaştır','Compare all plan details','Alle Tarife vergleichen','Comparer toutes les offres','Vergelijk alle abonnementen','Confronta tutti i piani','Comparar todos los planes'],
end:['Veriyi kendiniz keşfedin.','Explore the data yourself.','Entdecken Sie die Daten selbst.','Explorez les données vous-même.','Ontdek de data zelf.','Esplora i dati in prima persona.','Explora los datos por ti mismo.'],
simple:['Motor neyi inceler?','What does the engine examine?','Was prüft der Motor?','Que vérifie le moteur ?','Wat onderzoekt de engine?','Cosa esamina il motore?','¿Qué examina el motor?'],
featureDetails:['7 özelliğin ayrıntılarını incele','Explore all 7 features','Alle 7 Funktionen ansehen','Voir les 7 fonctionnalités','Bekijk alle 7 functies','Esplora le 7 funzioni','Ver las 7 funciones'],
alertDetails:['Alarm türlerini incele','Explore alert types','Alarmtypen ansehen','Voir les types d’alertes','Bekijk meldingstypen','Esplora i tipi di avviso','Ver los tipos de alerta'],
technical:['Teknik ayrıntı','Technical detail','Technische Details','Détail technique','Technisch detail','Dettaglio tecnico','Detalle técnico'],
};
const t=k=>words[k]?.[langs.indexOf(lang())]||words[k]?.[1]||'';
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function loc(tag,key,cls){const e=el(tag,cls,t(key));e.dataset.v17=key;e.dataset.noI18n='1';return e}
function bind(e,k){if(!e)return;for(const a of [...e.attributes])if(/^data-(i18n|v[0-9]+$|v[0-9]+word)/.test(a.name))e.removeAttribute(a.name);e.dataset.v17=k;e.dataset.noI18n='1';e.textContent=t(k)}
function link(k,url,cls='v17-link'){const a=loc('a',k,cls);a.href=url;return a}
function section(k,sub){const s=el('section','v17-section');s.append(loc('h2',k));if(sub)s.append(loc('p',sub,'v17-sub'));return s}
function refresh(){$$('[data-v17]').forEach(e=>{const v=t(e.dataset.v17);if(e.textContent!==v)e.textContent=v})}
function illustration(kind){
const a=el('div','v17-art');a.setAttribute('aria-hidden','true');
a.innerHTML=kind==='plain'?'<svg viewBox="0 0 300 110"><g stroke="#374039" fill="none"><path d="M10 20H290M10 55H290M10 90H290"/><path d="M15 9V100"/></g><g fill="#78837b"><rect x="25" y="15" width="90" height="8"/><rect x="25" y="50" width="140" height="8"/><rect x="25" y="85" width="110" height="8"/></g><g fill="#414b43"><rect x="220" y="15" width="55" height="8"/><rect x="235" y="50" width="40" height="8"/><rect x="200" y="85" width="75" height="8"/></g></svg>':'<svg viewBox="0 0 300 110"><g stroke="#28352b"><path d="M10 20H290M10 55H290M10 90H290" stroke-dasharray="3 5"/></g><g fill="#4ade80" opacity=".2"><rect x="30" y="75" width="13" height="22"/><rect x="75" y="66" width="13" height="31"/><rect x="120" y="54" width="13" height="43"/><rect x="165" y="40" width="13" height="57"/><rect x="210" y="32" width="13" height="65"/><rect x="255" y="13" width="13" height="84"/></g><path class="v17-trace" d="M10 92L45 83L85 75L125 63L165 68L210 38L255 42L290 10" stroke="#4ade80" stroke-width="2" fill="none" pathLength="1"/><circle cx="290" cy="10" r="3" fill="#4ade80"/></svg>';return a
}
function comparison(){
 const s=section('compare'),g=el('div','v17-compare');
 for(const [name,items,kind] of [['traditional',['scores','stats','results'],'plain'],['SMARTXFLOW',['money','odds','signals'],'flow']]){
  const c=el('article','v17-compare-item '+kind);c.append(name==='SMARTXFLOW'?el('h3','',name):loc('h3',name),illustration(kind));
  const list=el('ul');items.forEach(k=>list.append(loc('li',k)));c.append(list);g.append(c);
 }s.append(g);return s
}
const fmt=n=>'£'+Number(n).toLocaleString(lang(),{minimumFractionDigits:2,maximumFractionDigits:2});
const oddsFmt=n=>Number(n).toLocaleString(lang(),{minimumFractionDigits:2,maximumFractionDigits:2});
function time(d){return new Date(d).toLocaleString(lang(),{timeZone:'Europe/Istanbul',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})}
function chart(rows,key,color){const a=el('div','v17-story-chart');const v=rows.map(r=>Number(r[key]));let min=Math.min(...v),max=Math.max(...v),span=max-min||1;
 const times=rows.map(r=>Date.parse(r.ScrapedAt)),duration=times.at(-1)-times[0]||1;
 const points=v.map((n,i)=>(5+(times[i]-times[0])*290/duration).toFixed(1)+' '+(83-(n-min)*71/span).toFixed(1)).join(' ');
 a.innerHTML='<svg viewBox="0 0 300 90" aria-hidden="true"><path d="M5 15H295M5 50H295M5 83H295" stroke="#303930" stroke-dasharray="3 5"/><polyline class="v17-trace" pathLength="1" points="'+points+'" stroke="'+color+'" stroke-width="1.8" fill="none"/></svg>';return a}
async function story(s){
 const box=el('div','v17-story-body');s.append(box);
 let data;try{const r=await fetch('/api/website/hero');if(!r.ok)throw Error();data=await r.json();if(data.fallback||!data.match||data.history?.length<2)throw Error();}catch{box.append(loc('p','unavailable'));return}
 const rows=data.history.filter(r=>['Volume','Odds1','OddsX','Odds2'].every(k=>Number.isFinite(Number(r[k]))));if(rows.length<2){box.append(loc('p','unavailable'));return}
 const start=rows[0],end=rows.at(-1),m=data.match;
 function draw(){
  const title=el('div','v17-story-meta');title.append(el('strong','',m.home+' – '+m.away),el('span','',t('source')+' · '+time(start.ScrapedAt)+' → '+time(end.ScrapedAt)+' UTC+3'));
  const grid=el('div','v17-story-grid');
  const first=el('article','v17-step');first.append(el('span','v17-index','01'),loc('h3','vol'),el('div','v17-data',fmt(start.Volume)+' → '+fmt(end.Volume)),chart(rows,'Volume','#4ade80'));
  const second=el('article','v17-step');second.append(el('span','v17-index','02'),loc('h3','price'),el('div','v17-data',m.home+' · '+oddsFmt(start.Odds1)+' → '+oddsFmt(end.Odds1)),chart(rows,'Odds1','#5a91ec'));
  const third=el('article','v17-step');third.append(el('span','v17-index','03'),loc('h3','rule'),loc('p','ruleNote'),link('review','/analysis'));
  grid.append(first,second,third);box.replaceChildren(title,grid);observe(s);
 }
 draw();window.addEventListener('i18n:change',draw);
}
async function archive(s){
 let d;try{const r=await fetch('/api/website/performance');if(!r.ok)throw Error();d=await r.json();if(!d.items?.length)throw Error()}catch{s.append(loc('p','unavailable'),link('review','/analysis'));return}
 const totals=d.items.reduce((a,r)=>{for(const k of Object.keys(a))a[k]+=Number(r[k]);return a},{signals:0,settled:0,wins:0,losses:0,pending:0,unverified:0});
 const grid=el('div','v17-archive-grid');
 for(const [k,v] of [['all',totals.signals],['settled',totals.settled],['wins',totals.wins],['losses',totals.losses],['pending',totals.pending+totals.unverified]]){const c=el('div');const num=el('strong','v17-stat',String(v));num.dataset.number=v;c.append(num,loc('span',k));grid.append(c)}
 s.append(el('p','v17-sub',d.first+' — '+d.last),grid,loc('p','archiveNote','v17-fine'),link('review','/analysis#signal-guide'));
 function numbers(){$$('[data-number]',grid).forEach(e=>e.textContent=Number(e.dataset.number).toLocaleString(lang()))}numbers();window.addEventListener('i18n:change',numbers)
}
async function plans(s){
 const g=el('div','v17-plans');s.append(g);
 const data=[['CORE','core',['money','odds','alarms']],['PRO','pro',['coreAll','signals','live']]];
 let prices=[];try{const r=await fetch('/pricing');if(!r.ok)throw Error();const doc=new DOMParser().parseFromString(await r.text(),'text/html');prices=$$('.btn-buy[data-price]',doc).map(e=>({price:e.dataset.price,currency:e.dataset.currency||'₺'}))}catch{}
 data.forEach(([name,k,items],i)=>{const c=el('article','v17-plan '+name.toLowerCase());c.append(el('h3','',name));if(prices[i]&&/^\d+[,.]\d{2}$/.test(prices[i].price)){const v=el('div','v17-plan-price');v.append(el('strong','',prices[i].currency+prices[i].price),loc('span','month'));c.append(v)}c.append(loc('p',k));const ul=el('ul');items.forEach(k=>ul.append(loc('li',k)));c.append(ul,link('planLink','/pricing'));g.append(c)});s.append(link('more','/pricing'))
}
function faq(){const s=section('faq');for(const [q,a] of [['q1','a1'],['q2','demoNote'],['q3','a3'],['q4','a4']]){const d=el('details','v17-faq');d.append(loc('summary',q),loc('p',a));s.append(d)}return s}
let observer;
function observe(s){if(matchMedia('(prefers-reduced-motion: reduce)').matches){s.classList.add('v17-visible');return}if(!observer)observer=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('v17-visible');observer.unobserve(e.target)}}),{threshold:.15});observer.observe(s)}
function home(){
 $$('.hero-text .subtitle').forEach(e=>bind(e,'intro'));
 $$('.hero-cta-group .hero-cta').forEach(a=>{a.href='/app';bind(a.querySelector('span'),'demo')});

 const hero=$('.hero'),signal=$('#mac-sinyalleri'),features=$('#features'),core=$('#cekirdek-ozellikler'),cta=$('.cta-section');
 if(!hero||!signal||!features||!core||!cta)return;
 signal.querySelector('.v6-signals-copy small')?.remove();
 core.querySelector('.section-subtitle')?.remove();
 $('#alarms .alarm-sub')?.remove();
 const cmp=comparison(),st=section('story');hero.after(cmp,st);st.after(signal);signal.after(features);features.after(core);
 // Keep the original feature/alert content and legal caveats; replace the repeated onboarding paragraph only.
 const how=$('#features-end .duo-panel');if(how)how.remove();const duo=$('#features-end');if(duo){duo.classList.add('v19-quiet-note');const note=$('[data-v9="risk3"]',duo);if(note){note.removeAttribute('style');duo.replaceChildren(note)}}
 function fold(root,selector,key){const content=$(selector,root);if(!content)return;const d=el('details','v17-expand');d.append(loc('summary',key));content.before(d);d.append(content);root.classList.add('v17-folded')}
 fold(core,'.v5-feature-layout','featureDetails');const alarms=$('#alarms');if(alarms)fold(alarms,'.alarm-grid','alertDetails');
 // Preserve existing links and deep links, including the features/alarms tab.
 function openTarget(hash){if(!hash||hash==='#')return;let target;try{target=document.getElementById(decodeURIComponent(hash.slice(1)))}catch{return}if(!target)return;const d=target.closest('details.v17-expand')||target.querySelector('details.v17-expand');if(d)d.open=true;}
 document.addEventListener('click',e=>{const a=e.target.closest('a[href]');if(!a)return;const href=a.getAttribute('href');if(href.startsWith('#')||href.startsWith('/#'))openTarget(href.slice(href.indexOf('#'))) },true);
 window.addEventListener('hashchange',()=>openTarget(location.hash));openTarget(location.hash);

 $('.v13-plan-teaser')?.remove();
 const pl=section('plans'),fq=faq();cta.before(pl,fq);
 bind(cta.querySelector('h2'),'end');cta.querySelector('p')?.remove();const end=cta.querySelector('a');if(end){end.href='/app';bind(end.querySelector('span'),'demo')}
 [cmp,st,pl,fq].forEach(observe);story(st);plans(pl);
}
const descriptions={
 EM:['Erken para hareketlerini inceler.','Examines early money movements.','Untersucht frühe Geldbewegungen.','Examine les premiers flux.','Onderzoekt vroege geldstromen.','Esamina i flussi iniziali.','Examina flujos tempranos.'],
 EM2:['Erken para hareketlerinin devamlılığını inceler.','Examines persistence of early money movements.','Prüft die Beständigkeit früher Geldbewegungen.','Examine la persistance des premiers flux.','Onderzoekt aanhoudende vroege geldstromen.','Esamina la persistenza dei flussi iniziali.','Examina la persistencia de flujos tempranos.'],
 UR:['Lig ortalamasından ayrışan para hareketlerini inceler.','Examines money flows that stand out from league averages.','Untersucht Geldbewegungen außerhalb des Ligadurchschnitts.','Examine les flux qui se distinguent de la moyenne de la ligue.','Onderzoekt geldstromen die afwijken van het competitiegemiddelde.','Esamina flussi che si discostano dalla media del campionato.','Examina flujos que destacan frente a la media de la liga.'],
 HC:['Maç sonucu piyasasındaki güçlü para yoğunlaşmalarını inceler.','Examines strong concentration in the match-result market.','Untersucht starke Konzentration im Spielausgangsmarkt.','Examine les fortes concentrations sur le résultat.','Onderzoekt sterke concentratie op de wedstrijdmarkt.','Esamina forti concentrazioni nel mercato esito.','Examina concentraciones fuertes en el mercado de resultado.'],
 OVS:['Gol piyasasındaki para ve oran verilerinin uyumunu inceler.','Examines agreement between money and odds in goal markets.','Prüft Geld- und Quotendaten im Tormarkt.','Examine la cohérence entre flux et cotes sur les buts.','Onderzoekt samenhang van geld en odds in doelpuntenmarkten.','Esamina coerenza fra flussi e quote sui gol.','Examina la coherencia entre dinero y cuotas de goles.'],
 EK3:['Maç öncesi para girişindeki hızlanmayı ve oran hareketini inceler.','Examines accelerating pre-match inflows and odds movements.','Untersucht steigende Zuflüsse und Quoten vor dem Spiel.','Examine l’accélération des flux et les cotes avant le match.','Onderzoekt versnellende geldstromen en odds voor de wedstrijd.','Esamina accelerazione dei flussi e quote pre-partita.','Examina la aceleración de flujos y cuotas antes del partido.'],
 '5X':['Beraberlik para payını ve lig ortalamasına göre hacmi inceler. Test motorudur.','Examines draw money share and volume against league averages. Test engine.','Prüft Remisanteil und Volumen im Ligavergleich. Testmotor.','Examine la part du nul et le volume relatif. Moteur de test.','Onderzoekt gelijkspelaandeel en volume. Testengine.','Esamina quota pareggio e volume relativo. Motore di test.','Examina la cuota de empate y volumen relativo. Motor de prueba.'],
};
function analysis(){
 for(const row of $$('.v6-engine-row')){
  const code=$('.v6-engine-code',row)?.textContent.trim(),p=$('p',row);if(!p||!descriptions[code])continue;
  const d=el('details','v17-engine-detail'),summary=loc('summary','technical'),plain=el('p','v17-engine-plain');plain.dataset.engine=code;p.before(plain,d);d.append(summary,p);
 }
 function engineCopy(){$$('[data-engine]').forEach(e=>{const a=descriptions[e.dataset.engine];if(a)e.textContent=a[langs.indexOf(lang())]||a[1]})}engineCopy();window.addEventListener('i18n:change',engineCopy);
}
function init(){if(['/nedir','/rehber'].includes(location.pathname)){const c=$('.cta-section');if(c){c.querySelector('p')?.remove()}}if(location.pathname==='/')home();if(location.pathname==='/analysis')analysis();refresh();window.addEventListener('i18n:change',refresh);const badge=$('.v4-preview-link');if(badge){const footer=$('.sxf-web-footer');if(footer)footer.append(badge);const update=()=>{if(badge.textContent!=='SXF V19 · PREVIEW ↗')badge.textContent='SXF V19 · PREVIEW ↗'};update();new MutationObserver(update).observe(badge,{childList:true,subtree:true})}}
if(document.readyState!=='complete')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
