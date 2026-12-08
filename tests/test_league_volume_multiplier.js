const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const src = fs.readFileSync('static/js/app.js.src', 'utf8');
const block = src.slice(src.indexOf('// Dominant 1X2 selection amount'), src.indexOf('function _renderMatchRow'));
const sandbox = {window:{userPlan:'pro'}, currentMarket:'moneyway_1x2',currentSource:'betfair',
    parseDate: d=>d, Date, Number, Math, Map, encodeURIComponent, decodeURIComponent,
    fetch:()=>new Promise(()=>{}), document:{querySelectorAll:()=>[]}};
vm.createContext(sandbox);
vm.runInContext(block, sandbox);
const cp = {'1':{n:10,mean_gbp:200000},'4':{n:10,mean_gbp:100000},
            '8':{n:10,mean_gbp:50000},'12':{n:10,mean_gbp:25000}};
assert.equal(sandbox._leagueVolumeRatio(130000,4,cp),'1.3x');
assert.equal(sandbox._leagueVolumeRatio(97500,6,cp),'1.3x');
assert.equal(sandbox._leagueVolumeRatio(260000,0.5,cp),'1.3x');
assert.equal(sandbox._leagueVolumeRatio(130000,25,cp),'');
assert.equal(sandbox._leagueVolumeRatio(130000,-1,cp),'');
assert.equal(sandbox._leagueVolumeRatio(130000,16,cp),'');
assert.equal(sandbox._leagueVolumeAmount('£130,000'),130000);
assert.equal(sandbox._leagueVolumeAmount('130k'),130000);
assert.equal(sandbox._leagueVolumeAmount(0),0);
assert.equal(sandbox._leagueVolumeAmount('-1'),null);
assert.equal(sandbox._leagueVolumeAmount('-'),null);
const match={league:'English Premier League',date:Date.now()+4*3600000};
const d={Amt1:30000,AmtX:11000,Amt2:130000};
assert.match(sandbox._leagueVolumeMarkup(match,d,false),/data-amount="130000"/);
assert.equal(sandbox._leagueVolumeMarkup(match,d,true),'');
assert.equal(sandbox._leagueVolumeMarkup(match,{...d,AmtX:null},false),'');
sandbox.currentMarket='moneyway_ou25';
assert.equal(sandbox._leagueVolumeMarkup(match,d,false),'');
sandbox.currentMarket='moneyway_1x2'; sandbox.currentSource='other';
assert.equal(sandbox._leagueVolumeMarkup(match,d,false),'');
console.log('League volume multiplier: PASS');
