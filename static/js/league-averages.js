(function () {
    'use strict';
    const hours = ['24','12','8','4','1'];
    const $ = id => document.getElementById(id);
    const panel = $('leagueAveragesPanel');
    if (!panel) return;
    const search = $('leagueAveragesSearch'), period = $('leagueAveragesWindow'), min = $('leagueAveragesMin');
    const tbody = $('leagueAveragesBody'), meta = $('leagueAveragesMeta'), count = $('leagueAveragesCount');
    let open = false, sort = '8', rankHour = '8', desc = true, data = null, requestId = 0;
    const cache = new Map();
    let logos = {}, logoPromise = null;
    function loadLogos() {
        if (!logoPromise) logoPromise = fetch("/static/league-logos.json", {credentials:"same-origin"}).then(r=>{if(!r.ok)throw Error("logos");return r.json();}).then(v=>{logos=v;}).catch(()=>{logoPromise=null;});
        return logoPromise;
    }
    const locale = () => {
        const lang = document.documentElement.lang || 'en';
        return lang.toLowerCase().startsWith('tr') ? 'tr' : 'en';
    };
    const t = (en,tr) => locale() === 'tr' ? tr : en;
    const gbp = new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',maximumFractionDigits:0});
    function labels() {
        document.querySelectorAll('[data-league-label]').forEach(e => e.textContent = t('League Averages','Lig Ortalamaları'));
        search.placeholder = t('Search league...','Lig ara...');
        $('leaguePeriodLabel').textContent = t('Period','Dönem');
        $('leagueSampleLabel').textContent = t('Min. samples (T-8)','Min. örnek (T-8)');
        $('leagueRankHeader').textContent = t('Rank','Sıra')+' (T-'+rankHour+')';
        $('leagueNameHeader').textContent = t('League','Lig');
        $('leagueMatchesHeader').textContent = t('Matches','Maç');
        Array.from(period.options).forEach(o => o.textContent = o.value === 'all' ? t('All time','Tüm dönem') : o.value + t(' days',' gün'));
        min.options[0].textContent = t('All','Tümü');
    }
    function message(text) {
        tbody.replaceChildren();
        const tr = document.createElement('tr'), td = document.createElement('td');
        td.colSpan = 8; td.className = 'league-message'; td.textContent = text;
        tr.append(td); tbody.append(tr); count.textContent = '';
    }
    function setMeta() {
        const date = new Date(data.updated_at_utc);
        const stale = data.archive_last_day < (data.expected_as_of || data.as_of);
        meta.textContent = t('1X2 average matched money • ', '1X2 ortalama eşleşen para • ') +
            (data.window_start || data.archive_first_day) + ' — ' + data.archive_last_day +
            t(' • Updated: ', ' • Güncelleme: ') + date.toLocaleString(locale() === 'tr' ? 'tr-TR':'en-GB') +
            t(' • Each checkpoint shows its valid sample count.', ' • Her T noktası geçerli örnek sayısını gösterir.') +
            (stale ? t(' • Archive delayed; latest available dates shown.', ' • Arşiv gecikmeli; son mevcut tarihler gösteriliyor.') : '') + t(' • Rank by T-'+rankHour+' across all leagues with valid data, before filters.', ' • T-'+rankHour+' sırası, filtrelerden önce tüm geçerli ligler üzerinden hesaplanır.');
    }
    function render() {
        if (!data) return;
        labels(); setMeta();
        const term = search.value.trim().toLocaleLowerCase();
        const ranked = data.leagues.filter(r => Number.isFinite(r.checkpoints[rankHour]?.mean_gbp) && r.checkpoints[rankHour].n>0)
            .sort((a,b)=>b.checkpoints[rankHour].mean_gbp-a.checkpoints[rankHour].mean_gbp || a.league.localeCompare(b.league));
        const ranks = new Map();
        let previous, position=0;
        ranked.forEach((r,i)=>{
            const value=r.checkpoints[rankHour].mean_gbp;
            if(i===0 || value!==previous)position=i+1;
            ranks.set(r.league,position);previous=value;
        });
        const val = (row,key) => key==='rank' ? ranks.get(row.league) : key==='league' ? row.league : key==='fixtures' ? row.fixtures : row.checkpoints[key]?.mean_gbp;
        const rows = data.leagues.filter(r => r.league.toLocaleLowerCase().includes(term) && (r.checkpoints['8']?.n || 0)>=Number(min.value));
        rows.sort((a,b)=>{
            const x=val(a,sort),y=val(b,sort);
            if(x==null||y==null) return x==null?(y==null?a.league.localeCompare(b.league):1):-1;
            const diff=typeof x==='string'?x.localeCompare(y):x-y;
            return (desc?-diff:diff)||a.league.localeCompare(b.league);
        });
        count.textContent=rows.length+t(' leagues',' lig');
        tbody.replaceChildren();
        if(!rows.length){message(t('No matching leagues.','Eşleşen lig yok.'));return;}
        const fragment=document.createDocumentFragment();
        rows.forEach(r=>{
            const tr=document.createElement('tr'), name=document.createElement('td'), fixtures=document.createElement('td');
            const rank=document.createElement('td');rank.className='league-rank';rank.textContent=ranks.has(r.league)?'#'+ranks.get(r.league):'—';rank.title=t('Rank among '+ranked.length+' leagues with data','Verisi bulunan '+ranked.length+' lig arasındaki sıra');tr.append(rank);
            name.className='league-name';
            const label=document.createElement('div'), slot=document.createElement('span'), title=document.createElement('span');
            label.className='league-name-label';slot.className='league-logo-slot';slot.setAttribute('aria-hidden','true');
            const fallback=document.createElement('span');fallback.className='league-logo-fallback';fallback.textContent='◇';slot.append(fallback);
            const logo=Object.prototype.hasOwnProperty.call(logos,r.league)?logos[r.league]:null;
            if(logo&&typeof logo.url==='string'&&/^https:\/\/(a\.espncdn\.com|r2\.thesportsdb\.com|www\.thesportsdb\.com)\//.test(logo.url)){
                const img=document.createElement('img');img.className='league-logo';img.alt='';img.width=28;img.height=28;img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';
                img.addEventListener('load',()=>{fallback.hidden=true;img.classList.add('loaded');});
                img.addEventListener('error',()=>img.remove());
                slot.append(img);img.src=logo.url;
            }
            title.textContent=r.league;label.append(slot,title);name.append(label);fixtures.textContent=r.fixtures;tr.append(name,fixtures);
            hours.forEach(h=>{
                const td=document.createElement('td'),v=r.checkpoints[h],amount=document.createElement('span'),n=document.createElement('span');
                amount.className=v?.mean_gbp==null?'league-no-data':'league-volume';
                amount.textContent=v?.mean_gbp==null?'—':gbp.format(v.mean_gbp);
                n.className='league-sample';n.textContent='n = '+(v?.n||0);
                td.append(amount,n);tr.append(td);
            });
            fragment.append(tr);
        });
        tbody.append(fragment);
    }
    async function load() {
        const id=++requestId, w=period.value, cached=cache.get(w);
        if(cached && Date.now()-cached.at<300000){data=cached.data;render();return;}
        data=null;meta.textContent='';message(t('Loading league averages...','Lig ortalamaları yükleniyor...'));
        try {
            const response=await fetch('/api/league-averages?window='+encodeURIComponent(w),{credentials:'same-origin'});
            if(!response.ok) throw new Error(String(response.status));
            const value=await response.json();
            if(!Array.isArray(value.leagues))throw new Error('invalid snapshot');
            if(id!==requestId||!open)return;
            cache.set(w,{at:Date.now(),data:value});data=value;render();
        }catch(e){if(id===requestId&&open)message(e.message==='403'?t('Membership required.','Üyelik gerekli.'):t('League data unavailable. Please try again.','Lig verileri kullanılamıyor. Tekrar deneyin.'));}
    }
    function activate(button) {
        if(window.userPlan==='test'){if(typeof _showTestLockedToast==='function')_showTestLockedToast(button);return;}
        if(typeof _liveMode!=='undefined'&&_liveMode&&typeof switchFromLive==='function')switchFromLive();
        if(typeof isAlarmsPageActive!=='undefined'&&isAlarmsPageActive&&typeof hideAlarmsPage==='function')hideAlarmsPage();
        open=true;panel.hidden=false;document.body.classList.add('league-averages-active');
        document.querySelectorAll('.market-tabs .tab,#mobCatRow .mob-tab').forEach(e=>e.classList.remove('active'));
        document.querySelectorAll('[data-league-open]').forEach(e=>{e.classList.add('active');e.setAttribute('aria-pressed','true');});
        labels();load();loadLogos().then(()=>{if(open&&data)render();});
    }
    function close() {
        if(!open)return;
        open=false;requestId++;panel.hidden=true;document.body.classList.remove('league-averages-active');
        document.querySelectorAll('[data-league-open]').forEach(e=>{e.classList.remove('active');e.setAttribute('aria-pressed','false');});
    }
    document.addEventListener('click',e=>{
        const button=e.target.closest('[data-league-open]');
        if(button){e.preventDefault();e.stopImmediatePropagation();activate(button);return;}
        if(open&&e.target.closest('.market-tabs .tab,#mobCatRow .mob-tab'))close();
    },true);
    search.addEventListener('input',render);min.addEventListener('change',render);period.addEventListener('change',load);
    function changeSort(header) {
        const key=header.dataset.leagueSort;
        desc=sort===key?!desc:!['league','rank'].includes(key);sort=key;
        if(hours.includes(key))rankHour=key;
        panel.querySelectorAll('[data-league-sort]').forEach(h=>{
            const active=h===header;h.classList.toggle('active',active);h.setAttribute('aria-sort',active?(desc?'descending':'ascending'):'none');
            h.querySelector('.sort-arrow').textContent=active?(desc?'▼':'▲'):'';
        });render();
    }
    panel.querySelectorAll('[data-league-sort]').forEach(h=>{
        h.addEventListener('click',()=>changeSort(h));
        h.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();changeSort(h);}});
    });
    labels();
    new MutationObserver(labels).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
})();
