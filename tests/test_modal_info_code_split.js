const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const root = path.join(__dirname, '..');
const mainRuntime = fs.readFileSync(path.join(root, 'static/js/app.js'), 'utf8');
const mainSource = fs.readFileSync(path.join(root, 'static/js/app.js.src'), 'utf8');
const infoRuntime = fs.readFileSync(path.join(root, 'static/js/modal-info.js'), 'utf8');
const infoSource = fs.readFileSync(path.join(root, 'static/js/modal-info.js.src'), 'utf8');
const entryRuntime = fs.readFileSync(path.join(root, 'static/js/modal-entry.js'), 'utf8');
const entrySource = fs.readFileSync(path.join(root, 'static/js/modal-entry.js.src'), 'utf8');
const minifySource = fs.readFileSync(path.join(root, 'minify.py'), 'utf8');

for (const [label, text] of [['runtime', mainRuntime], ['source', mainSource]]) {
  test(`main bundle keeps only lazy modal info entrypoint (${label})`, () => {
    assert.match(text, /function\s+loadModalInfoRuntime\s*\(/);
    assert.match(text, /async\s+function\s+updateMatchInfoCard\s*\(\.\.\.args\)/);
    assert.doesNotMatch(text, /function\s+_updateMatchInfoCardImpl\s*\(/);
    assert.doesNotMatch(text, /info-columns info-columns-3/);
  });
}

test('deferred modal info runtime owns the renderer implementation', () => {
  assert.match(infoSource, /function\s+_updateMatchInfoCardImpl\s*\(/);
  assert.match(infoRuntime, /function\s+_updateMatchInfoCardImpl\s*\(/);
  assert.match(infoSource, /info-columns info-columns-3/);
  assert.match(infoSource, /window\.__sxfUpdateMatchInfoCardImpl = _updateMatchInfoCardImpl;/);
});

test('modal info loader inherits app asset version and is single-flight/retryable', () => {
  assert.match(mainSource, /return '\/static\/js\/modal-info\.js' \+ query;/);
  assert.match(mainSource, /if \(window\._sxfModalInfoRuntimePromise\) return window\._sxfModalInfoRuntimePromise;/);
  const resets = mainSource.match(/window\._sxfModalInfoRuntimePromise = null;/g) || [];
  assert.ok(resets.length >= 2);
});

test('chart/history pipeline shares one payload and renders independently of info', () => {
  for (const text of [entrySource, entryRuntime]) {
    assert.match(text, /const\s+data\s*=\s*await getModalHistory\(/);
    assert.match(text, /return updateMatchInfoCard\(\)/);
    assert.match(text, /return loadChart\(home,\s*away,\s*market,\s*league,\s*data,\s*reqId\)/);
    assert.match(text, /Promise\.allSettled\(\[info,\s*drawing\]\)/);
  }
});

test('shared trend helper remains eager', () => {
  assert.match(mainSource, /function\s+getTrendArrow\s*\(current, previous\)/);
  assert.doesNotMatch(infoSource, /function\s+getTrendArrow\s*\(/);
});

test('canonical minifier includes modal info runtime', () => {
  assert.match(minifySource, /static\/js\/modal-info\.js\.src/);
  assert.match(minifySource, /static\/js\/modal-info\.js/);
});