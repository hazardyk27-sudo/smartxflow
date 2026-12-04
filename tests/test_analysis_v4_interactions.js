// UI interaction smoke without a browser dependency: real V4 script in a DOM shim.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const js = fs.readFileSync(path.join(__dirname, '../static/js/base-signals.js'), 'utf8');

class FakeNode {
  constructor(document, id) {
    this.ownerDocument = document;
    this.id = id; this.innerHTML = ''; this.textContent = ''; this.dataset = {};
    this.hidden = false; this.value = ''; this.scrollTop = 0; this.listeners = {};
    this._queryCache = new Map();
    this.classList = { add() {}, remove() {} };
  }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  setAttribute(name, value) { this[name] = value; }
  click() { assert.ok(this.listeners.click, 'click handler for ' + this.id); this.listeners.click({ target: this }); }
  focus() { this.ownerDocument.activeElement = this; }
  closest() { return null; }
  scrollIntoView() { /* normal browser date auto-centering */ }
  querySelector(selector) {
    if (selector === '.is-active') return new FakeNode(this.ownerDocument, 'date-active');
    return this.querySelectorAll(selector)[0] || null;
  }
  querySelectorAll(selector) {
    const attribute = selector === '[data-day]' ? 'day' :
      selector === '[data-motor]' ? 'motor' :
      null;
    if (!attribute) return [];
    const key = selector + '\\u0000' + this.innerHTML;
    if (this._queryCache.has(key)) return this._queryCache.get(key);
    const out = [];
    const regex = new RegExp('<button[^>]*\\bdata-' + attribute + '="([^"]+)"[^>]*>', 'g');
    let match;
    while ((match = regex.exec(this.innerHTML))) {
      const node = new FakeNode(this.ownerDocument, match[1]);
      node.dataset[attribute] = match[1];
      out.push(node);
    }
    this._queryCache.set(key, out);
    return out;
  }
}
function setup(data) {
  data.ruleset_mode = data.ruleset_mode || 'CURRENT';
  (data.items || []).forEach(x => { if (!x.ruleset_status) x.ruleset_status = 'CURRENT'; });
  const els = new Map();
  const document = {
    readyState: 'complete', activeElement: null,
    body: { classList: { add() {}, remove() {} } },
    addEventListener() {},
    getElementById(id) {
      if (!els.has(id)) els.set(id, new FakeNode(document, id));
      return els.get(id);
    }
  };
  const overlay = document.getElementById('sxfBaseSignalOverlay');
  overlay.hidden = true;
  const requests = [];
  const sandbox = {
    window: {}, document, console, Date, Intl, Map, Set, Array, String,
    fetch: async (url) => {
      requests.push(url);
      return { ok: true, json: async () => data };
    }
  };
  vm.runInNewContext(js, sandbox, { filename: 'base-signals.js' });
  return { els, document, requests, window: sandbox.window, get(id) { return document.getElementById(id); } };
}
function signals(day) {
  const kickoff = day + 'T18:00:00+00:00';
  function item(id, engine, uid, home, stage) {
    return { id, engine, uid, kickoff_utc:kickoff, day, home, away:'Deplasman',
      league:'Süper Lig', market:'1X2', selection:'1', odds:1.85,
      kind:'EARLY_SIGNAL', stage_status:stage||'AS_RECORDED',
      checkpoint:8, source_checkpoint:8, observed_at:kickoff,
      selection_status:'ELIGIBLE', review_state:'VALID_PREMATCH_RECORD' };
  }
  return { status:'ok', engines:['1X2_CONCENTRATION_V1','1X2_CONCENTRATION_V2'],
    items:[item(1,'1X2_CONCENTRATION_V1','uid-a','Takım V1'),
           item(2,'1X2_CONCENTRATION_V2','uid-b','Takım V2'),
           item(3,'1X2_CONCENTRATION_V1','uid-a','Takım V1','T8_HISTORICAL')] };
}
function todayTR() {
  const parts = new Intl.DateTimeFormat('en-GB', { timeZone:'Europe/Istanbul',year:'numeric',month:'2-digit',day:'2-digit' }).formatToParts(new Date());
  const p = Object.fromEntries(parts.map(x => [x.type,x.value]));
  return p.year+'-'+p.month+'-'+p.day;
}
async function flush() { await Promise.resolve(); await Promise.resolve(); await new Promise(resolve=>setImmediate(resolve)); }

test('home shows separate V1 and V2 tiles without horizontal tabs; opens only V1 matches', async () => {
  const mock = setup(signals(todayTR()));
  mock.window.openBaseSignalsPanel();
  await flush();
  let html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html, /class="sxf-engine-grid"/);
  assert.match(html, /1X2 Concentration V1/);
  assert.match(html, /1X2 Concentration V2/);
  assert.match(html, /Premium Over · Min 1.70/);
  assert.match(html, /data-motor="PREMIUM_OVER_MIN1_70"[\s\S]*?<b>0<\/b> maç/);
  assert.doesNotMatch(html, /sxf-engine-box|sxf-motor-group/);
  const tiles = mock.get('sxfSignalContent').querySelectorAll('[data-motor]');
  const v1 = tiles.find(x => x.dataset.motor === '1X2_CONCENTRATION_V1');
  assert.ok(v1);
  v1.click();
  html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html, /Takım V1/);
  assert.doesNotMatch(html, /Takım V2/);
  assert.equal((html.match(/class="sxf-fixture-line"/g)||[]).length, 1, 'one fixture must have exactly one list row');
  assert.equal((html.match(/class="sxf-signal-row/g)||[]).length, 2, 'all signal events retained under match');
  assert.match(html, /Geçmiş T-8/);
  assert.equal(mock.get('sxfSearchWrap').hidden, false);
  assert.equal(mock.requests.length, 1, 'engine drill-down is local, no new DB call');

  mock.get('sxfSignalBack').click();
  html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html, /class="sxf-engine-grid"/);
  assert.equal(mock.get('sxfSearchWrap').hidden, true);
});

test('day change inside V1 only shows V1 day results, never switches to V2', async () => {
  const mock=setup(signals(todayTR()));
  mock.window.openBaseSignalsPanel();
  await flush();
  const v1=mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1');
  v1.click();
  const dates=mock.get('sxfSignalDateRail').querySelectorAll('[data-day]');
  const other=dates.find(x=>x.dataset.day!==todayTR());
  assert.ok(other);
  other.click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/1X2 Concentration V1/);
  assert.match(html,/Bu gün için maç bulunmuyor/);
  assert.doesNotMatch(html,/Takım V2/);
});

test('malicious team strings are escaped inside one fixture card', async () => {
  const data=signals(todayTR());
  data.items[0].home='<img src=x onerror=alert(1)>';
  const mock=setup(data);
  mock.window.openBaseSignalsPanel();
  await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.ok(!html.includes('<img src=x onerror=alert(1)>'));
  assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;'));
});

test('confirmed 1-1 scoreboard marks home-pick LOSS; never mistakes selection for actual score', async () => {
  const data=signals(todayTR());
  Object.assign(data.items[0], { final_score:'1-1', result_state:'FT', outcome:'LOSS' });
  Object.assign(data.items[2], { final_score:'1-1', result_state:'FT', outcome:'LOSS' });
  const mock=setup(data);
  mock.window.openBaseSignalsPanel();
  await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/<span class="sxf-list-result"[^>]*>MS 1-1<\/span>/);
  assert.match(html,/<span class="sxf-history-result is-loss">KAYBETTİ<\/span>/);
  assert.doesNotMatch(html,/sxf-history-result is-win/);
  assert.ok(html.includes('Maç Sonucu (1X2)'));
  assert.match(html,/Takım V1 kazanır/);
});

test('unconfirmed in-play score never appears as fulltime or a settled bet', async () => {
  const data=signals(todayTR());
  Object.assign(data.items[0], { final_score:null, result_state:'PENDING', outcome:null });
  const mock=setup(data);
  mock.window.openBaseSignalsPanel();
  await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Doğrulanmadı/);
  assert.doesNotMatch(html,/KAYBETTİ|KAZANDI|sxf-list-result|sxf-history-result is-win|sxf-history-result is-loss/);
});

test('zero-count motor tile reveals its last real day without changing the selected day', async () => {
  const prior = new Date(Date.parse(todayTR() + 'T12:00:00Z') - 86400000).toISOString().slice(0,10);
  const mock = setup(signals(prior));
  mock.window.openBaseSignalsPanel();
  await flush();
  let html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html, /Son sinyal:/);
  assert.match(html, /<b>0<\/b> maç/);
  const v1 = mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x => x.dataset.motor === '1X2_CONCENTRATION_V1');
  v1.click();
  html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Bu gün için maç bulunmuyor/);
  assert.match(html,/id="sxfSignalShowLast"/);
  assert.doesNotMatch(html,/Takım V1/);
  mock.get('sxfSignalShowLast').click();
  html = mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Takım V1/);
  assert.doesNotMatch(html,/Takım V2/);
  assert.equal(mock.requests.length,1,'no extra request to browse cached real signals');
});
test('empty motor with no stored rows never fabricates a last recorded date', async () => {
  const mock = setup({status:'ok',engines:['1X2_CONCENTRATION_V1'],items:[]});
  mock.window.openBaseSignalsPanel();
  await flush();
  const v1 = mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x => x.dataset.motor === '1X2_CONCENTRATION_V1');
  v1.click();
  assert.doesNotMatch(mock.get('sxfSignalContent').innerHTML,/sxfSignalShowLast|Son sinyal:/);
});



test('unknown retired engines are excluded; archived Base evidence is preserved', async () => {
  const data = signals(todayTR());
  data.items.push({id:42, engine:'LEGACY_UNDERDOG',uid:'uid-old',
    day:todayTR(),kickoff_utc:todayTR()+'T18:00:00+00:00',
    home:'Retired Side',away:'Other Side',market:'1X2',selection:'1'});
  const mock=setup(data);
  mock.window.openBaseSignalsPanel(); await flush();
  const tiles=mock.get('sxfSignalContent').querySelectorAll('[data-motor]');
  assert.equal(tiles.length,12);
  assert.ok(tiles.some(x=>x.dataset.motor==='EKOL_3'));
  assert.ok(tiles.some(x=>x.dataset.motor==='OVER_STRONG'));
  assert.doesNotMatch(mock.get('sxfSignalContent').innerHTML,/LEGACY_UNDERDOG/);
  tiles.find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Takım V1/);
  assert.match(html,/Geçmiş T-8/);
  assert.doesNotMatch(html,/Retired Side/);
});

test('a selected V1 match also shows other engines on the exact same selection', async () => {
  const data=signals(todayTR());
  const shared=data.items[0];
  data.items[0].valid_on_time=true;
  data.items[2].valid_on_time=false;
  data.items.push(
    {...shared,id:4,engine:'1X2_CONCENTRATION_V2',odds:1.83,checkpoint:6,valid_on_time:true},
    {...shared,id:5,engine:'HEAVY_1X2_CONCENTRATION',odds:1.82,checkpoint:6,valid_on_time:true},
    {...shared,id:6,engine:'EARLY_MONEY_CORE',odds:1.91,checkpoint:72,valid_on_time:false},
    {...shared,id:7,engine:'EARLY_MONEY_CORE',odds:1.88,checkpoint:60,valid_on_time:false},
    {...shared,id:8,engine:'BTTS_YES',market:'BTTS',selection:'Y',odds:1.72,valid_on_time:true},
    {...shared,id:9,engine:'SURPRISE_TEAM',market:'1X2',selection:'2',odds:3.3,valid_on_time:true}
  );
  const mock=setup(data);
  mock.window.openBaseSignalsPanel(); await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.equal((html.match(/class="sxf-fixture-line"/g)||[]).length,1);
  assert.equal((html.match(/class="sxf-list-history-group"/g)||[]).length,3);
  const grouped=html.match(/<span class="sxf-line-engines">([^]*?)<\/span><span class="sxf-line-state/);
  assert.ok(grouped);
  for(const name of ['V1','V2','HEAVY','EARLY CORE']) {
    assert.ok(grouped[1].includes('>'+name+'</span>'));
    assert.equal(grouped[1].split('>'+name+'</span>').length-1,1,
      name+' badge must not multiply with checkpoint count');
  }
  assert.match(html,/Deplasman kazanır/);
  assert.match(html,/KG Var/);
  assert.match(html,/Zamanında \+ arşiv/);
  assert.equal((html.match(/<details class="sxf-fixture-line">/g)||[]).length,1);
  assert.match(html,/\+2 diğer tercih/);
  assert.match(html,/checkpoint kaydı/);
  assert.equal(mock.requests.length,1,'no extra fetch required for cross-engine grouping');
});

test('recorded odds come from latest actual source observation, not an inferred live price', async()=>{
  const data=signals(todayTR());
  data.items.splice(1,1);
  Object.assign(data.items[0],{observed_at:'2026-10-21T09:00:00Z',odds:1.91});
  Object.assign(data.items[1],{observed_at:'2026-10-21T12:00:00Z',odds:1.75});
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/class="sxf-line-odds"><small class="sxf-price-key">Oran<\/small>1\.75<\/span>/);
  assert.doesNotMatch(html,/class="sxf-line-odds"><small class="sxf-price-key">Oran<\/small>1\.91<\/span>/);
});


test('Lincoln Red Imps – FC Twente has zero visible cards when all records are price rejected', async () => {
  const data = signals(todayTR());
  const common=data.items[0];
  data.items=[
    {...common,id:11,uid:'lincoln-twente',home:'Lincoln Red Imps',
      away:'FC Twente',engine:'EARLY_MONEY_CORE',checkpoint:72,odds:1.27,
      selection:'2',selection_status:'PRICE_FILTER_REJECT',review_state:'PRICE_REJECTED'},
    {...common,id:13,uid:'lincoln-twente',home:'Lincoln Red Imps',
      away:'FC Twente',engine:'HEAVY_1X2_CONCENTRATION',checkpoint:8,odds:1.25,
      selection:'2',selection_status:'PRICE_FILTER_REJECT',review_state:'PRICE_REJECTED'},
    {...common,id:14,uid:'lincoln-twente',home:'Lincoln Red Imps',
      away:'FC Twente',engine:'HEAVY_1X2_CONCENTRATION',checkpoint:6,odds:1.24,
      selection:'2',selection_status:'PRICE_FILTER_REJECT',review_state:'PRICE_REJECTED'}
  ];
  const mock=setup(data);
  mock.window.openBaseSignalsPanel();await flush();
  const index=mock.get('sxfSignalContent').innerHTML;
  assert.doesNotMatch(index,/Lincoln Red Imps|FC Twente/);
  for (const engine of ['EARLY_MONEY_CORE','HEAVY_1X2_CONCENTRATION']) {
    mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
      .find(x=>x.dataset.motor===engine).click();
    const detail=mock.get('sxfSignalContent').innerHTML;
    assert.match(detail,/Bu gün için maç bulunmuyor/);
    assert.doesNotMatch(detail,/sxf-signal-card|sxf-direction-badge|Lincoln Red Imps|FC Twente/);
    mock.get('sxfSignalBack').click();
  }
});

test('reject only the unsuitable engine of a match, not the valid supporting engines', async () => {
  const data=signals(todayTR());
  const good=data.items[0];
  data.items=[
    {...good,id:1,valid_on_time:true},
    {...good,id:2,engine:'1X2_CONCENTRATION_V2',odds:1.82,valid_on_time:true},
    {...good,id:3,engine:'HEAVY_1X2_CONCENTRATION',odds:1.24,
      review_state:'PRICE_REJECTED',selection_status:'PRICE_FILTER_REJECT'},
    {...good,id:4,engine:'EARLY_MONEY_CORE',odds:1.91,
      selection_status:'HISTORY_INCOMPLETE',review_state:'HISTORY_INCOMPLETE'},
  ];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  const first=html.match(/<span class="sxf-line-engines">([^]*?)<\/span><span class="sxf-line-state/);
  assert.ok(first);
  const badges=[...first[1].matchAll(/class="sxf-direction-badge"[^>]*>(.*?)<\/span>/g)].map(x=>x[1]);
  assert.deepEqual(badges,['V1','V2']);
  assert.doesNotMatch(html,/Uygun değil|HEAVY|EARLY CORE|EARLY T12/);
  assert.match(html,/Takım V1 kazanır/);
  assert.equal((html.match(/class="sxf-signal-row sxf-history-entry"/g)||[]).length,2,
    'only the two eligible checkpoints should remain in hidden history');
});

test('eligible archived checkpoint stays visible while rejected sibling is omitted', async () => {
  const data=signals(todayTR());
  const good=data.items[0];
  data.items=[
    {...good,id:1,valid_on_time:false,stage_status:'T8_HISTORICAL',odds:1.95},
    {...good,id:2,engine:'HEAVY_1X2_CONCENTRATION',odds:1.21,
      selection_status:'PRICE_FILTER_REJECT',review_state:'PRICE_REJECTED'}
  ];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Arşiv/);
  assert.match(html,/V1/);
  assert.doesNotMatch(html,/HEAVY|Uygun değil/);
});


test('desktop list has column labels, one row per match, and expandable history only', async()=>{
  const data=signals(todayTR());
  const shared=data.items[0];
  data.items.push({...shared,id:18,engine:'HEAVY_1X2_CONCENTRATION',
    valid_on_time:false,stage_status:'T8_HISTORICAL'});
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/class="sxf-fixture-list"/);
  assert.match(html,/sxf-fixture-list-head/);
  for(const word of ['Saat','Maç','Tercih','Oran','Sinyaller','Durum'])
    assert.ok(html.includes('>'+word+'</span>'),word);
  assert.equal((html.match(/class="sxf-fixture-line"/g)||[]).length,1);
  assert.match(html,/class="sxf-line-time"/);
  assert.match(html,/class="sxf-line-fixture"/);
  assert.match(html,/class="sxf-line-selection"/);
  assert.match(html,/class="sxf-line-odds"/);
  assert.match(html,/class="sxf-line-engines"/);
  assert.match(html,/class="sxf-line-state/);
  assert.match(html,/class="sxf-fixture-expanded"/);
  assert.doesNotMatch(html,/class="sxf-signal-card"|class="sxf-direction-group"|class="sxf-signal-grid"/);
  assert.equal(mock.requests.length,1);
});

test('verified won checkpoint uses site green class and never loss red class', async () => {
  const data=signals(todayTR());
  Object.assign(data.items[0], {final_score:'2-0',result_state:'FT',outcome:'WIN'});
  Object.assign(data.items[2], {final_score:'2-0',result_state:'FT',outcome:'WIN'});
  const mock=setup(data);
  mock.window.openBaseSignalsPanel(); await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.equal((html.match(/class="sxf-history-result is-win">KAZANDI<\/span>/g)||[]).length,2);
  assert.doesNotMatch(html,/sxf-history-result is-loss|KAYBETTİ/);
});



test('Early T-3 retention is shown separately from the original eligible signal', async () => {
  const data=signals(todayTR());
  const original=data.items[0];
  data.items=[{
    ...original,id:1,engine:'EARLY_MONEY_CORE',
    checkpoint:60,source_checkpoint:60,
    retention:{status:'RETAINED',confirmed:[6,5,4,3],checked:[6,5,4,3],required:[6,5,4,3]},
    as_of_state:'NOT_RECHECKED'
  }];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='EARLY_MONEY_CORE').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Early takibi/);
  assert.match(html,/T-3.e kadar korundu/);
  assert.match(html,/4\/4 kontrol tamam/);
  assert.match(html,/Sinyal, üretildiği andaki koşulların kaydıdır/);
  assert.match(html,/Güncel piyasa doğrulanmadı/);
  assert.equal((html.match(/class="sxf-fixture-line"/g)||[]).length,1);
});

test('broken Early retention is excluded from the visible signal list without changing the stored record',async()=>{
  const data=signals(todayTR());
  data.items=[{...data.items[0],id:1,engine:'EARLY_MONEY_CORE',
    checkpoint:40,source_checkpoint:40,
    retention:{status:'BROKEN',confirmed:[6],checked:[6,5],required:[6,5,4,3]},
    as_of_state:'NOT_RECHECKED'}];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='EARLY_MONEY_CORE').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Bu gün için maç bulunmuyor/);
  assert.equal(data.items.length,1,'the API record remains available as frozen history');
  assert.equal(data.items[0].retention.status,'BROKEN');
});

test('past checkpoint remains distinct from failed fresh live quote thresholds',async()=>{
  const data=signals(todayTR());
  data.items=[{...data.items[0],id:1,engine:'HEAVY_1X2_CONCENTRATION',
    checkpoint:6,source_checkpoint:6,odds:2.14,
    as_of_state:'THRESHOLD_FAIL',as_of_scope:'CURRENT_THRESHOLDS',
    as_of_checked_at:'2026-10-23T12:50:00Z',valid_on_time:true}];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='HEAVY_1X2_CONCENTRATION').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Güncel eşikler sağlanmıyor/);
  assert.match(html,/Sinyal, üretildiği andaki koşulların kaydıdır/);
  assert.match(html,/class="sxf-audit-line is-broken"/);
  assert.match(html,/Veri: 15:50 TR/);
  assert.match(html,/class="sxf-line-odds"><small class="sxf-price-key">Oran<\/small>2.14<\/span>/);
});

test('V2 present-time V1 pass never appears as three-hour V2 confirmation',async()=>{
  const data=signals(todayTR());
  data.items=[{...data.items[0],id:1,engine:'1X2_CONCENTRATION_V2',
    as_of_state:'THRESHOLD_PASS',as_of_scope:'V1_BASE_ONLY',
    as_of_checked_at:'2026-10-23T12:50:00Z'}];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V2').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/Güncel V1 eşikleri sağlanıyor/);
  assert.match(html,/V2’nin 3 saatlik doğrulaması tekrar yapılmadı/);
});


test('only current signal motor is visible; retired event and archive controls stay disabled', async () => {
  const day = todayTR();
  const data = signals(day);
  data.items = [{
    ...data.items[0], id:900, engine:'HEAVY_1X2_CONCENTRATION',
    home:'Stuttgart', odds:1.38, ruleset_status:'LEGACY', valid_on_time:true
  }];
  const mock = setup(data);
  mock.window.openBaseSignalsPanel(); await flush();
  let html = mock.get('sxfSignalContent').innerHTML;
  const heavy = mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='HEAVY_1X2_CONCENTRATION');
  assert.ok(heavy);
  assert.doesNotMatch(html,/data-ruleset-mode|Güncel V3|Eski V2 arşivi|Stuttgart/);
  heavy.click();
  html=mock.get('sxfSignalContent').innerHTML;
  assert.doesNotMatch(html,/Stuttgart|data-ruleset-mode|V2 kayıtları geçmiş/);
  assert.equal(mock.requests.length,1);
  assert.match(mock.requests[0],/days=21/);
  assert.doesNotMatch(mock.requests[0],/archive|mode=/);
});


test('each checkpoint shows its own recorded selected-side money and money share', async()=>{
  const data=signals(todayTR());
  data.items[0].amount=2934.29;data.items[0].share=95.6;
  data.items[2].amount=14250.75;data.items[2].share=87.25;
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.equal((html.match(/class="sxf-history-money"/g)||[]).length,2);
  for(const value of ['$2.934,29','95,6%','$14.250,75','87,25%']) {
    assert.ok(html.includes(value),'each frozen checkpoint keeps '+value);
  }
  assert.equal((html.match(/<small>Toplam para<\/small>/g)||[]).length,2);
  assert.equal((html.match(/<small>Para payı<\/small>/g)||[]).length,2);
  assert.equal(mock.requests.length,1,'no additional moneyway request or live substitution');
});

test('missing or invalid frozen money never becomes a fake zero or percentage',async()=>{
  const data=signals(todayTR());
  data.items=[{...data.items[0],id:1,amount:null,share:null},
    {...data.items[0],id:2,amount:'999',share:120}];
  const mock=setup(data);mock.window.openBaseSignalsPanel();await flush();
  mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
    .find(x=>x.dataset.motor==='1X2_CONCENTRATION_V1').click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.equal((html.match(/<small>Toplam para<\/small> <b>—<\/b>/g)||[]).length,2);
  assert.equal((html.match(/<small>Para payı<\/small> <b>—<\/b>/g)||[]).length,2);
  assert.doesNotMatch(html,/\$999|120%|NaN|Infinity/);
});

test('T8 elimination remains visible, scoped to the selected engine, in all seven locales', async () => {
  const day = todayTR();
  const data = signals(day);
  const base = {...data.items[0], uid:'levante-elche', home:'Levante', away:'Elche',
    market:'OU25', selection:'O', kind:'PRELIMINARY_SIGNAL', engine:'PREMIUM_OVER_MIN1_70',
    odds:1.74, valid_on_time:false, stage_status:'T8_HISTORICAL', elimination_reason:'T6_NO_HIT'};
  const final = {...base, id:4, engine:'PREMIUM_OVER_2_5', odds:1.65,
    kind:'FINAL_SIGNAL', stage_status:'AS_RECORDED', checkpoint:6,
    source_checkpoint:6, valid_on_time:true, elimination_reason:undefined};
  for (const lang of ['tr','en','de','fr','nl','it','es']) {
    const mock = setup({...data,items:[{...base},{...final}]});
    const catalog = JSON.parse(fs.readFileSync(path.join(__dirname,'../static/i18n/'+lang+'.json'),'utf8'));
    const dict = catalog.app.v4;
    mock.window.SXFI18n = {current:()=>lang,t:key=>dict[key.replace('app.v4.','')] || key};
    mock.window.openBaseSignalsPanel(); await flush();
    mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
      .find(x=>x.dataset.motor==='PREMIUM_OVER_MIN1_70').click();
    let html = mock.get('sxfSignalContent').innerHTML;
    assert.match(html,/Levante/);
    assert.ok(html.includes('sxf-line-state is-eliminated"><span>'+dict.status_eliminated+'</span>'),lang);
    assert.ok(html.includes(dict.eliminated_t6_reason),lang);
    assert.ok(html.includes('1.74</span>'),lang);
    assert.match(mock.get('sxfSignalSummary').textContent,/0/);
    mock.get('sxfSignalBack').click();
    mock.get('sxfSignalContent').querySelectorAll('[data-motor]')
      .find(x=>x.dataset.motor==='PREMIUM_OVER_2_5').click();
    html = mock.get('sxfSignalContent').innerHTML;
    assert.doesNotMatch(html,/sxf-line-state is-eliminated/);
    assert.match(html,/sxf-direction-badge is-eliminated/);
  }
});

test('UNDER RADAR has its own tile and displays frozen checkpoint evidence', async () => {
  const data=signals(todayTR());
  data.enabled_engines=['1X2_CONCENTRATION_V1','1X2_CONCENTRATION_V2','5X_DRAW_FLOW','UNDER_RADAR'];
  data.under_radar_health={status:'OK',checked_at:new Date().toISOString(),prospective_count:1};
  data.items.push({...data.items[0],id:9,uid:'under-radar-uid',home:'Radar Home',away:'Radar Away',
    engine:'UNDER_RADAR',checkpoint:16,source_checkpoint:16,kind:'UNDER_RADAR',valid_on_time:true,
    amount:5000,share:93,baseline:900,baseline_n:10,multiple:5.56,prior_checkpoint:20,prior_amount:4500,prior_share_pct:94,odds:1.4});
  const mock=setup(data);
  mock.window.openBaseSignalsPanel();await flush();
  const tile=mock.get('sxfSignalContent').querySelectorAll('[data-motor]').find(x=>x.dataset.motor==='UNDER_RADAR');
  assert.ok(tile);tile.click();
  const html=mock.get('sxfSignalContent').innerHTML;
  assert.match(html,/UNDER RADAR/);assert.match(html,/Radar Home/);
  assert.match(html,/T-16/);assert.match(html,/5\.56×/);assert.match(html,/T-20/);
  assert.doesNotMatch(html,/Takım V2/);
});
