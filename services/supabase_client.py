"""
SmartXFlow Supabase Client
Handles database operations for matches and market snapshots
Uses REST API directly for better compatibility
"""

import os
import sqlite3
import time
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import hashlib
import re


class SupabaseClient:
    """REST API based Supabase client"""
    
    def __init__(self):
        self.url = None
        self.key = None
        self._last_data_update_cache = None
        self._last_data_update_cache_time = None
        self._cache_duration = 60
        self._http_client = None
        self._load_credentials()

    def _get_http_client(self):
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.Client(
                timeout=httpx.Timeout(8, connect=5, pool=5),
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
                http2=False,
            )
        return self._http_client
    
    def _reset_http_client(self):
        try:
            if self._http_client and not self._http_client.is_closed:
                self._http_client.close()
        except:
            pass
        self._http_client = None
    
    def _load_credentials(self):
        try:
            from services import embedded_credentials
            self.url = getattr(embedded_credentials, 'SUPABASE_URL', '')
            self.key = getattr(embedded_credentials, 'SUPABASE_KEY', '')
            if self.url and self.key:
                print(f"[Supabase] Loaded from embedded_credentials")
                self._validate_and_log_url()
                return
        except (ImportError, AttributeError) as e:
            print(f"[Supabase] embedded_credentials not found: {e}")
        
        try:
            import embedded_config
            self.url = getattr(embedded_config, 'EMBEDDED_SUPABASE_URL', '')
            self.key = getattr(embedded_config, 'EMBEDDED_SUPABASE_KEY', '')
            if self.url and self.key:
                print(f"[Supabase] Loaded from embedded_config")
                self._validate_and_log_url()
                return
        except (ImportError, AttributeError) as e:
            print(f"[Supabase] embedded_config not found: {e}")
        
        self.url = os.getenv('SUPABASE_URL', '')
        self.key = os.getenv('SUPABASE_ANON_KEY', '') or os.getenv('SUPABASE_KEY', '')
        if self.url and self.key:
            print(f"[Supabase] Loaded from environment variables")
            self._validate_and_log_url()
        else:
            print(f"[Supabase] WARNING: No credentials found!")
    
    def _validate_and_log_url(self):
        """Validate URL format and log details"""
        print(f"[Supabase] URL: {self.url}")
        print(f"[Supabase] KEY: {self.key[:20]}...{self.key[-10:] if len(self.key) > 30 else ''}")
        
        if 'dashboard' in self.url.lower():
            print(f"[Supabase] ERROR: URL contains 'dashboard' - this is NOT an API URL!")
            print(f"[Supabase] ERROR: Use https://<project-ref>.supabase.co instead")
            self.url = None
        elif not self.url.endswith('.supabase.co'):
            print(f"[Supabase] WARNING: URL does not end with .supabase.co")
        else:
            print(f"[Supabase] URL format OK")
    
    @property
    def is_available(self) -> bool:
        return bool(self.url and self.key)
    
    def _headers(self) -> Dict[str, str]:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }
    
    def _rest_url(self, table: str) -> str:
        return f"{self.url}/rest/v1/{table}"

    @staticmethod
    def _fixture_norm(value: Any) -> str:
        return re.sub(r"\s+", " ", str(value or "").strip().lower())

    @classmethod
    def _fixture_canonical_hash(cls, fixture: Dict[str, Any]) -> str:
        canonical = "|".join((
            cls._fixture_norm(fixture.get("league")),
            cls._fixture_norm(fixture.get("home_team")),
            cls._fixture_norm(fixture.get("away_team")),
        ))
        return hashlib.md5(canonical.encode("utf-8")).hexdigest()[:12]

    @classmethod
    def _fixture_identity_key(cls, fixture: Dict[str, Any]):
        home = cls._fixture_norm(fixture.get("home_team"))
        away = cls._fixture_norm(fixture.get("away_team"))
        raw_kickoff = str(fixture.get("kickoff_utc") or "").strip()
        if not home or not away or not raw_kickoff:
            return None
        try:
            kickoff = datetime.fromisoformat(raw_kickoff.replace("Z", "+00:00"))
            kickoff_key = kickoff.replace(second=0, microsecond=0).isoformat()
        except Exception:
            kickoff_key = raw_kickoff[:16]
        return home, away, kickoff_key

    @classmethod
    def _dedupe_fixtures(cls, fixtures: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Collapse legacy fixture hashes for the same teams/kickoff.

        Prefer the hash produced by the current Betwatch algorithm.  If neither
        row matches it, keep the lexicographically smaller hash so selection is
        deterministic without mutating stored history.
        """
        selected: List[Dict[str, Any]] = []
        positions = {}
        removed = 0
        for fixture in fixtures or []:
            key = cls._fixture_identity_key(fixture)
            if key is None:
                selected.append(fixture)
                continue
            existing_pos = positions.get(key)
            if existing_pos is None:
                positions[key] = len(selected)
                selected.append(fixture)
                continue

            existing = selected[existing_pos]
            existing_hash = str(existing.get("match_id_hash") or "")
            incoming_hash = str(fixture.get("match_id_hash") or "")
            existing_is_current = bool(existing_hash) and existing_hash == cls._fixture_canonical_hash(existing)
            incoming_is_current = bool(incoming_hash) and incoming_hash == cls._fixture_canonical_hash(fixture)

            replace = False
            if incoming_is_current and not existing_is_current:
                replace = True
            elif incoming_is_current == existing_is_current:
                if incoming_hash and (not existing_hash or incoming_hash < existing_hash):
                    replace = True
            if replace:
                selected[existing_pos] = fixture
            removed += 1

        if removed:
            print(f"[Supabase] Fixture identity dedupe: {len(fixtures)} -> {len(selected)} ({removed} legacy duplicate hidden)")
        return selected
    
    def get_or_create_match(self, home_team: str, away_team: str, league: str, match_date: str) -> Optional[int]:
        if not self.is_available:
            return None
        
        try:
            url = f"{self._rest_url('matches')}?home_team=eq.{home_team}&away_team=eq.{away_team}&league=eq.{league}&match_date=eq.{match_date}&select=id"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=10)
            
            if resp.status_code == 200 and resp.json():
                return resp.json()[0]['id']
            
            data = {
                "home_team": home_team,
                "away_team": away_team,
                "league": league,
                "match_date": match_date
            }
            resp = self._get_http_client().post(self._rest_url('matches'), headers=self._headers(), json=data, timeout=10)
            
            if resp.status_code in [200, 201] and resp.json():
                return resp.json()[0]['id']
            
            return None
        except Exception as e:
            print(f"Error get_or_create_match: {e}")
            return None
    
    def save_snapshot(self, match_id: int, market: str, data: Dict[str, Any]) -> bool:
        if not self.is_available:
            return False
        
        try:
            snapshot = {
                "match_id": match_id,
                "market": market,
                "volume": data.get('Volume', data.get('volume', ''))
            }
            
            if market in ['moneyway_1x2', 'dropping_1x2']:
                snapshot.update({
                    "odds_1": self._parse_numeric(data.get('Odds1')),
                    "odds_x": self._parse_numeric(data.get('OddsX')),
                    "odds_2": self._parse_numeric(data.get('Odds2')),
                    "pct_1": data.get('Pct1', ''),
                    "amt_1": data.get('Amt1', ''),
                    "pct_x": data.get('PctX', ''),
                    "amt_x": data.get('AmtX', ''),
                    "pct_2": data.get('Pct2', ''),
                    "amt_2": data.get('Amt2', ''),
                    "trend_1": data.get('Trend1', ''),
                    "trend_x": data.get('TrendX', ''),
                    "trend_2": data.get('Trend2', '')
                })
            elif market in ['moneyway_ou25', 'dropping_ou25']:
                snapshot.update({
                    "under_odds": self._parse_numeric(data.get('Under')),
                    "over_odds": self._parse_numeric(data.get('Over')),
                    "line": data.get('Line', '2.5'),
                    "pct_under": data.get('PctUnder', ''),
                    "amt_under": data.get('AmtUnder', ''),
                    "pct_over": data.get('PctOver', ''),
                    "amt_over": data.get('AmtOver', ''),
                    "trend_under": data.get('TrendUnder', ''),
                    "trend_over": data.get('TrendOver', '')
                })
            elif market in ['moneyway_btts', 'dropping_btts']:
                snapshot.update({
                    "yes_odds": self._parse_numeric(data.get('OddsYes', data.get('Yes'))),
                    "no_odds": self._parse_numeric(data.get('OddsNo', data.get('No'))),
                    "pct_yes": data.get('PctYes', ''),
                    "amt_yes": data.get('AmtYes', ''),
                    "pct_no": data.get('PctNo', ''),
                    "amt_no": data.get('AmtNo', ''),
                    "trend_yes": data.get('TrendYes', ''),
                    "trend_no": data.get('TrendNo', '')
                })
            
            resp = self._get_http_client().post(self._rest_url('odds_snapshots'), headers=self._headers(), json=snapshot, timeout=10)
            return resp.status_code in [200, 201]
        except Exception as e:
            print(f"Error save_snapshot: {e}")
            return False
    
    def get_all_matches(self, limit: int = 100) -> List[Dict[str, Any]]:
        if not self.is_available:
            return []
        
        try:
            url = f"{self._rest_url('matches')}?select=*&order=created_at.desc&limit={limit}"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                rows = resp.json()
                return [self._match_to_legacy(r) for r in rows]
            return []
        except Exception as e:
            print(f"Error get_all_matches: {e}")
            return []
    
    def _match_to_legacy(self, row: Dict) -> Dict[str, Any]:
        return {
            'home_team': row.get('home_team', ''),
            'away_team': row.get('away_team', ''),
            'league': row.get('league', ''),
            'date': row.get('match_date', ''),
            'display': f"{row.get('home_team', '')} vs {row.get('away_team', '')}"
        }
    
    def get_match_history(self, home_team: str, away_team: str, market: str, league: str = '') -> List[Dict[str, Any]]:
        """Get history for a specific match with pagination to handle 1000 row limit."""
        if not self.is_available:
            return []
        
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                import urllib.parse
                history_table = f"{market}_history"
                home_enc = urllib.parse.quote(home_team, safe='')
                away_enc = urllib.parse.quote(away_team, safe='')
                
                all_rows = []
                offset = 0
                page_size = 1000
                max_pages = 10
                
                for page in range(max_pages):
                    base_url = f"{self._rest_url(history_table)}?home=eq.{home_enc}&away=eq.{away_enc}"
                    if league:
                        league_enc = urllib.parse.quote(league, safe='')
                        base_url += f"&league=eq.{league_enc}"
                    url = f"{base_url}&order=scraped_at.asc&limit={page_size}&offset={offset}"
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
                    
                    if resp.status_code != 200:
                        break
                    
                    rows = resp.json()
                    if not rows:
                        break
                    
                    all_rows.extend(rows)
                    
                    if len(rows) < page_size:
                        break
                    
                    offset += page_size
                
                return [self._history_row_to_legacy(r, market) for r in all_rows]
            except Exception as e:
                if attempt < max_retries:
                    import time as _time
                    _time.sleep(0.5)
                    self._reset_http_client()
                    print(f"[Retry {attempt+1}/{max_retries}] get_match_history {market}_history: {e}")
                else:
                    print(f"Error get_match_history from {market}_history (after {max_retries} retries): {e}")
                    return []
    
    def get_fixture_chart_history(self, match_hash, kickoff, market):
        """Indexed history read, scoped to a physical fixture, never partial on error."""
        from core.hash_utils import normalize_kickoff_identity
        if market not in ('moneyway_1x2', 'moneyway_ou25', 'moneyway_btts',
                          'dropping_1x2', 'dropping_ou25', 'dropping_btts'):
            raise ValueError('invalid market')
        if not re.fullmatch(r'[a-f0-9]{12}', match_hash):
            raise ValueError('invalid match hash')
        target = normalize_kickoff_identity(kickoff)
        if not target or not target.endswith('Z'):
            raise ValueError('kickoff must have timezone')
        if not self.is_available:
            raise RuntimeError('history source unavailable')
        # Legacy hash excludes kickoff; resolve the exact physical fixture first.
        fixture_response = self._get_http_client().get(
            self._rest_url('fixtures'), headers=self._headers(),
            params={'match_id_hash': 'eq.' + match_hash,
                    'select': 'fixture_uid,kickoff_utc', 'limit': 1000}, timeout=8)
        if fixture_response.status_code != 200:
            raise RuntimeError('fixture identity unavailable')
        fixtures = fixture_response.json()
        if not isinstance(fixtures, list) or len(fixtures) >= 1000:
            raise RuntimeError('fixture identity incomplete')
        uids = {str(row['fixture_uid']) for row in fixtures
                if row.get('fixture_uid') and
                normalize_kickoff_identity(row.get('kickoff_utc')) == target}
        if len(uids) > 1:
            raise RuntimeError('ambiguous fixture identity')
        # Include exact timestamp variants for older records with no UID.
        from datetime import timezone
        from zoneinfo import ZoneInfo
        dt = datetime.fromisoformat(target.replace('Z', '+00:00'))
        dates = set()
        for tz in (timezone.utc, ZoneInfo('Europe/Istanbul')):
            local = dt.astimezone(tz)
            for sep in ('T', ' '):
                for precision in ('minutes', 'seconds', 'milliseconds', 'microseconds'):
                    dates.add(local.isoformat(sep=sep, timespec=precision))
            if tz == timezone.utc:
                dates.update(x.replace('+00:00', 'Z') for x in list(dates) if x.endswith('+00:00'))
        date_filter = '(' + ','.join('"' + value + '"' for value in sorted(dates)) + ')'
        filters = {'match_id_hash': 'eq.' + match_hash, 'date': 'in.' + date_filter}
        if uids:
            uid = next(iter(uids))
            if not re.fullmatch(r'[0-9a-fA-F-]{36}', uid):
                raise RuntimeError('invalid fixture uid')
            filters['or'] = '(fixture_uid.eq.' + uid + ',fixture_uid.is.null)'
        out = []
        for offset in range(0, 30000, 1000):
            resp = self._get_http_client().get(
                self._rest_url(market + '_history'), headers=self._headers(),
                params={**filters, 'order': 'scraped_at.asc,id.asc', 'limit': 1000, 'offset': offset},
                timeout=12)
            if resp.status_code != 200:
                raise RuntimeError('history source HTTP ' + str(resp.status_code))
            rows = resp.json()
            if not isinstance(rows, list):
                raise RuntimeError('invalid history response')
            out.extend(self._history_row_to_legacy(row, market) for row in rows
                       if normalize_kickoff_identity(row.get('date')) == target)
            if len(rows) < 1000:
                return out
        raise RuntimeError('history pagination limit exceeded')

    def get_match_history_bulk(
        self,
        home_team: str,
        away_team: str,
        league: str = '',
    ) -> Optional[Dict[str, List[Dict[str, Any]]]]:
        """Fetch all six match-history markets through one PostgREST RPC.

        None means the optimized RPC path is unavailable and callers must use
        the existing per-market queries. A dict (including empty lists) means
        the RPC completed successfully.
        """
        if not self.is_available:
            return None

        markets = (
            'moneyway_1x2',
            'moneyway_ou25',
            'moneyway_btts',
            'dropping_1x2',
            'dropping_ou25',
            'dropping_btts',
        )
        try:
            url = f"{self._rest_url('rpc/sxf_match_history_bulk_v1')}"
            response = self._get_http_client().post(
                url,
                headers=self._headers(),
                json={
                    'p_home': home_team,
                    'p_away': away_team,
                    'p_league': league or '',
                },
                timeout=30,
            )
            if response.status_code != 200:
                if response.status_code not in (404, 405):
                    print(
                        f"[MatchHistory/BulkRPC] HTTP {response.status_code}; "
                        "falling back to per-market history reads"
                    )
                return None

            payload = response.json()
            if isinstance(payload, list) and len(payload) == 1 and isinstance(payload[0], dict):
                payload = payload[0]
            if not isinstance(payload, dict):
                return None

            result: Dict[str, List[Dict[str, Any]]] = {}
            for market in markets:
                rows = payload.get(market, [])
                if rows is None:
                    rows = []
                if not isinstance(rows, list):
                    return None
                result[market] = [
                    self._history_row_to_legacy(row, market)
                    for row in rows
                    if isinstance(row, dict)
                ]
            return result
        except Exception as exc:
            print(
                f"[MatchHistory/BulkRPC] {exc}; "
                "falling back to per-market history reads"
            )
            return None

    def _history_row_to_legacy(self, row: Dict, market: str) -> Dict[str, Any]:
        result = {
            'ScrapedAt': row.get('scraped_at', ''),
            'Volume': row.get('volume', ''),
            'Home': row.get('home', ''),
            'Away': row.get('away', ''),
            'League': row.get('league', ''),
            'Date': row.get('date', '')
        }
        
        if market in ['moneyway_1x2', 'dropping_1x2']:
            # Get current and previous odds (prev may be empty)
            odds1_prev = row.get('odds1_prev', '') or row.get('opening_odds_1', '') or row.get('open_odds1', '') or row.get('opening1', '')
            oddsx_prev = row.get('oddsx_prev', '') or row.get('opening_odds_x', '') or row.get('open_oddsx', '') or row.get('openingx', '')
            odds2_prev = row.get('odds2_prev', '') or row.get('opening_odds_2', '') or row.get('open_odds2', '') or row.get('opening2', '')
            
            result.update({
                'Odds1': row.get('odds1', ''),
                'OddsX': row.get('oddsx', ''),
                'Odds2': row.get('odds2', ''),
                'Pct1': row.get('pct1', ''),
                'Amt1': row.get('amt1', ''),
                'PctX': row.get('pctx', ''),
                'AmtX': row.get('amtx', ''),
                'Pct2': row.get('pct2', ''),
                'Amt2': row.get('amt2', ''),
                'Odds1_prev': odds1_prev,
                'OddsX_prev': oddsx_prev,
                'Odds2_prev': odds2_prev,
                'Trend1': row.get('trend1', ''),
                'TrendX': row.get('trendx', ''),
                'Trend2': row.get('trend2', ''),
                'DropPct1': row.get('drop_pct_1', row.get('droppct1', '')),
                'DropPctX': row.get('drop_pct_x', row.get('droppctx', '')),
                'DropPct2': row.get('drop_pct_2', row.get('droppct2', ''))
            })
        elif market in ['moneyway_ou25', 'dropping_ou25']:
            # Get current and previous odds (prev may be empty, try opening_odds fallbacks)
            under_prev = row.get('under_prev', '') or row.get('opening_under', '') or row.get('open_under', '')
            over_prev = row.get('over_prev', '') or row.get('opening_over', '') or row.get('open_over', '')
            
            result.update({
                'Under': row.get('under', ''),
                'Over': row.get('over', ''),
                'Line': row.get('line', '2.5'),
                'PctUnder': row.get('pctunder', ''),
                'AmtUnder': row.get('amtunder', ''),
                'PctOver': row.get('pctover', ''),
                'AmtOver': row.get('amtover', ''),
                'Under_prev': under_prev,
                'Over_prev': over_prev,
                'TrendUnder': row.get('trendunder', ''),
                'TrendOver': row.get('trendover', ''),
                'DropPctUnder': row.get('drop_pct_under', row.get('droppctunder', '')),
                'DropPctOver': row.get('drop_pct_over', row.get('droppctover', ''))
            })
        elif market in ['moneyway_btts', 'dropping_btts']:
            # Get current and previous odds (prev may be empty, try opening_odds fallbacks)
            yes_prev = row.get('oddsyes_prev', '') or row.get('opening_yes', '') or row.get('open_yes', '')
            no_prev = row.get('oddsno_prev', '') or row.get('opening_no', '') or row.get('open_no', '')
            
            result.update({
                'Yes': row.get('yes', ''),
                'No': row.get('no', ''),
                'OddsYes': row.get('oddsyes', row.get('yes', '')),
                'OddsNo': row.get('oddsno', row.get('no', '')),
                'PctYes': row.get('pctyes', ''),
                'AmtYes': row.get('amtyes', ''),
                'PctNo': row.get('pctno', ''),
                'AmtNo': row.get('amtno', ''),
                'OddsYes_prev': yes_prev,
                'OddsNo_prev': no_prev,
                'TrendYes': row.get('trendyes', ''),
                'TrendNo': row.get('trendno', ''),
                'DropPctYes': row.get('drop_pct_yes', row.get('droppctyes', '')),
                'DropPctNo': row.get('drop_pct_no', row.get('droppctno', ''))
            })
        
        return result
    
    def get_all_matches_with_latest(self, market: str, date_filter: str = None) -> List[Dict[str, Any]]:
        """Get all matches with LATEST data from history table (not stale base table)
        
        Args:
            market: Market name (e.g., 'moneyway_1x2')
            date_filter: Optional date filter - 'yesterday' to get yesterday's matches
        """
        if not self.is_available:
            print(f"[Supabase] ERROR: Not available - URL or KEY missing")
            return []
        
        try:
            from datetime import datetime, timedelta
            import pytz
            
            history_table = f"{market}_history"
            
            tr_tz = pytz.timezone('Europe/Istanbul')
            now_tr = datetime.now(tr_tz)
            
            if date_filter == 'yesterday':
                yesterday_date = now_tr.date() - timedelta(days=1)
                yesterday_str = yesterday_date.strftime('%Y-%m-%d')
                print(f"[Supabase] YESTERDAY: Fixtures-first approach for {yesterday_str}")
                
                # kickoff_utc kullanarak Türkiye saatine göre filtreleme
                from datetime import time as dt_time
                from urllib.parse import quote
                yesterday_start_tr = tr_tz.localize(datetime.combine(yesterday_date, dt_time.min))
                yesterday_end_tr = tr_tz.localize(datetime.combine(yesterday_date + timedelta(days=1), dt_time.min))
                yesterday_start_utc = yesterday_start_tr.astimezone(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
                yesterday_end_utc = yesterday_end_tr.astimezone(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
                
                fix_url = f"{self._rest_url('fixtures')}?select=*&kickoff_utc=gte.{quote(yesterday_start_utc)}&kickoff_utc=lt.{quote(yesterday_end_utc)}&order=kickoff_utc.desc&limit=500"
                fix_resp = self._get_http_client().get(fix_url, headers=self._headers(), timeout=30)
                
                if fix_resp.status_code != 200:
                    print(f"[Supabase] YESTERDAY fixtures fetch error: {fix_resp.status_code}")
                    return []
                
                fixtures = self._dedupe_fixtures(fix_resp.json())
                print(f"[Supabase] YESTERDAY: Got {len(fixtures)} fixtures from table")
                
                if not fixtures:
                    return []
                
                odds_cache = {}
                hashes = [fix.get('match_id_hash', '') for fix in fixtures if fix.get('match_id_hash')]
                batch_size = 50
                
                for i in range(0, len(hashes), batch_size):
                    batch_hashes = hashes[i:i+batch_size]
                    hash_list = ','.join(batch_hashes)
                    
                    if not hash_list:
                        continue
                    
                    try:
                        batch_url = f"{self._rest_url(history_table)}?match_id_hash=in.({hash_list})&order=scraped_at.desc&limit=1000"
                        batch_resp = self._get_http_client().get(batch_url, headers=self._headers(), timeout=30)
                        if batch_resp.status_code == 200:
                            for row in batch_resp.json():
                                h = row.get('match_id_hash', '')
                                if h and h not in odds_cache:
                                    odds_cache[h] = row
                    except Exception as e:
                        print(f"[Supabase] YESTERDAY batch error: {e}")
                
                with_odds = 0
                matches = []
                for fix in fixtures:
                    home = fix.get('home_team', '')
                    away = fix.get('away_team', '')
                    league = fix.get('league', '')
                    match_hash = fix.get('match_id_hash', '')
                    
                    if match_hash in odds_cache:
                        row = odds_cache[match_hash]
                        latest = self._normalize_history_row(row, market)
                        with_odds += 1
                    else:
                        latest = {}
                    
                    kickoff_utc = fix.get('kickoff_utc', '')
                    
                    matches.append({
                        'home_team': home,
                        'away_team': away,
                        'league': league,
                        'date': kickoff_utc,
                        'match_id_hash': match_hash,
                        'latest': latest
                    })
                
                print(f"[Supabase] YESTERDAY: Batch fetched odds for {with_odds}/{len(fixtures)} matches")
                print(f"[Supabase] YESTERDAY: Got {len(matches)} matches (fixtures-first)")
                return matches
            elif date_filter and date_filter.startswith('d-') and date_filter[2:].isdigit():
                # Geçmiş gün desteği: d-2, d-3, ... d-7
                days_back = int(date_filter[2:])
                target_date = now_tr.date() - timedelta(days=days_back)
                target_str = target_date.strftime('%Y-%m-%d')
                print(f"[Supabase] PAST({date_filter}): Fixtures-first approach for {target_str}")
                from datetime import time as dt_time
                from urllib.parse import quote
                target_start_tr = tr_tz.localize(datetime.combine(target_date, dt_time.min))
                target_end_tr = tr_tz.localize(datetime.combine(target_date + timedelta(days=1), dt_time.min))
                target_start_utc = target_start_tr.astimezone(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
                target_end_utc = target_end_tr.astimezone(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
                fix_url = f"{self._rest_url('fixtures')}?select=*&kickoff_utc=gte.{quote(target_start_utc)}&kickoff_utc=lt.{quote(target_end_utc)}&order=kickoff_utc.desc&limit=500"
                fix_resp = self._get_http_client().get(fix_url, headers=self._headers(), timeout=30)
                if fix_resp.status_code != 200:
                    print(f"[Supabase] PAST({date_filter}) fixtures fetch error: {fix_resp.status_code}")
                    return []
                fixtures = self._dedupe_fixtures(fix_resp.json())
                print(f"[Supabase] PAST({date_filter}): Got {len(fixtures)} fixtures")
                if fixtures:
                    odds_cache = {}
                    hashes = [fix.get('match_id_hash', '') for fix in fixtures if fix.get('match_id_hash')]
                    batch_size = 50
                    for i in range(0, len(hashes), batch_size):
                        batch_hashes = hashes[i:i+batch_size]
                        hash_list = ','.join(batch_hashes)
                        if not hash_list:
                            continue
                        try:
                            batch_url = f"{self._rest_url(history_table)}?match_id_hash=in.({hash_list})&order=scraped_at.desc&limit=1000"
                            batch_resp = self._get_http_client().get(batch_url, headers=self._headers(), timeout=30)
                            if batch_resp.status_code == 200:
                                for row in batch_resp.json():
                                    h = row.get('match_id_hash', '')
                                    if h and h not in odds_cache:
                                        odds_cache[h] = row
                        except Exception as e:
                            print(f"[Supabase] PAST({date_filter}) batch error: {e}")
                    matches = []
                    with_odds = 0
                    for fix in fixtures:
                        match_hash = fix.get('match_id_hash', '')
                        if match_hash in odds_cache:
                            latest = self._normalize_history_row(odds_cache[match_hash], market)
                            with_odds += 1
                        else:
                            latest = {}
                        matches.append({
                            'home_team': fix.get('home_team', ''),
                            'away_team': fix.get('away_team', ''),
                            'league': fix.get('league', ''),
                            'date': fix.get('kickoff_utc', ''),
                            'match_id_hash': match_hash,
                            'latest': latest
                        })
                    print(f"[Supabase] PAST({date_filter}): {with_odds}/{len(fixtures)} matches with odds")
                    return matches

                # Fallback: history-first (fixtures tablosu o gün için boş)
                # Geçmiş günler için scraper fixtures'ı silmiş olabilir; history tablosunda
                # gerçek odds verisi ground-truth olarak duruyor.
                print(f"[Supabase] PAST({date_filter}): Fixtures empty, falling back to {history_table}")

                # Pagination: PostgREST default max-rows cap'ini aşmamak için Range header ile
                # sayfa sayfa çek. Distinct match_id_hash dedup'ı stream'de yapılır.
                import re as _re_iso
                betwatch_re = _re_iso.compile(r'^\s*(\d{1,2})\.([A-Za-z]{3})\s+(\d{1,2}):(\d{2})(?::(\d{2}))?')
                latest_by_hash = {}
                page_size = 1000
                max_pages = 100  # 100K satıra kadar güvenli üst sınır
                total_fetched = 0
                page_idx = 0
                while page_idx < max_pages:
                    range_start = page_idx * page_size
                    range_end = range_start + page_size - 1
                    page_url = (
                        f"{self._rest_url(history_table)}"
                        f"?select=*"
                        f"&scraped_at=gte.{quote(target_start_utc)}"
                        f"&scraped_at=lt.{quote(target_end_utc)}"
                        f"&order=scraped_at.desc"
                    )
                    page_headers = self._headers()
                    page_headers['Range-Unit'] = 'items'
                    page_headers['Range'] = f"{range_start}-{range_end}"
                    page_resp = self._get_http_client().get(page_url, headers=page_headers, timeout=60)
                    if page_resp.status_code not in (200, 206):
                        print(f"[Supabase] PAST({date_filter}) history page {page_idx} error: {page_resp.status_code}")
                        break
                    page_rows = page_resp.json()
                    if not isinstance(page_rows, list) or not page_rows:
                        break
                    total_fetched += len(page_rows)
                    for row in page_rows:
                        h = row.get('match_id_hash', '')
                        if not h or h in latest_by_hash:
                            continue
                        latest_by_hash[h] = row
                    if len(page_rows) < page_size:
                        # Son sayfa
                        break
                    page_idx += 1
                print(f"[Supabase] PAST({date_filter}) history fallback: fetched {total_fetched} rows in {page_idx + 1} page(s)")
                if not latest_by_hash:
                    return []

                # Kickoff-day filtresi: history'den scraped_at aralığında çekilen satırlar
                # aynı maç için günler boyunca üretilmiş olabilir (canlı/öncesi takip).
                # Sadece Betwatch `date` alanındaki kickoff günü target_date'e denk gelen
                # maçları sonuca al; aksi halde yanlış güne sızar (örn. 23 Nis Chelsea-Leeds
                # maçı 22 Nis snapshot'larında da görünür).
                _MONTH_MAP = {
                    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                    'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
                }
                target_day = target_date.day
                target_month = target_date.month
                matches = []
                skipped_wrong_day = 0
                skipped_unparsed = 0
                for h, row in latest_by_hash.items():
                    raw_date = row.get('date', '') or ''
                    m_re = betwatch_re.match(str(raw_date))
                    if not m_re:
                        skipped_unparsed += 1
                        continue
                    try:
                        row_day = int(m_re.group(1))
                        row_month = _MONTH_MAP.get(m_re.group(2).lower())
                        if not row_month:
                            skipped_unparsed += 1
                            continue
                        if row_day != target_day or row_month != target_month:
                            skipped_wrong_day += 1
                            continue
                        hh = int(m_re.group(3))
                        mm = int(m_re.group(4))
                        ss = int(m_re.group(5)) if m_re.group(5) else 0
                        iso_date = f"{target_str}T{hh:02d}:{mm:02d}:{ss:02d}+00:00"
                    except Exception:
                        skipped_unparsed += 1
                        continue
                    latest = self._normalize_history_row(row, market)
                    matches.append({
                        'home_team': row.get('home', '') or row.get('home_team', ''),
                        'away_team': row.get('away', '') or row.get('away_team', ''),
                        'league': row.get('league', ''),
                        'date': iso_date,
                        'match_id_hash': h,
                        'latest': latest
                    })
                print(f"[Supabase] PAST({date_filter}) history fallback: {len(matches)} matches (kickoff={target_str}); skipped {skipped_wrong_day} wrong-day, {skipped_unparsed} unparsed")
                return matches
            elif date_filter == 'today':
                # FIXTURES-FIRST APPROACH: Get all today's fixtures first, then batch fetch odds
                today_date = now_tr.date()
                today_str = today_date.strftime('%Y-%m-%d')
                print(f"[Supabase] TODAY: Fixtures-first approach for {today_str}")
                
                # Step 1: Get ALL today's fixtures using kickoff_utc.
                # Pencere = TR günü ∪ UTC günü (Arbworld ile uyumlu, geç başlayan
                # maçlar da kapsanır). TR günü 00:00'dan UTC günü 24:00'a kadar.
                from datetime import time as dt_time
                from urllib.parse import quote
                today_start_tr = tr_tz.localize(datetime.combine(today_date, dt_time.min))
                today_end_tr = tr_tz.localize(datetime.combine(today_date + timedelta(days=1), dt_time.min))
                today_start_tr_utc = today_start_tr.astimezone(pytz.UTC)
                today_end_tr_utc = today_end_tr.astimezone(pytz.UTC)
                # UTC takvimine göre bugünün başlangıç/bitiş (Arbworld bu takvimi kullanır)
                utc_today_date = datetime.now(pytz.UTC).date()
                today_start_utc_dt = pytz.UTC.localize(datetime.combine(utc_today_date, dt_time.min))
                today_end_utc_dt = pytz.UTC.localize(datetime.combine(utc_today_date + timedelta(days=1), dt_time.min))
                # Birleşim: pencere TR-günü ∪ UTC-günü
                window_start = min(today_start_tr_utc, today_start_utc_dt)
                window_end = max(today_end_tr_utc, today_end_utc_dt)
                today_start_utc = window_start.strftime('%Y-%m-%dT%H:%M:%SZ')
                today_end_utc = window_end.strftime('%Y-%m-%dT%H:%M:%SZ')
                print(f"[Supabase] TODAY window (TR∪UTC): {today_start_utc} → {today_end_utc}")
                
                fix_url = f"{self._rest_url('fixtures')}?select=*&kickoff_utc=gte.{quote(today_start_utc)}&kickoff_utc=lt.{quote(today_end_utc)}&order=kickoff_utc.desc&limit=1000"
                fix_resp = self._get_http_client().get(fix_url, headers=self._headers(), timeout=30)
                
                if fix_resp.status_code != 200:
                    print(f"[Supabase] TODAY fixtures fetch error: {fix_resp.status_code}")
                    return []
                
                fixtures = self._dedupe_fixtures(fix_resp.json())
                print(f"[Supabase] TODAY: Got {len(fixtures)} fixtures from table")
                
                if not fixtures:
                    return []
                
                # Step 2: Fetch latest odds from the main (upserted, 1-row-per-match) table.
                # This guarantees every fixture gets its own odds row regardless of how
                # frequently other matches in the window are being scraped (no shared-limit
                # starvation like the old history-batch approach had).
                main_odds = self._fetch_main_table_odds(market, date_gte=today_str)
                print(f"[Supabase] TODAY: Main-table odds available for {len(main_odds)} match/date keys")
                
                # Step 3: Build match list with odds
                matches = []
                tr_tz = pytz.timezone('Europe/Istanbul')
                
                for fix in fixtures:
                    home = fix.get('home_team', '')
                    away = fix.get('away_team', '')
                    league = fix.get('league', '')
                    
                    kickoff_utc = fix.get('kickoff_utc', '')
                    
                    row = main_odds.get((home, away, kickoff_utc))
                    if row:
                        latest_odds = self._normalize_history_row(row, market)
                    else:
                        latest_odds = self._get_empty_odds(market)
                    
                    matches.append({
                        'home_team': home,
                        'away_team': away,
                        'league': league,
                        'date': kickoff_utc,
                        'match_id_hash': fix.get('match_id_hash', ''),
                        'kickoff_utc': kickoff_utc,
                        'latest': latest_odds
                    })
                
                print(f"[Supabase] TODAY: Got {len(matches)} matches (fixtures-first)")
                return matches
            else:
                # ALL mode: Hash-based approach for consistent matching
                today_date = now_tr.date()
                seven_days_ago_date = today_date - timedelta(days=7)
                seven_days_ago_str = seven_days_ago_date.strftime('%Y-%m-%d')
                
                print(f"[Supabase] ALL: Fixtures-first approach (main table, guaranteed per-match odds)")
                
                # Step 1: Get fixtures metadata (son 7 gün)
                fix_url = f"{self._rest_url('fixtures')}?select=match_id_hash,home_team,away_team,league,kickoff_utc,fixture_date&fixture_date=gte.{seven_days_ago_str}"
                fix_resp = self._get_http_client().get(fix_url, headers=self._headers(), timeout=30)
                
                fixtures_list = self._dedupe_fixtures(fix_resp.json()) if fix_resp.status_code == 200 else []
                print(f"[Supabase] ALL: Got {len(fixtures_list)} fixtures")
                
                # Step 2: Fetch latest odds from the main (upserted, 1-row-per-match) table.
                # No shared-limit starvation: every fixture gets its own row regardless of
                # how frequently other matches were scraped (unlike the old history-batch
                # approach which could push infrequently-updated matches out of the window).
                main_odds = self._fetch_main_table_odds(market, date_gte=seven_days_ago_str)
                print(f"[Supabase] ALL: Main-table odds available for {len(main_odds)} match/date keys")
                
                # Step 3: Build match list from fixtures, enriched with main-table odds
                matches = []
                tr_tz = pytz.timezone('Europe/Istanbul')
                
                for fix in fixtures_list:
                    match_hash = fix.get('match_id_hash', '')
                    home = fix.get('home_team', '')
                    away = fix.get('away_team', '')
                    league = fix.get('league', '')
                    kickoff_utc = fix.get('kickoff_utc', '')
                    
                    date_display = fix.get('fixture_date', '')
                    if kickoff_utc:
                        try:
                            if isinstance(kickoff_utc, str):
                                kickoff_dt = datetime.fromisoformat(kickoff_utc.replace('Z', '+00:00'))
                            else:
                                kickoff_dt = kickoff_utc
                            kickoff_tr = kickoff_dt.astimezone(tr_tz)
                            date_display = kickoff_tr.strftime('%d.%b %H:%M')
                        except:
                            pass
                    
                    row = main_odds.get((home, away, kickoff_utc))
                    if row:
                        latest_odds = self._normalize_history_row(row, market)
                    else:
                        latest_odds = self._get_empty_odds(market)
                    
                    matches.append({
                        'home_team': home,
                        'away_team': away,
                        'league': league,
                        'date': date_display,
                        'match_id_hash': match_hash,
                        'kickoff_utc': kickoff_utc,
                        'latest': latest_odds
                    })
                
                print(f"[Supabase] ALL: Got {len(matches)} total unique matches with full odds")
                return matches
        except Exception as e:
            print(f"[Supabase] EXCEPTION in get_all_matches_with_latest: {e}")
            return []
    
    def get_matches_paginated(self, market: str, limit: int = 20, offset: int = 0, today_only: bool = False) -> Dict[str, Any]:
        """FAST paginated match fetch - fixtures-first approach
        
        Returns: {matches: [...], total: N, has_more: bool}
        
        Strategy (NEW - fixtures-first for performance):
        1. Get ALL D-1+ fixtures (single source of truth for active matches)
        2. Get history data ONLY for these fixture hashes (targeted query)
        3. Build match list from fixtures, enriched with history odds
        """
        if not self.is_available:
            return {'matches': [], 'total': 0, 'has_more': False}
        
        try:
            import time
            start_time = time.time()
            from datetime import datetime, timedelta
            from urllib.parse import quote
            import pytz
            import concurrent.futures
            
            tr_tz = pytz.timezone('Europe/Istanbul')
            now_tr = datetime.now(tr_tz)
            today_date = now_tr.date()
            seven_days_ago_str = (today_date - timedelta(days=7)).strftime('%Y-%m-%d')
            today_str = today_date.strftime('%Y-%m-%d')
            
            # Step 1: Get fixtures (today+ or D-7+ depending on mode)
            # today_only: Istanbul bugününü al ama UTC fixture_date bir gün geride kalabilir
            # (ör. 01:00 İstanbul = 22:00 UTC önceki gün) → bir gün buffer ekle
            if today_only:
                yesterday_str = (today_date - timedelta(days=1)).strftime('%Y-%m-%d')
                date_gte = yesterday_str
            else:
                date_gte = seven_days_ago_str
            fix_url = f"{self._rest_url('fixtures')}?select=match_id_hash,home_team,away_team,league,kickoff_utc,fixture_date&fixture_date=gte.{date_gte}"
            fix_resp = self._get_http_client().get(fix_url, headers=self._headers(), timeout=30)
            
            fixtures_list = []
            fixtures_by_hash = {}
            if fix_resp.status_code == 200:
                fixtures_list = self._dedupe_fixtures(fix_resp.json())
                for fix in fixtures_list:
                    match_hash = fix.get('match_id_hash', '')
                    if match_hash:
                        fixtures_by_hash[match_hash] = fix
            
            mode_label = "today+" if today_only else "D-7+"
            print(f"[Paginated] Got {len(fixtures_by_hash)} {mode_label} fixtures")
            
            if not fixtures_by_hash:
                return {'matches': [], 'total': 0, 'has_more': False}
            
            # Step 2: Get latest odds from the main (upserted, 1-row-per-match) table.
            # Replaces the old history-batch approach (which fetched "top N rows by
            # scraped_at" per 50-match batch): an infrequently/no-longer-scraped match
            # (e.g. one that already kicked off) could get pushed out of that shared
            # window by other actively-scraped matches sharing its batch, and silently
            # show up with no odds -> filtered out client-side. The main table is
            # upserted per match, so every fixture always gets its own current row.
            main_odds = self._fetch_main_table_odds(market, date_gte=date_gte)
            print(f"[Paginated] Got main-table odds for {len(main_odds)} match/date keys ({len(fixtures_by_hash)} fixtures)")
            
            # Step 3: Build match list from fixtures, enriched with main-table odds
            matches = []
            for match_hash, fix in fixtures_by_hash.items():
                home = fix.get('home_team', '')
                away = fix.get('away_team', '')
                league = fix.get('league', '')
                kickoff_utc = fix.get('kickoff_utc', '')
                
                # Format date
                date_display = fix.get('fixture_date', '')
                if kickoff_utc:
                    try:
                        if isinstance(kickoff_utc, str):
                            kickoff_dt = datetime.fromisoformat(kickoff_utc.replace('Z', '+00:00'))
                        else:
                            kickoff_dt = kickoff_utc
                        kickoff_tr = kickoff_dt.astimezone(tr_tz)
                        date_display = kickoff_tr.strftime('%d.%b %H:%M')
                    except:
                        pass
                
                # Get odds from main table if available
                row = main_odds.get((home, away, kickoff_utc))
                if row:
                    latest_odds = self._normalize_history_row(row, market)
                else:
                    latest_odds = self._get_empty_odds(market)
                
                matches.append({
                    'home_team': home,
                    'away_team': away,
                    'league': league,
                    'date': date_display,
                    'match_id_hash': match_hash,
                    'kickoff_utc': kickoff_utc,
                    'latest': latest_odds
                })
            
            total = len(matches)
            elapsed = time.time() - start_time
            print(f"[Paginated] Completed in {elapsed:.2f}s - {total} matches (fixtures-first)")
            
            return {
                'matches': matches,
                'total': total,
                'has_more': False
            }
        except Exception as e:
            print(f"[Paginated] EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            return {'matches': [], 'total': 0, 'has_more': False}
    
    def _get_empty_odds(self, market: str) -> Dict[str, Any]:
        """Return empty odds structure for a market"""
        if market in ['moneyway_1x2', 'dropping_1x2']:
            return {
                'ScrapedAt': '',
                'Volume': '',
                'Odds1': '-',
                'OddsX': '-',
                'Odds2': '-',
                'Pct1': '',
                'Amt1': '',
                'PctX': '',
                'AmtX': '',
                'Pct2': '',
                'Amt2': ''
            }
        elif market in ['moneyway_ou25', 'dropping_ou25']:
            return {
                'ScrapedAt': '',
                'Volume': '',
                'Under': '-',
                'Over': '-',
                'PctUnder': '',
                'AmtUnder': '',
                'PctOver': '',
                'AmtOver': ''
            }
        elif market in ['moneyway_btts', 'dropping_btts']:
            return {
                'ScrapedAt': '',
                'Volume': '',
                'OddsYes': '-',
                'OddsNo': '-',
                'PctYes': '',
                'AmtYes': '',
                'PctNo': '',
                'AmtNo': ''
            }
        return {'ScrapedAt': '', 'Volume': ''}

    def _fetch_main_table_odds(self, market: str, date_gte: str = None) -> Dict[tuple, Dict]:
        """Fetch latest odds directly from the main (current-state) market table.

        Main tables (moneyway_1x2, dropping_1x2, ...) are UPSERTED by the scraper
        (on_conflict = home,away,date) — exactly ONE row per match, always holding
        its current/last-known odds, regardless of how often the match is scraped.
        This avoids the starvation bug of the history-table batch approach, where a
        match that stops being scraped (e.g. after kickoff) could get pushed out of
        a shared `limit=N` window by other actively-scraped matches in its batch.

        Returns dict keyed by (home, away, date) -> row. `date` matches the
        fixtures table's `kickoff_utc` string format exactly (both come from the
        same Arbworld JSON field), so callers can match by (home_team, away_team,
        kickoff_utc).
        """
        from urllib.parse import quote
        result: Dict[tuple, Dict] = {}
        if not self.is_available:
            return result
        try:
            url = f"{self._rest_url(market)}?select=*&limit=10000"
            if date_gte:
                url += f"&date=gte.{quote(date_gte)}"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=30)
            if resp.status_code == 200:
                for row in resp.json():
                    key = (row.get('home', ''), row.get('away', ''), row.get('date', ''))
                    result[key] = row
            else:
                print(f"[Supabase] Main table fetch error ({market}): {resp.status_code}")
        except Exception as e:
            print(f"[Supabase] Main table fetch exception ({market}): {e}")
        return result
    
    def _get_matches_from_fixtures(self, seen: Dict, today_date, yesterday_date, market: str = 'moneyway_1x2') -> List[Dict[str, Any]]:
        """Fetch matches from fixtures table that are not already in seen dict
        
        This ensures matches are shown even if they don't have history table data yet.
        Uses batch query to fetch odds for all fixtures at once (optimized).
        """
        if not self.is_available:
            return []
        
        try:
            from datetime import datetime
            from urllib.parse import quote
            import pytz
            
            # Fetch fixtures for today and yesterday
            today_str = today_date.strftime('%Y-%m-%d')
            yesterday_str = yesterday_date.strftime('%Y-%m-%d')
            
            url = f"{self._rest_url('fixtures')}?select=*&fixture_date=gte.{yesterday_str}&fixture_date=lte.{today_str}&order=kickoff_utc.desc&limit=1000"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            
            if resp.status_code != 200:
                print(f"[Supabase] Fixtures fetch error: {resp.status_code}")
                return []
            
            fixtures = resp.json()
            history_table = f"{market}_history"
            
            # Collect fixtures not in seen
            fixtures_to_enrich = []
            for fix in fixtures:
                home = fix.get('home_team', '')
                away = fix.get('away_team', '')
                league = fix.get('league', '')
                key = f"{home}|{away}|{league}"
                
                # Skip if already in seen from history table
                if key in seen:
                    continue
                
                fixtures_to_enrich.append(fix)
                seen[key] = True
            
            if not fixtures_to_enrich:
                return []
            
            print(f"[Supabase] Found {len(fixtures_to_enrich)} fixtures not in history, batch fetching odds...")
            
            # BATCH FETCH using home+away pairs for precision
            odds_cache = {}
            batch_size = 10  # Smaller batch to ensure all matches get data within 1000 row limit
            
            # Build list of home|away pairs
            pairs = [(fix.get('home_team', ''), fix.get('away_team', '')) for fix in fixtures_to_enrich]
            
            for i in range(0, len(pairs), batch_size):
                batch_pairs = pairs[i:i+batch_size]
                or_filters = ','.join(
                    f'and(home.eq.{quote(h, safe="")},away.eq.{quote(a, safe="")})'
                    for h, a in batch_pairs if h and a
                )
                
                if not or_filters:
                    continue
                
                try:
                    batch_url = f"{self._rest_url(history_table)}?or=({or_filters})&order=scraped_at.desc&limit=1000"
                    batch_resp = self._get_http_client().get(batch_url, headers=self._headers(), timeout=30)
                    
                    if batch_resp.status_code == 200:
                        rows = batch_resp.json()
                        for row in rows:
                            cache_key = f"{row.get('home', '')}|{row.get('away', '')}"
                            if cache_key not in odds_cache:
                                odds_cache[cache_key] = row
                except Exception as e:
                    print(f"[Supabase] Batch odds fetch error: {e}")
            
            print(f"[Supabase] Batch fetched {len(odds_cache)} odds records")
            
            # Now build matches with cached odds
            new_matches = []
            tr_tz = pytz.timezone('Europe/Istanbul')
            
            for fix in fixtures_to_enrich:
                home = fix.get('home_team', '')
                away = fix.get('away_team', '')
                league = fix.get('league', '')
                
                # Format date for UI (e.g., "20.Dec 15:30")
                kickoff_utc = fix.get('kickoff_utc', '')
                date_display = fix.get('fixture_date', '')
                if kickoff_utc:
                    try:
                        if isinstance(kickoff_utc, str):
                            kickoff_dt = datetime.fromisoformat(kickoff_utc.replace('Z', '+00:00'))
                        else:
                            kickoff_dt = kickoff_utc
                        kickoff_tr = kickoff_dt.astimezone(tr_tz)
                        date_display = kickoff_tr.strftime('%d.%b %H:%M')
                    except:
                        pass
                
                # Get odds from cache
                cache_key = f"{home}|{away}"
                latest_odds = {
                    'ScrapedAt': '',
                    'Volume': '',
                    'Odds1': '-',
                    'OddsX': '-',
                    'Odds2': '-'
                }
                
                if cache_key in odds_cache:
                    row = odds_cache[cache_key]
                    latest_odds = self._normalize_history_row(row, market)
                
                new_matches.append({
                    'home_team': home,
                    'away_team': away,
                    'league': league,
                    'date': date_display,
                    'match_id_hash': fix.get('match_id_hash', ''),
                    'kickoff_utc': kickoff_utc,
                    'latest': latest_odds
                })
            
            return new_matches
            
        except Exception as e:
            print(f"[Supabase] Error fetching fixtures: {e}")
            return []
    
    def _get_matches_from_fixtures_today(self, seen: Dict, today_date, market: str = 'moneyway_1x2') -> List[Dict[str, Any]]:
        """Fetch TODAY's fixtures that are not already in seen dict (for TODAY filter)"""
        if not self.is_available:
            return []
        
        try:
            from datetime import datetime
            from urllib.parse import quote
            import pytz
            
            today_str = today_date.strftime('%Y-%m-%d')
            
            url = f"{self._rest_url('fixtures')}?select=*&fixture_date=eq.{today_str}&order=kickoff_utc.desc&limit=1000"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            
            if resp.status_code != 200:
                print(f"[Supabase] TODAY Fixtures fetch error: {resp.status_code}")
                return []
            
            fixtures = resp.json()
            history_table = f"{market}_history"
            
            # Collect fixtures not in seen
            fixtures_to_enrich = []
            for fix in fixtures:
                home = fix.get('home_team', '')
                away = fix.get('away_team', '')
                league = fix.get('league', '')
                key = f"{home}|{away}|{league}"
                
                if key in seen:
                    continue
                
                fixtures_to_enrich.append(fix)
                seen[key] = True
            
            if not fixtures_to_enrich:
                return []
            
            print(f"[Supabase] Found {len(fixtures_to_enrich)} TODAY fixtures not in history, batch fetching...")
            
            # BATCH FETCH odds using home+away pairs for precision
            odds_cache = {}
            batch_size = 10  # Smaller batch to ensure all matches get data within 1000 row limit
            
            # Build list of home|away pairs
            pairs = [(fix.get('home_team', ''), fix.get('away_team', '')) for fix in fixtures_to_enrich]
            
            for i in range(0, len(pairs), batch_size):
                batch_pairs = pairs[i:i+batch_size]
                or_filters = ','.join(
                    f'and(home.eq.{quote(h, safe="")},away.eq.{quote(a, safe="")})'
                    for h, a in batch_pairs if h and a
                )
                
                if not or_filters:
                    continue
                
                try:
                    batch_url = f"{self._rest_url(history_table)}?or=({or_filters})&order=scraped_at.desc&limit=1000"
                    batch_resp = self._get_http_client().get(batch_url, headers=self._headers(), timeout=30)
                    
                    if batch_resp.status_code == 200:
                        rows = batch_resp.json()
                        for row in rows:
                            cache_key = f"{row.get('home', '')}|{row.get('away', '')}"
                            if cache_key not in odds_cache:
                                odds_cache[cache_key] = row
                except Exception as e:
                    print(f"[Supabase] TODAY batch odds fetch error: {e}")
            
            print(f"[Supabase] TODAY: Batch fetched odds for {len(odds_cache)} matches")
            
            # Build matches
            new_matches = []
            tr_tz = pytz.timezone('Europe/Istanbul')
            
            for fix in fixtures_to_enrich:
                home = fix.get('home_team', '')
                away = fix.get('away_team', '')
                league = fix.get('league', '')
                
                kickoff_utc = fix.get('kickoff_utc', '')
                date_display = fix.get('fixture_date', '')
                if kickoff_utc:
                    try:
                        if isinstance(kickoff_utc, str):
                            kickoff_dt = datetime.fromisoformat(kickoff_utc.replace('Z', '+00:00'))
                        else:
                            kickoff_dt = kickoff_utc
                        kickoff_tr = kickoff_dt.astimezone(tr_tz)
                        date_display = kickoff_tr.strftime('%d.%b %H:%M')
                    except:
                        pass
                
                cache_key = f"{home}|{away}"
                latest_odds = {
                    'ScrapedAt': '',
                    'Volume': '',
                    'Odds1': '-',
                    'OddsX': '-',
                    'Odds2': '-'
                }
                
                if cache_key in odds_cache:
                    row = odds_cache[cache_key]
                    latest_odds = self._normalize_history_row(row, market)
                
                new_matches.append({
                    'home_team': home,
                    'away_team': away,
                    'league': league,
                    'date': date_display,
                    'match_id_hash': fix.get('match_id_hash', ''),
                    'kickoff_utc': kickoff_utc,
                    'latest': latest_odds
                })
            
            return new_matches
            
        except Exception as e:
            print(f"[Supabase] Error fetching TODAY fixtures: {e}")
            return []
    
    def _get_matches_from_base_table(self, market: str) -> List[Dict[str, Any]]:
        """Fallback: Get matches from base table (may be stale)"""
        try:
            url = f"{self._rest_url(market)}?select=*&order=id.desc"
            print(f"[Supabase] Fetching from base: {url}")
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            
            if resp.status_code == 200:
                rows = resp.json()
                matches = []
                for row in rows:
                    latest = self._normalize_row(row, market)
                    matches.append({
                        'home_team': row.get('home', ''),
                        'away_team': row.get('away', ''),
                        'league': row.get('league', ''),
                        'date': row.get('date', ''),
                        'latest': latest
                    })
                print(f"[Supabase] Got {len(matches)} matches from {market} (base)")
                return matches
        except Exception as e:
            print(f"[Supabase] Base table fallback error: {e}")
        return []
    
    def _normalize_history_row(self, row: Dict, market: str) -> Dict[str, Any]:
        """Normalize history table row to expected format"""
        result = {
            'ScrapedAt': row.get('scraped_at', ''),
            'Volume': row.get('volume', '')
        }
        
        if '1x2' in market:
            result.update({
                'Odds1': row.get('odds1', '-'),
                'OddsX': row.get('oddsx', '-'),
                'Odds2': row.get('odds2', '-'),
                'Pct1': row.get('pct1', ''),
                'Amt1': row.get('amt1', ''),
                'PctX': row.get('pctx', ''),
                'AmtX': row.get('amtx', ''),
                'Pct2': row.get('pct2', ''),
                'Amt2': row.get('amt2', ''),
                'Odds1_prev': row.get('odds1_prev', ''),
                'OddsX_prev': row.get('oddsx_prev', ''),
                'Odds2_prev': row.get('odds2_prev', ''),
                'Trend1': row.get('trend1', ''),
                'TrendX': row.get('trendx', ''),
                'Trend2': row.get('trend2', '')
            })
        elif 'ou25' in market:
            result.update({
                'Under': row.get('under', '-'),
                'Over': row.get('over', '-'),
                'Line': row.get('line', '2.5'),
                'PctUnder': row.get('pctunder', ''),
                'AmtUnder': row.get('amtunder', ''),
                'PctOver': row.get('pctover', ''),
                'AmtOver': row.get('amtover', ''),
                'Under_prev': row.get('under_prev', ''),
                'Over_prev': row.get('over_prev', ''),
                'TrendUnder': row.get('trendunder', ''),
                'TrendOver': row.get('trendover', '')
            })
        elif 'btts' in market:
            yes_val = row.get('oddsyes', row.get('yes', '-'))
            no_val = row.get('oddsno', row.get('no', '-'))
            result.update({
                'Yes': yes_val,
                'No': no_val,
                'OddsYes': yes_val,
                'OddsNo': no_val,
                'PctYes': row.get('pctyes', ''),
                'AmtYes': row.get('amtyes', ''),
                'PctNo': row.get('pctno', ''),
                'AmtNo': row.get('amtno', ''),
                'OddsYes_prev': row.get('oddsyes_prev', ''),
                'OddsNo_prev': row.get('oddsno_prev', ''),
                'TrendYes': row.get('trendyes', ''),
                'TrendNo': row.get('trendno', '')
            })
        
        return result
    
    _opening_odds_cache = {}  # {market: {hash: odds_dict, ...}, ...}
    _opening_odds_cache_time = {}  # {market: timestamp}
    
    def get_opening_odds_batch(self, market: str, match_hashes: List[str]) -> Dict[str, Dict]:
        """Get true opening odds (from first/oldest history record) for each match
        
        OPTIMIZED: 
        1. Long-term cache (opening odds never change)
        2. Only fetch missing hashes from API
        3. Batch queries instead of individual requests
        
        Returns: {match_id_hash: {odds_field: value, ...}, ...}
        """
        if not self.is_available or not match_hashes:
            return {}
        
        try:
            import time
            start_time = time.time()
            
            # Initialize cache for this market
            if market not in self._opening_odds_cache:
                self._opening_odds_cache[market] = {}
            
            cache = self._opening_odds_cache[market]
            opening_by_hash = {}
            
            # Check which hashes are already cached
            missing_hashes = []
            for h in match_hashes:
                if h in cache:
                    opening_by_hash[h] = cache[h]
                else:
                    missing_hashes.append(h)
            
            # If all cached, return immediately
            if not missing_hashes:
                print(f"[Opening] All {len(match_hashes)} matches from cache (0.0s)")
                return opening_by_hash
            
            history_table = f"{market}_history"
            
            # Process in parallel batches of 100 hashes (URL length limit)
            import concurrent.futures
            batch_size = 100
            all_rows = []
            
            def fetch_batch(batch_hashes):
                hash_list = ','.join(batch_hashes)
                url = f"{self._rest_url(history_table)}?match_id_hash=in.({hash_list})&order=scraped_at.asc&limit=2000"
                try:
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=30)
                    if resp.status_code == 200:
                        return resp.json()
                except Exception:
                    pass
                return []
            
            # Split into batches and fetch in parallel
            batches = [missing_hashes[i:i+batch_size] for i in range(0, len(missing_hashes), batch_size)]
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(fetch_batch, batches))
            
            for batch_result in results:
                all_rows.extend(batch_result)
            
            # Group by match_id_hash and take FIRST (oldest) record for each
            # Since we ordered by scraped_at asc, first occurrence is the oldest
            seen_hashes = set()
            new_found = 0
            for row in all_rows:
                match_hash = row.get('match_id_hash', '')
                if match_hash and match_hash not in seen_hashes:
                    seen_hashes.add(match_hash)
                    
                    odds_data = None
                    if '1x2' in market:
                        odds_data = {
                            'OpeningOdds1': row.get('odds1', '') or row.get('odds1_prev', ''),
                            'OpeningOddsX': row.get('oddsx', '') or row.get('oddsx_prev', ''),
                            'OpeningOdds2': row.get('odds2', '') or row.get('odds2_prev', '')
                        }
                    elif 'ou25' in market:
                        odds_data = {
                            'OpeningOver': row.get('over', '') or row.get('over_prev', ''),
                            'OpeningUnder': row.get('under', '') or row.get('under_prev', '')
                        }
                    elif 'btts' in market:
                        odds_data = {
                            'OpeningYes': row.get('oddsyes', '') or row.get('yes', '') or row.get('oddsyes_prev', ''),
                            'OpeningNo': row.get('oddsno', '') or row.get('no', '') or row.get('oddsno_prev', '')
                        }
                    
                    if odds_data:
                        opening_by_hash[match_hash] = odds_data
                        cache[match_hash] = odds_data  # Add to long-term cache
                        new_found += 1
            
            elapsed = time.time() - start_time
            cached_count = len(match_hashes) - len(missing_hashes)
            print(f"[Opening] {cached_count} cached + {new_found} fetched = {len(opening_by_hash)}/{len(match_hashes)} in {elapsed:.1f}s")
            return opening_by_hash
            
        except Exception as e:
            print(f"[Opening] Error fetching opening odds: {e}")
            return {}
    
    def get_24h_odds_batch(self, market: str, match_hashes: List[str]) -> Dict[str, Dict]:
        """Get odds from ~24 hours ago for each match (for 'Son 24 saat' comparison).
        
        Strategy: Fetch snapshots from 20-28h ago window, pick closest to 24h.
        If no snapshot in that window, fall back to oldest available snapshot.
        
        Returns: {match_id_hash: {Odds24h_field: value, ...}, ...}
        """
        if not self.is_available or not match_hashes:
            return {}
        
        try:
            import time as t_mod
            from datetime import datetime, timedelta, timezone
            start_time = t_mod.time()
            
            history_table = f"{market}_history"
            
            now_utc = datetime.now(timezone.utc)
            window_start = (now_utc - timedelta(hours=28)).strftime('%Y-%m-%dT%H:%M:%S+00:00')
            window_end = (now_utc - timedelta(hours=20)).strftime('%Y-%m-%dT%H:%M:%S+00:00')
            target_time = now_utc - timedelta(hours=24)
            
            import concurrent.futures
            batch_size = 100
            
            def fetch_24h_batch(batch_hashes):
                hash_list = ','.join(batch_hashes)
                url = (f"{self._rest_url(history_table)}"
                       f"?match_id_hash=in.({hash_list})"
                       f"&scraped_at=gte.{window_start}"
                       f"&scraped_at=lte.{window_end}"
                       f"&order=scraped_at.asc&limit=3000")
                try:
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=30)
                    if resp.status_code == 200:
                        return resp.json()
                except Exception:
                    pass
                return []
            
            def fetch_oldest_batch(batch_hashes):
                hash_list = ','.join(batch_hashes)
                url = (f"{self._rest_url(history_table)}"
                       f"?match_id_hash=in.({hash_list})"
                       f"&order=scraped_at.asc&limit=2000")
                try:
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=30)
                    if resp.status_code == 200:
                        return resp.json()
                except Exception:
                    pass
                return []
            
            batches = [match_hashes[i:i+batch_size] for i in range(0, len(match_hashes), batch_size)]
            
            all_window_rows = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(fetch_24h_batch, batches))
            for batch_result in results:
                all_window_rows.extend(batch_result)
            
            best_by_hash = {}
            for row in all_window_rows:
                mh = row.get('match_id_hash', '')
                if not mh:
                    continue
                scraped = row.get('scraped_at', '')
                try:
                    row_time = datetime.fromisoformat(scraped.replace('Z', '+00:00'))
                    diff = abs((row_time - target_time).total_seconds())
                except:
                    diff = 999999
                
                if mh not in best_by_hash or diff < best_by_hash[mh][1]:
                    best_by_hash[mh] = (row, diff)
            
            found_hashes = set(best_by_hash.keys())
            missing = [h for h in match_hashes if h not in found_hashes]
            
            if missing:
                missing_batches = [missing[i:i+batch_size] for i in range(0, len(missing), batch_size)]
                all_oldest = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                    results = list(executor.map(fetch_oldest_batch, missing_batches))
                for batch_result in results:
                    all_oldest.extend(batch_result)
                
                seen = set()
                for row in all_oldest:
                    mh = row.get('match_id_hash', '')
                    if mh and mh not in seen:
                        seen.add(mh)
                        best_by_hash[mh] = (row, 999999)
            
            result = {}
            for mh, (row, _) in best_by_hash.items():
                odds_data = None
                if '1x2' in market:
                    odds_data = {
                        'OpeningOdds1': row.get('odds1', '') or row.get('odds1_prev', ''),
                        'OpeningOddsX': row.get('oddsx', '') or row.get('oddsx_prev', ''),
                        'OpeningOdds2': row.get('odds2', '') or row.get('odds2_prev', '')
                    }
                elif 'ou25' in market:
                    odds_data = {
                        'OpeningOver': row.get('over', '') or row.get('over_prev', ''),
                        'OpeningUnder': row.get('under', '') or row.get('under_prev', '')
                    }
                elif 'btts' in market:
                    odds_data = {
                        'OpeningYes': row.get('oddsyes', '') or row.get('yes', '') or row.get('oddsyes_prev', ''),
                        'OpeningNo': row.get('oddsno', '') or row.get('no', '') or row.get('oddsno_prev', '')
                    }
                if odds_data:
                    result[mh] = odds_data
            
            elapsed = t_mod.time() - start_time
            print(f"[24hOdds] {len(result)}/{len(match_hashes)} matches in {elapsed:.1f}s")
            return result
            
        except Exception as e:
            print(f"[24hOdds] Error: {e}")
            return {}
    
    def _normalize_row(self, row: Dict, market: str) -> Dict[str, Any]:
        """Convert lowercase Supabase columns to expected format"""
        if market in ['moneyway_1x2', 'dropping_1x2']:
            return {
                'Odds1': row.get('odds1', '-'),
                'OddsX': row.get('oddsx', '-'),
                'Odds2': row.get('odds2', '-'),
                'Pct1': row.get('pct1', ''),
                'Amt1': row.get('amt1', ''),
                'PctX': row.get('pctx', ''),
                'AmtX': row.get('amtx', ''),
                'Pct2': row.get('pct2', ''),
                'Amt2': row.get('amt2', ''),
                'Volume': row.get('volume', ''),
                'Odds1_prev': row.get('odds1_prev', ''),
                'OddsX_prev': row.get('oddsx_prev', ''),
                'Odds2_prev': row.get('odds2_prev', ''),
                'Trend1': row.get('trend1', ''),
                'TrendX': row.get('trendx', ''),
                'Trend2': row.get('trend2', '')
            }
        elif market in ['moneyway_ou25', 'dropping_ou25']:
            return {
                'Under': row.get('under', '-'),
                'Over': row.get('over', '-'),
                'Line': row.get('line', '2.5'),
                'PctUnder': row.get('pctunder', ''),
                'AmtUnder': row.get('amtunder', ''),
                'PctOver': row.get('pctover', ''),
                'AmtOver': row.get('amtover', ''),
                'Volume': row.get('volume', ''),
                'Under_prev': row.get('under_prev', ''),
                'Over_prev': row.get('over_prev', ''),
                'TrendUnder': row.get('trendunder', ''),
                'TrendOver': row.get('trendover', '')
            }
        elif market in ['moneyway_btts', 'dropping_btts']:
            yes_val = row.get('oddsyes', row.get('yes', '-'))
            no_val = row.get('oddsno', row.get('no', '-'))
            return {
                'Yes': yes_val,
                'No': no_val,
                'OddsYes': yes_val,
                'OddsNo': no_val,
                'PctYes': row.get('pctyes', ''),
                'AmtYes': row.get('amtyes', ''),
                'PctNo': row.get('pctno', ''),
                'AmtNo': row.get('amtno', ''),
                'Volume': row.get('volume', ''),
                'OddsYes_prev': row.get('oddsyes_prev', ''),
                'OddsNo_prev': row.get('oddsno_prev', ''),
                'TrendYes': row.get('trendyes', ''),
                'TrendNo': row.get('trendno', '')
            }
        return row
    
    def get_last_data_update(self) -> Optional[str]:
        """Get the most recent successful scraper completion timestamp.

        The append-only history tables can be temporarily unavailable while
        the current market tables are already updated.  scraper_signal is
        written after a successful current-data scrape, so prefer it and keep
        the history query only as a legacy fallback.
        """
        if not self.is_available:
            return None
        
        now = datetime.now()
        if (self._last_data_update_cache is not None and 
            self._last_data_update_cache_time is not None and
            (now - self._last_data_update_cache_time).total_seconds() < self._cache_duration):
            return self._last_data_update_cache
        
        latest_time = None
        try:
            url = (
                f"{self._rest_url('scraper_signal')}"
                "?source=eq.replit&signal_type=eq.scrape_complete"
                "&select=created_at&order=created_at.desc&limit=1"
            )
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=5)
            if resp.status_code == 200:
                rows = resp.json()
                if rows and rows[0].get('created_at'):
                    latest_time = rows[0]['created_at']

            # Keep older deployments usable until scraper_signal is available.
            if latest_time is None:
                url = f"{self._rest_url('moneyway_1x2_history')}?select=scraped_at&order=scraped_at.desc&limit=1"
                resp = self._get_http_client().get(url, headers=self._headers(), timeout=5)
                if resp.status_code == 200:
                    rows = resp.json()
                    if rows and rows[0].get('scraped_at'):
                        latest_time = rows[0]['scraped_at']
        except Exception:
            pass
        
        self._last_data_update_cache = latest_time
        self._last_data_update_cache_time = now
        
        return latest_time
    
    def get_alarm_settings(self) -> List[Dict]:
        """Get all alarm settings from database"""
        if not self.is_available:
            return []
        try:
            url = f"{self._rest_url('alarm_settings')}?select=*"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                return resp.json()
            return []
        except Exception as e:
            print(f"Error get_alarm_settings: {e}")
            return []
    
    def get_alarm_setting(self, alarm_type: str) -> Optional[Dict]:
        """Get specific alarm setting"""
        if not self.is_available:
            return None
        try:
            url = f"{self._rest_url('alarm_settings')}?alarm_type=eq.{alarm_type}&select=*"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                rows = resp.json()
                return rows[0] if rows else None
            return None
        except Exception as e:
            print(f"Error get_alarm_setting: {e}")
            return None
    
    def update_alarm_setting(self, alarm_type: str, enabled: bool, config: Dict) -> bool:
        """Update or create an alarm setting (upsert) - Admin Panel → Supabase yazma
        
        Bu fonksiyon Admin panelden değiştirilen ayarları Supabase'e yazar.
        AlarmCalculator sonraki hesaplamada bu ayarları okur.
        """
        if not self.is_available:
            print(f"[CONFIG SAVE] Supabase not available!")
            return False
        try:
            data = [{
                'alarm_type': alarm_type,
                'enabled': enabled,
                'config': config,
                'updated_at': datetime.now().isoformat()
            }]
            headers = self._headers()
            headers['Prefer'] = 'resolution=merge-duplicates,return=representation'
            
            url = f"{self._rest_url('alarm_settings')}?on_conflict=alarm_type"
            resp = self._get_http_client().post(url, headers=headers, json=data, timeout=10)
            
            if resp.status_code in [200, 201]:
                print(f"[CONFIG SAVE] {alarm_type}: Supabase'e kaydedildi (enabled={enabled})")
                return True
            else:
                print(f"[CONFIG SAVE ERROR] {alarm_type}: HTTP {resp.status_code} - {resp.text[:200]}")
                return False
        except Exception as e:
            print(f"[CONFIG SAVE ERROR] {alarm_type}: {e}")
            return False
    
    def delete_alarm_setting(self, alarm_type: str) -> bool:
        """Delete an alarm setting from database"""
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('alarm_settings')}?alarm_type=eq.{alarm_type}"
            resp = httpx.delete(url, headers=self._headers(), timeout=10)
            return resp.status_code in [200, 204]
        except Exception as e:
            print(f"Error delete_alarm_setting: {e}")
            return False
    
    def get_6h_odds_history(self, market: str) -> Dict[str, Dict[str, Any]]:
        """Drop markets: En eski snapshot (açılış oranı) vs Son snapshot = Toplam düşüş.
        OPTIMIZED: Her maç için oldest + last record."""
        if not self.is_available or not market.startswith('dropping'):
            return {}
        
        history_table = f"{market}_history"
        
        try:
            import time
            from datetime import datetime, timezone
            from concurrent.futures import ThreadPoolExecutor
            start_time = time.time()
            
            if market == 'dropping_1x2':
                sels = ['odds1', 'oddsx', 'odds2']
                select_cols = 'home,away,odds1,oddsx,odds2,scraped_at'
            elif market == 'dropping_ou25':
                sels = ['under', 'over']
                select_cols = 'home,away,under,over,scraped_at'
            elif market == 'dropping_btts':
                sels = ['oddsyes', 'oddsno']
                select_cols = 'home,away,oddsyes,oddsno,scraped_at'
            else:
                return {}
            
            def fetch_unique_matches_last():
                seen = set()
                rows = []
                offset = 0
                max_unique = 600
                while len(rows) < max_unique:
                    url = f"{self._rest_url(history_table)}?select={select_cols}&order=scraped_at.desc&offset={offset}&limit=1000"
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
                    if resp.status_code != 200:
                        break
                    batch = resp.json()
                    if not batch:
                        break
                    for row in batch:
                        key = f"{row.get('home', '')}|{row.get('away', '')}"
                        if key not in seen:
                            seen.add(key)
                            rows.append(row)
                            if len(rows) >= max_unique:
                                break
                    if len(batch) < 1000 or len(rows) >= max_unique:
                        break
                    offset += 1000
                    if offset > 10000:
                        break
                return rows
            
            def fetch_oldest():
                seen = set()
                rows = []
                offset = 0
                while len(rows) < 600:
                    url = f"{self._rest_url(history_table)}?select={select_cols}&order=scraped_at.asc&offset={offset}&limit=1000"
                    resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
                    if resp.status_code != 200:
                        break
                    batch = resp.json()
                    if not batch:
                        break
                    for row in batch:
                        key = f"{row.get('home', '')}|{row.get('away', '')}"
                        if key not in seen:
                            seen.add(key)
                            rows.append(row)
                    if len(batch) < 1000:
                        break
                    offset += 1000
                    if offset > 10000:
                        break
                return rows
            
            with ThreadPoolExecutor(max_workers=2) as executor:
                future_last = executor.submit(fetch_unique_matches_last)
                future_oldest = executor.submit(fetch_oldest)
                last_rows = future_last.result()
                oldest_rows = future_oldest.result()
            
            match_last = {f"{r.get('home', '')}|{r.get('away', '')}": r for r in last_rows}
            match_oldest = {f"{r.get('home', '')}|{r.get('away', '')}": r for r in oldest_rows}
            
            if not match_last:
                return {}
            
            result = {}
            for key in match_last.keys():
                if key in match_oldest:
                    ref_row = match_oldest[key]
                else:
                    ref_row = match_last[key]
                
                last_row = match_last[key]
                home, away = key.split('|', 1) if '|' in key else (key, '')
                
                match_data = {'home': home, 'away': away, 'values': {}, 'first_scraped': ref_row.get('scraped_at', '')}
                for sel in sels:
                    old_val = self._parse_numeric(ref_row.get(sel, ''))
                    new_val = self._parse_numeric(last_row.get(sel, ''))
                    if old_val is None: old_val = new_val
                    if new_val is None: new_val = old_val
                    pct_change = 0
                    trend = 'stable'
                    if old_val and new_val and old_val > 0:
                        pct_change = ((new_val - old_val) / old_val) * 100
                        trend = 'down' if new_val < old_val else ('up' if new_val > old_val else 'stable')
                    match_data['values'][sel] = {'old': old_val, 'new': new_val, 'pct_change': round(pct_change, 1), 'trend': trend, 'history': [old_val, new_val]}
                result[key] = match_data
            
            elapsed = time.time() - start_time
            print(f"[Drop] Got {len(result)} matches for {market} in {elapsed:.1f}s (oldest→latest comparison)")
            return result
            
        except Exception as e:
            print(f"[Drop] Error: {e}")
            return {}
    
    def _parse_numeric(self, val: Any) -> Optional[float]:
        if val is None or val == '' or val == '-':
            return None
        try:
            return float(str(val).replace(',', '.').split('\n')[0])
        except:
            return None
    
    def get_match_history_for_sharp(self, home: str, away: str, history_table: str) -> List[Dict]:
        """Get match history for Sharp calculation (all snapshots)"""
        if not self.is_available:
            return []
        
        try:
            from urllib.parse import quote
            home_enc = quote(home, safe='')
            away_enc = quote(away, safe='')
            url = f"{self._rest_url(history_table)}?home=eq.{home_enc}&away=eq.{away_enc}&order=scraped_at.asc&limit=1000"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code == 200:
                return resp.json()
            else:
                print(f"[Sharp] History fetch failed: {resp.status_code} for {home} vs {away}")
            return []
        except Exception as e:
            print(f"[Sharp] History error for {home} vs {away}: {e}")
            return []
    
    def save_sharp_config(self, config: Dict) -> bool:
        """Save Sharp config to Supabase"""
        return True
    
    def delete_all_sharp_alarms(self) -> bool:
        """Delete all Sharp alarms"""
        return True
    
    def _count_rows_before(self, table: str, date_col: str, cutoff_date: str) -> int:
        """date_col < cutoff_date olan satir sayisini dondur. Tablo yoksa -1, kalici hata/0 ise 0.
        Gecici ag/SSL hatalarinda (or. '[SSL] record layer failure') 3 kez dener — boylece
        anlik bir blip yuzunden o tablonun temizligi gun boyu atlanmaz."""
        last_err = None
        for attempt in range(3):
            try:
                headers = self._headers()
                headers['Prefer'] = 'count=exact'
                url = f"{self._rest_url(table)}?{date_col}=lt.{cutoff_date}&select={date_col}&limit=1"
                resp = self._get_http_client().get(url, headers=headers, timeout=30)
                if resp.status_code == 404:
                    return -1
                cr = resp.headers.get('content-range', '')
                if '/' in cr:
                    total = cr.split('/')[-1]
                    if total.isdigit():
                        return int(total)
                return 0
            except Exception as e:
                last_err = e
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
        print(f"[Cleanup] count error {table} (3 deneme): {last_err}")
        return 0

    def _delete_before_simple(self, table: str, date_col: str, cutoff_date: str,
                               _retries: int = 3, _chunk_fallback: bool = True) -> int:
        """DELETE: date_col < cutoff_date olan TUM satirlari siler.
        match_id_hash eslestirmesi YOK — bagli fixture olsun olmasin (orphan dahil) her eski
        satir gider. Silinen satir sayisini dondurur. Tablo yoksa 0.

        Buyuk tablolarda (milyonlarca satir birikince) tek-statement DELETE Supabase/PostgREST
        tarafinda statement timeout'a takilip 500 donebiliyor. Bu yuzden:
        1. Once birkac kez (backoff ile) tek-statement DELETE denenir (normal gunluk calisma
           icin bu yeterli, kucuk artis miktarlari hizlica silinir).
        2. Hepsi basarisiz olursa (orn. cok buyuk bir birikinti varsa) gune-gune (chunk'li)
           silmeye dusulur — her chunk kendi cutoff'una kadar tek-statement DELETE'tir, boylece
           tek bir asiri buyuk statement yerine bir dizi kucuk/sinirli statement calisir ve
           herhangi biri basarisiz olursa sadece o gun yeniden denenir, tum islem iptal olmaz."""
        last_status = None
        for attempt in range(_retries):
            try:
                headers = self._headers()
                headers['Prefer'] = 'count=exact'
                url = f"{self._rest_url(table)}?{date_col}=lt.{cutoff_date}"
                resp = httpx.delete(url, headers=headers, timeout=120)
                if resp.status_code in (200, 204):
                    cr = resp.headers.get('content-range', '')
                    if '/' in cr:
                        t = cr.split('/')[-1]
                        if t.isdigit():
                            return int(t)
                    return 0
                if resp.status_code == 404:
                    return 0
                last_status = resp.status_code
                print(f"[Cleanup] {table} simple delete failed (attempt {attempt + 1}/{_retries}): {resp.status_code}")
            except Exception as e:
                last_status = str(e)
                print(f"[Cleanup] {table} simple delete error (attempt {attempt + 1}/{_retries}): {e}")
            if attempt < _retries - 1:
                time.sleep(2 * (attempt + 1))

        if not _chunk_fallback:
            print(f"[Cleanup] {table}: tum denemeler basarisiz ({last_status}), chunk fallback devre disi")
            return 0

        print(f"[Cleanup] {table}: tek-statement DELETE basarisiz ({last_status}), gune-gune chunk'li silmeye geciliyor...")
        return self._delete_before_chunked(table, date_col, cutoff_date)

    def _oldest_date_value(self, table: str, date_col: str) -> Optional[str]:
        """Tablodaki en eski date_col degerini dondurur (chunk fallback'in nereden
        baslayacagini bilmesi icin). Tablo bos/erisilemezse None."""
        try:
            headers = self._headers()
            url = f"{self._rest_url(table)}?select={date_col}&order={date_col}.asc&limit=1"
            resp = httpx.get(url, headers=headers, timeout=30)
            if resp.status_code == 200:
                rows = resp.json()
                if rows:
                    return rows[0].get(date_col)
        except Exception as e:
            print(f"[Cleanup] {table}: en eski tarih sorgusu hatasi: {e}")
        return None

    def _delete_before_chunked(self, table: str, date_col: str, cutoff_date: str,
                                max_days: int = 3650) -> int:
        """Gune-gune (en eskiden en yeniye) chunk'li DELETE fallback. Her chunk kendi
        icinde `date_col >= gun AND date_col < gun+1` araligini tek-statement siler, boylece
        tek bir asiri buyuk DELETE yerine sinirli boyutlu statement'lar calisir.

        Baslangic noktasi SABIT bir gun sayisi (orn. son 90 gun) DEGIL, tablodaki gercek
        en eski kaydin tarihidir - boylece 90 gunden daha eski bir birikinti varsa da
        (onceki hatali cleanup'lardan kalma cok eski veri gibi) atlanmadan islenir.
        Bir chunk birkac denemeden sonra hala basarisiz olursa ATLANDI olarak ayrica
        loglanir ve bir sonraki gunku cleanup calismasinda (ayni sorgu yeniden en eski
        tarihten baslayacagi icin) otomatik olarak tekrar denenir - tum islem sessizce
        "tamamlandi" sayilmaz. Toplam silinen satir sayisini dondurur."""
        from datetime import datetime as _dt, timedelta as _td

        try:
            cutoff_dt = _dt.strptime(cutoff_date[:10], '%Y-%m-%d').date()
        except Exception as e:
            print(f"[Cleanup] {table}: chunk fallback cutoff parse hatasi: {e}")
            return 0

        oldest_raw = self._oldest_date_value(table, date_col)
        if oldest_raw:
            try:
                oldest_dt = _dt.strptime(str(oldest_raw)[:10], '%Y-%m-%d').date()
            except Exception:
                oldest_dt = cutoff_dt - _td(days=max_days)
        else:
            # En eski tarih okunamadi (bos tablo veya sorgu hatasi) - guvenlik icin
            # genis bir pencere dene, veri yoksa zaten chunk'lar no-op donecek.
            oldest_dt = cutoff_dt - _td(days=max_days)

        span_days = (cutoff_dt - oldest_dt).days
        if span_days > max_days:
            print(f"[Cleanup] {table}: en eski kayit {oldest_dt} - {span_days} gunluk aralik {max_days} gun ile sinirlandirildi, kalan sonraki calismada islenecek")
            oldest_dt = cutoff_dt - _td(days=max_days)

        total = 0
        skipped_days = []
        day = oldest_dt
        while day < cutoff_dt:
            next_day = day + _td(days=1)
            day_str = day.strftime('%Y-%m-%d')
            next_str = next_day.strftime('%Y-%m-%d')
            chunk_count = None
            ok = False
            for attempt in range(2):
                try:
                    headers = self._headers()
                    headers['Prefer'] = 'count=exact'
                    url = f"{self._rest_url(table)}?{date_col}=gte.{day_str}&{date_col}=lt.{next_str}"
                    resp = httpx.delete(url, headers=headers, timeout=90)
                    if resp.status_code in (200, 204):
                        cr = resp.headers.get('content-range', '')
                        chunk_count = 0
                        if '/' in cr:
                            t = cr.split('/')[-1]
                            if t.isdigit():
                                chunk_count = int(t)
                        ok = True
                        break
                    if resp.status_code == 404:
                        chunk_count = 0
                        ok = True
                        break
                    print(f"[Cleanup] {table} chunk {day_str} delete failed (attempt {attempt + 1}/2): {resp.status_code}")
                except Exception as e:
                    print(f"[Cleanup] {table} chunk {day_str} delete error (attempt {attempt + 1}/2): {e}")
                time.sleep(2)
            if not ok:
                skipped_days.append(day_str)
                print(f"[Cleanup] {table} chunk {day_str}: ATLANDI (denemeler basarisiz) - bir sonraki calismada tekrar denenecek")
            elif chunk_count:
                total += chunk_count
                print(f"[Cleanup] {table} chunk {day_str}: {chunk_count} satir silindi")
            day = next_day

        if skipped_days:
            print(f"[Cleanup] {table}: chunk'li silme KISMEN tamamlandi - {total} satir silindi, {len(skipped_days)} gun atlandi ({skipped_days[:5]}{'...' if len(skipped_days) > 5 else ''})")
        else:
            print(f"[Cleanup] {table}: chunk'li silme tamamlandi - toplam {total} satir")
        return total

    def cleanup_old_matches(self, cutoff_date: str) -> Dict[str, int]:
        """
        cutoff_date (YYYY-MM-DD) tarihinden ESKI tum verileri siler.

        Snapshot/history/live tablolari satirin KENDI tarih kolonuna gore silinir
        (live_snapshots.snapshot_at, *_snapshots.scraped_at_utc, *_history.scraped_at) —
        boylece bagli fixture'i olmayan ORPHAN satirlar da temizlenir ("ne olursa olsun").
        Cutoff = today - 8 gun: son 7 gun + gelecek korunur. Gelecek tarihli fixture'lar silinmez.

        Returns count of deleted records per table.
        """
        if not self.is_available:
            return {}
        
        deleted = {}

        from datetime import datetime as _dt, timedelta as _td
        try:
            _cutoff_dt = _dt.strptime(cutoff_date, '%Y-%m-%d')
            today_dt = _cutoff_dt + _td(days=8)
            signal_cutoff_d1 = (today_dt - _td(days=1)).strftime('%Y-%m-%d')
            scraper_signal_cutoff = (today_dt - _td(days=7)).strftime('%Y-%m-%dT00:00:00')
            telegram_cutoff = (today_dt - _td(days=30)).strftime('%Y-%m-%dT00:00:00')
        except Exception:
            signal_cutoff_d1 = cutoff_date
            scraper_signal_cutoff = cutoff_date + 'T00:00:00'
            telegram_cutoff = cutoff_date + 'T00:00:00'

        # Snapshot tablolari: satirin KENDI tarihine (scraped_at_utc) gore D-8 oncesi
        # her satir tek-statement SQL ile silinir — orphan dahil, fixture eslestirmesine bakilmaz.
        snapshot_tables = ['moneyway_snapshots', 'dropping_odds_snapshots']
        for table in snapshot_tables:
            table_count = self._delete_before_simple(table, 'scraped_at_utc', cutoff_date)
            if table_count > 0:
                deleted[table] = table_count
            print(f"[Cleanup] {table}: {table_count} satir silindi (scraped_at_utc < {cutoff_date})")

        # live_snapshots: EN BUYUK tablo. Hash eslestirmesi YOK — snapshot_at'e gore
        # D-8 oncesi her satir tek-statement SQL ile silinir (orphan/birikinti dahil).
        ls_count = self._delete_before_simple('live_snapshots', 'snapshot_at', cutoff_date)
        if ls_count > 0:
            deleted['live_snapshots'] = ls_count
        print(f"[Cleanup] live_snapshots: {ls_count} satir silindi (snapshot_at < {cutoff_date})")

        # polymarket_trades: 30 gunden eski satirlar silinir (traded_at kolonu)
        from datetime import datetime as _dt2, timedelta as _td2
        try:
            poly_cutoff = (today_dt - _td2(days=30)).strftime('%Y-%m-%d')
        except Exception:
            poly_cutoff = cutoff_date
        pt_count = self._delete_before_simple('polymarket_trades', 'traded_at', poly_cutoff)
        if pt_count > 0:
            deleted['polymarket_trades'] = pt_count
        print(f"[Cleanup] polymarket_trades: {pt_count} satir silindi (traded_at < {poly_cutoff})")

        # History tablolari: scraped_at'e (Turkiye +03:00 string, lex karsilastirma) gore
        # D-8 oncesi her satir silinir — orphan dahil. (id PK yok → tek-statement.)
        history_tables = ['moneyway_1x2_history', 'moneyway_ou25_history', 'moneyway_btts_history',
                          'dropping_1x2_history', 'dropping_ou25_history', 'dropping_btts_history']
        for table in history_tables:
            table_count = self._delete_before_simple(table, 'scraped_at', cutoff_date)
            if table_count > 0:
                deleted[table] = table_count
            print(f"[Cleanup] {table}: {table_count} satir silindi (scraped_at < {cutoff_date})")

        # Ana market tablolari (guncel-durum, upsert): match_id_hash KOLONU YOK — kendi 'date'
        # (mac tarihi, ISO timestamp) kolonuna gore D-8 oncesi her satir tek-statement SQL ile
        # silinir. (Eski hash-bazli silme var olmayan kolona filtre uyguluyordu, bu yuzden bu
        # tablolar hic temizlenmiyordu.)
        main_tables = ['moneyway_1x2', 'moneyway_ou25', 'moneyway_btts',
                       'dropping_1x2', 'dropping_ou25', 'dropping_btts']
        for table in main_tables:
            table_count = self._delete_before_simple(table, 'date', cutoff_date)
            if table_count > 0:
                deleted[table] = table_count
            print(f"[Cleanup] {table}: {table_count} satir silindi (date < {cutoff_date})")

        # fixtures + live_fixtures: kendi 'fixture_date' kolonuna gore D-8 oncesi her satir
        # tek-statement SQL ile silinir (match_id_hash null olsa bile gider — orphan dahil).
        for fix_table in ['fixtures', 'live_fixtures']:
            fix_count = self._delete_before_simple(fix_table, 'fixture_date', cutoff_date)
            if fix_count > 0:
                deleted[fix_table] = fix_count
            print(f"[Cleanup] {fix_table}: {fix_count} satir silindi (fixture_date < {cutoff_date})")
        
        # Sinyal tablolari (confirmed_money, underdog, fake_sharp, confirmed_money_v2, early_money_lock)
        # tarih bazli silinmiyor — tum gecmis sinyaller korunur.

        ss_count = 0
        try:
            headers_del = self._headers()
            headers_del['Prefer'] = 'return=representation'
            del_url = f"{self._rest_url('scraper_signal')}?created_at=lt.{scraper_signal_cutoff}"
            del_resp = httpx.delete(del_url, headers=headers_del, timeout=60)
            if del_resp.status_code == 200:
                try:
                    ss_count = len(del_resp.json()) if isinstance(del_resp.json(), list) else 0
                    if ss_count > 0:
                        deleted['scraper_signal'] = ss_count
                except:
                    pass
            elif del_resp.status_code not in [204, 404]:
                print(f"[Cleanup] Error deleting scraper_signal: {del_resp.status_code}")
            print(f"[Cleanup] scraper_signal: {ss_count} satir silindi (created_at < {scraper_signal_cutoff})")
        except Exception as e:
            print(f"[Cleanup] Exception for scraper_signal: {e}")

        tg_count = 0
        try:
            headers_del = self._headers()
            headers_del['Prefer'] = 'return=representation'
            del_url = f"{self._rest_url('telegram_sent_log')}?last_sent_at=lt.{telegram_cutoff}"
            del_resp = httpx.delete(del_url, headers=headers_del, timeout=60)
            if del_resp.status_code == 200:
                try:
                    tg_count = len(del_resp.json()) if isinstance(del_resp.json(), list) else 0
                    if tg_count > 0:
                        deleted['telegram_sent_log'] = tg_count
                except:
                    pass
            elif del_resp.status_code not in [204, 404]:
                print(f"[Cleanup] Error deleting telegram_sent_log: {del_resp.status_code}")
            print(f"[Cleanup] telegram_sent_log: {tg_count} satir silindi (last_sent_at < {telegram_cutoff} / >30d)")
        except Exception as e:
            print(f"[Cleanup] Exception for telegram_sent_log: {e}")

        return deleted
    
    def _snapshot_to_legacy(self, snap: Dict, market: str) -> Dict[str, Any]:
        result = {
            'ScrapedAt': snap.get('scraped_at', ''),
            'Volume': snap.get('volume', '')
        }
        
        if market in ['moneyway_1x2', 'dropping_1x2']:
            result.update({
                'Odds1': snap.get('odds_1'),
                'OddsX': snap.get('odds_x'),
                'Odds2': snap.get('odds_2'),
                'Pct1': snap.get('pct_1', ''),
                'Amt1': snap.get('amt_1', ''),
                'PctX': snap.get('pct_x', ''),
                'AmtX': snap.get('amt_x', ''),
                'Pct2': snap.get('pct_2', ''),
                'Amt2': snap.get('amt_2', ''),
                'Trend1': snap.get('trend_1', ''),
                'TrendX': snap.get('trend_x', ''),
                'Trend2': snap.get('trend_2', '')
            })
        elif market in ['moneyway_ou25', 'dropping_ou25']:
            result.update({
                'Under': snap.get('under_odds'),
                'Over': snap.get('over_odds'),
                'Line': snap.get('line', '2.5'),
                'PctUnder': snap.get('pct_under', ''),
                'AmtUnder': snap.get('amt_under', ''),
                'PctOver': snap.get('pct_over', ''),
                'AmtOver': snap.get('amt_over', ''),
                'TrendUnder': snap.get('trend_under', ''),
                'TrendOver': snap.get('trend_over', '')
            })
        elif market in ['moneyway_btts', 'dropping_btts']:
            result.update({
                'OddsYes': snap.get('yes_odds'),
                'OddsNo': snap.get('no_odds'),
                'PctYes': snap.get('pct_yes', ''),
                'AmtYes': snap.get('amt_yes', ''),
                'PctNo': snap.get('pct_no', ''),
                'AmtNo': snap.get('amt_no', ''),
                'TrendYes': snap.get('trend_yes', ''),
                'TrendNo': snap.get('trend_no', '')
            })
        
        return result

    def upload_to_storage(self, bucket: str, file_path: str, file_data: bytes, content_type: str = 'image/png') -> Optional[str]:
        """Upload file to Supabase Storage and return public URL"""
        if not self.is_available:
            return None
        try:
            url = f"{self.url}/storage/v1/object/{bucket}/{file_path}"
            headers = {
                "apikey": self.key,
                "Authorization": f"Bearer {self.key}",
                "Content-Type": content_type
            }
            resp = self._get_http_client().post(url, content=file_data, headers=headers, timeout=30)
            if resp.status_code in [200, 201]:
                return f"{self.url}/storage/v1/object/public/{bucket}/{file_path}"
            print(f"[Supabase] Storage upload failed: {resp.status_code} {resp.text[:200]}")
            return None
        except Exception as e:
            print(f"[Supabase] Storage upload error: {e}")
            return None

    def get_analyses(self, category: str = None) -> List[Dict]:
        """Get analyses from Supabase, optionally filtered by category"""
        if not self.is_available:
            return []
        try:
            url = f"{self._rest_url('analyses')}?order=created_at.desc"
            if category:
                url += f"&category=eq.{category}"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code == 200:
                return resp.json()
            return []
        except Exception as e:
            print(f"[Supabase] get_analyses error: {e}")
            return []

    def create_analysis(self, title: str, content: str, image_url: str = None, category: str = 'analysis', match_id_hash: str = None, odds: str = None, confidence: float = None, analyst_id: int = None, preference: str = None) -> Optional[Dict]:
        """Create new analysis entry"""
        if not self.is_available:
            return None
        try:
            data = {"title": title, "content": content, "image_url": image_url, "category": category}
            if match_id_hash:
                data["match_id_hash"] = match_id_hash
            if odds:
                data["odds"] = odds
            if confidence is not None:
                data["confidence"] = confidence
            if analyst_id is not None:
                data["analyst_id"] = analyst_id
            if preference:
                data["preference"] = preference
            resp = self._get_http_client().post(self._rest_url('analyses'), json=data, headers=self._headers(), timeout=15)
            if resp.status_code in [200, 201]:
                result = resp.json()
                return result[0] if isinstance(result, list) else result
            if resp.status_code == 400 and 'preference' in resp.text and preference:
                print(f"[Supabase] create_analysis: preference column not found, retrying without it")
                data.pop("preference", None)
                resp = self._get_http_client().post(self._rest_url('analyses'), json=data, headers=self._headers(), timeout=15)
                if resp.status_code in [200, 201]:
                    result = resp.json()
                    return result[0] if isinstance(result, list) else result
            if resp.status_code == 400 and 'match_id_hash' in resp.text and match_id_hash:
                print(f"[Supabase] create_analysis: match_id_hash column not found, retrying without it")
                data.pop("match_id_hash", None)
                resp = self._get_http_client().post(self._rest_url('analyses'), json=data, headers=self._headers(), timeout=15)
                if resp.status_code in [200, 201]:
                    result = resp.json()
                    return result[0] if isinstance(result, list) else result
            print(f"[Supabase] create_analysis failed: {resp.status_code} {resp.text[:200]}")
            return None
        except Exception as e:
            print(f"[Supabase] create_analysis error: {e}")
            return None

    def update_analysis(self, analysis_id: int, title: str, content: str, image_url: str = None, match_id_hash: str = None, odds: str = None, confidence: float = None, analyst_id: int = None, preference: str = None) -> bool:
        """Update analysis by id"""
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('analyses')}?id=eq.{analysis_id}"
            headers = self._headers()
            headers["Prefer"] = "return=minimal"
            data = {"title": title, "content": content}
            if image_url is not None:
                data["image_url"] = image_url
            if match_id_hash is not None:
                data["match_id_hash"] = match_id_hash
            if odds is not None:
                data["odds"] = odds
            if confidence is not None:
                data["confidence"] = confidence
            if analyst_id is not None:
                data["analyst_id"] = analyst_id
            if preference is not None:
                data["preference"] = preference
            resp = httpx.patch(url, json=data, headers=headers, timeout=15)
            if resp.status_code in [200, 204]:
                return True
            if resp.status_code == 400 and 'preference' in resp.text and preference is not None:
                print(f"[Supabase] update_analysis: preference column not found, retrying without it")
                data.pop("preference", None)
                resp = httpx.patch(url, json=data, headers=headers, timeout=15)
                if resp.status_code in [200, 204]:
                    return True
            if resp.status_code == 400 and 'match_id_hash' in resp.text and match_id_hash is not None:
                print(f"[Supabase] update_analysis: match_id_hash column not found, retrying without it")
                data.pop("match_id_hash", None)
                resp = httpx.patch(url, json=data, headers=headers, timeout=15)
                return resp.status_code in [200, 204]
            return False
        except Exception as e:
            print(f"[Supabase] update_analysis error: {e}")
            return False

    def delete_analysis(self, analysis_id: int) -> bool:
        """Delete analysis by id"""
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('analyses')}?id=eq.{analysis_id}"
            headers = self._headers()
            headers["Prefer"] = "return=minimal"
            resp = httpx.delete(url, headers=headers, timeout=15)
            return resp.status_code in [200, 204]
        except Exception as e:
            print(f"[Supabase] delete_analysis error: {e}")
            return False

    def get_analysts(self, active_only: bool = False) -> List[Dict]:
        if not self.is_available:
            return []
        try:
            url = f"{self._rest_url('analysts')}?order=created_at.asc"
            if active_only:
                url += "&is_active=eq.true"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code == 200:
                return resp.json()
            return []
        except Exception as e:
            print(f"[Supabase] get_analysts error: {e}")
            return []

    def create_analyst(self, name: str, avatar_url: str = None, bio: str = None) -> Optional[Dict]:
        if not self.is_available:
            return None
        try:
            data = {"name": name}
            if avatar_url:
                data["avatar_url"] = avatar_url
            if bio:
                data["bio"] = bio
            headers = self._headers()
            headers["Prefer"] = "return=representation"
            resp = self._get_http_client().post(self._rest_url('analysts'), json=data, headers=headers, timeout=15)
            if resp.status_code in [200, 201]:
                result = resp.json()
                return result[0] if isinstance(result, list) else result
            print(f"[Supabase] create_analyst failed: {resp.status_code} {resp.text[:200]}")
            return None
        except Exception as e:
            print(f"[Supabase] create_analyst error: {e}")
            return None

    def update_analyst(self, analyst_id: int, data: Dict) -> bool:
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('analysts')}?id=eq.{analyst_id}"
            headers = self._headers()
            headers["Prefer"] = "return=minimal"
            resp = httpx.patch(url, json=data, headers=headers, timeout=15)
            return resp.status_code in [200, 204]
        except Exception as e:
            print(f"[Supabase] update_analyst error: {e}")
            return False

    def delete_analyst(self, analyst_id: int) -> bool:
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('analysts')}?id=eq.{analyst_id}"
            headers = self._headers()
            headers["Prefer"] = "return=minimal"
            resp = httpx.delete(url, headers=headers, timeout=15)
            return resp.status_code in [200, 204]
        except Exception as e:
            print(f"[Supabase] delete_analyst error: {e}")
            return False

    def get_analyst_stats(self) -> Dict[int, Dict]:
        if not self.is_available:
            return {}
        try:
            url = f"{self._rest_url('analyses')}?select=analyst_id,result,odds&analyst_id=not.is.null&category=eq.analysis"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code != 200:
                return {}
            rows = resp.json()
            stats = {}
            for row in rows:
                aid = row.get('analyst_id')
                if not aid:
                    continue
                if aid not in stats:
                    stats[aid] = {'total': 0, 'won': 0, 'lost': 0, 'push': 0, 'void': 0, 'pending': 0, 'odds_sum': 0.0, 'odds_count': 0, 'won_odds_sum': 0.0}
                s = stats[aid]
                s['total'] += 1
                result = row.get('result')
                if result in ('won', 'lost', 'push', 'void'):
                    s[result] += 1
                else:
                    s['pending'] += 1
                odds_str = row.get('odds')
                if odds_str:
                    try:
                        odds_val = float(odds_str)
                        s['odds_sum'] += odds_val
                        s['odds_count'] += 1
                        if result == 'won':
                            s['won_odds_sum'] += odds_val
                    except (ValueError, TypeError):
                        pass
            for aid, s in stats.items():
                decided = s['won'] + s['lost']
                s['success_pct'] = round((s['won'] / decided) * 100, 1) if decided > 0 else 0.0
                s['avg_odds'] = round(s['odds_sum'] / s['odds_count'], 2) if s['odds_count'] > 0 else 0.0
                if decided > 0:
                    net_profit = s['won_odds_sum'] - decided
                    s['net_profit'] = round(net_profit, 2)
                    s['roi_pct'] = round((net_profit / decided) * 100, 1)
                else:
                    s['net_profit'] = 0.0
                    s['roi_pct'] = 0.0
            return stats
        except Exception as e:
            print(f"[Supabase] get_analyst_stats error: {e}")
            return {}

    def update_analysis_result(self, analysis_id: int, result: str, result_note: str = None) -> bool:
        if not self.is_available:
            return False
        try:
            url = f"{self._rest_url('analyses')}?id=eq.{analysis_id}"
            headers = self._headers()
            headers["Prefer"] = "return=minimal"
            data = {"result": result}
            if result_note is not None:
                data["result_note"] = result_note
            resp = httpx.patch(url, json=data, headers=headers, timeout=15)
            return resp.status_code in [200, 204]
        except Exception as e:
            print(f"[Supabase] update_analysis_result error: {e}")
            return False

    def ensure_analyses_table(self):
        """Check if analyses table exists"""
        if not self.is_available:
            return
        try:
            check_url = f"{self._rest_url('analyses')}?select=id&limit=1"
            resp = self._get_http_client().get(check_url, headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                print("[Supabase] analyses table exists")
                return
            print("[Supabase] analyses table needs to be created - please create it in Supabase dashboard")
        except Exception as e:
            print(f"[Supabase] Error checking analyses table: {e}")

    def _ensure_favorites_table(self):
        if getattr(self, '_fav_table_ok', False):
            return True
        try:
            url = f"{self._rest_url('license_favorites')}?select=id&limit=0"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=5)
            if resp.status_code == 200:
                self._fav_table_ok = True
                return True
            print(f"[Supabase] license_favorites table not found (status {resp.status_code}). Please create it in Supabase Dashboard SQL Editor:")
            print("""  CREATE TABLE IF NOT EXISTS license_favorites (
    id SERIAL PRIMARY KEY,
    license_key TEXT NOT NULL,
    match_key TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(license_key, match_key)
  );""")
            return False
        except Exception as e:
            print(f"[Supabase] _ensure_favorites_table error: {e}")
            return False

    def toggle_favorite(self, license_key: str, match_key: str) -> Dict:
        if not self.is_available or not license_key or not match_key:
            return {'favorited': False, 'total_count': 0}
        if not self._ensure_favorites_table():
            return {'favorited': False, 'total_count': 0, 'error': 'table_missing'}
        try:
            import urllib.parse
            lk = urllib.parse.quote(license_key, safe='')
            mk = urllib.parse.quote(match_key, safe='')
            check_url = f"{self._rest_url('license_favorites')}?license_key=eq.{lk}&match_key=eq.{mk}&select=id"
            resp = self._get_http_client().get(check_url, headers=self._headers(), timeout=10)
            print(f"[Supabase] toggle_favorite check: status={resp.status_code}, rows={len(resp.json()) if resp.status_code == 200 else 'N/A'}")
            if resp.status_code == 200 and resp.json():
                row_id = resp.json()[0]['id']
                del_url = f"{self._rest_url('license_favorites')}?id=eq.{row_id}"
                del_resp = self._get_http_client().delete(del_url, headers=self._headers(), timeout=10)
                print(f"[Supabase] toggle_favorite DELETE id={row_id}: status={del_resp.status_code}")
                if del_resp.status_code not in (200, 204):
                    print(f"[Supabase] DELETE failed: {del_resp.text[:200]}")
                    return {'error': 'delete_failed'}
                favorited = False
            else:
                ins_headers = {**self._headers(), 'Prefer': 'return=minimal'}
                ins_resp = self._get_http_client().post(
                    self._rest_url('license_favorites'),
                    headers=ins_headers,
                    json={'license_key': license_key, 'match_key': match_key},
                    timeout=10
                )
                print(f"[Supabase] toggle_favorite INSERT: status={ins_resp.status_code}")
                if ins_resp.status_code not in (200, 201, 204):
                    print(f"[Supabase] INSERT failed: {ins_resp.text[:200]}")
                    return {'error': 'insert_failed'}
                favorited = True
            count_url = f"{self._rest_url('license_favorites')}?match_key=eq.{mk}&select=id"
            cr = self._get_http_client().get(count_url, headers=self._headers(), timeout=10)
            total = 0
            if cr.status_code == 200:
                total = len(cr.json())
            print(f"[Supabase] toggle_favorite count: favorited={favorited}, total={total}")
            return {'favorited': favorited, 'total_count': total}
        except Exception as e:
            print(f"[Supabase] toggle_favorite error: {e}")
            return {'favorited': False, 'total_count': 0}

    def get_favorites_bootstrap(self, license_key: str) -> Optional[Dict[str, Any]]:
        """Return this user's favorites and global counts from one table read."""
        if not self.is_available or not license_key:
            return {'favorites': [], 'counts': {}}
        if not self._ensure_favorites_table():
            return None
        try:
            url = f"{self._rest_url('license_favorites')}?select=license_key,match_key"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code != 200:
                return None
            rows = resp.json()
            if not isinstance(rows, list):
                return None

            favorites = []
            counts: Dict[str, int] = {}
            for row in rows:
                if not isinstance(row, dict):
                    continue
                match_key = row.get('match_key')
                if not match_key:
                    continue
                counts[match_key] = counts.get(match_key, 0) + 1
                if row.get('license_key') == license_key:
                    favorites.append(match_key)
            return {'favorites': favorites, 'counts': counts}
        except Exception as e:
            print(f"[Supabase] get_favorites_bootstrap error: {e}")
            return None

    def get_user_favorites(self, license_key: str) -> list:
        if not self.is_available or not license_key:
            return []
        if not self._ensure_favorites_table():
            return []
        try:
            import urllib.parse
            lk = urllib.parse.quote(license_key, safe='')
            url = f"{self._rest_url('license_favorites')}?license_key=eq.{lk}&select=match_key"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=10)
            if resp.status_code == 200:
                return [r['match_key'] for r in resp.json()]
            return []
        except Exception as e:
            print(f"[Supabase] get_user_favorites error: {e}")
            return []

    def get_favorite_counts(self, match_keys: list) -> Dict:
        if not self.is_available or not match_keys:
            return {}
        if not self._ensure_favorites_table():
            return {}
        try:
            import urllib.parse
            counts = {}
            batch_size = 50
            for i in range(0, len(match_keys), batch_size):
                batch = match_keys[i:i+batch_size]
                keys_quoted = ','.join('"' + k.replace('\\', '\\\\').replace('"', '\\"') + '"' for k in batch)
                encoded_filter = urllib.parse.quote(f'in.({keys_quoted})', safe='')
                url = f"{self._rest_url('license_favorites')}?match_key={encoded_filter}&select=match_key"
                resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
                if resp.status_code == 200:
                    rows = resp.json()
                    for r in rows:
                        mk = r['match_key']
                        counts[mk] = counts.get(mk, 0) + 1
                    if i == 0:
                        print(f"[Supabase] get_favorite_counts: batch0 returned {len(rows)} rows")
                else:
                    print(f"[Supabase] get_favorite_counts batch error: status={resp.status_code}, body={resp.text[:300]}")
            if counts:
                print(f"[Supabase] get_favorite_counts: {len(counts)} matches with favorites")
            return counts
        except Exception as e:
            print(f"[Supabase] get_favorite_counts error: {e}")
            return {}

    def get_all_favorite_counts(self) -> Dict:
        if not self.is_available:
            return {}
        if not self._ensure_favorites_table():
            return {}
        try:
            url = f"{self._rest_url('license_favorites')}?select=match_key"
            resp = self._get_http_client().get(url, headers=self._headers(), timeout=15)
            if resp.status_code == 200:
                rows = resp.json()
                counts = {}
                for r in rows:
                    mk = r['match_key']
                    counts[mk] = counts.get(mk, 0) + 1
                print(f"[Supabase] get_all_favorite_counts: {len(rows)} rows, {len(counts)} unique matches")
                return counts
            else:
                print(f"[Supabase] get_all_favorite_counts error: status={resp.status_code}")
                return {}
        except Exception as e:
            print(f"[Supabase] get_all_favorite_counts error: {e}")
            return {}


class LocalDatabase:
    """Fallback local SQLite database when Supabase is not available"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "moneyway.db")
        self.db_path = db_path
    
    def get_all_matches(self) -> List[Dict[str, Any]]:
        matches = []
        seen = set()
        
        if not os.path.exists(self.db_path):
            return matches
        
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_hist'")
            tables = [row[0] for row in cur.fetchall()]
            
            for table in tables:
                try:
                    cur.execute(f'SELECT DISTINCT League, Home, Away, Date FROM "{table}"')
                    for row in cur.fetchall():
                        key = (row[1], row[2])
                        if key not in seen:
                            seen.add(key)
                            matches.append({
                                'league': row[0],
                                'home_team': row[1],
                                'away_team': row[2],
                                'date': row[3],
                                'display': f"{row[1]} vs {row[2]}"
                            })
                except Exception:
                    continue
            
            conn.close()
        except Exception as e:
            print(f"Error reading local DB: {e}")
        
        return matches
    
    def get_match_history(
        self,
        home: str,
        away: str,
        market_key: str = "moneyway_1x2"
    ) -> List[Dict[str, Any]]:
        history = []
        
        if not os.path.exists(self.db_path):
            return history
        
        table_name = f"{market_key}_hist"
        
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            
            cur.execute(
                f'SELECT * FROM "{table_name}" WHERE Home=? AND Away=? ORDER BY ScrapedAt',
                (home, away)
            )
            
            for row in cur.fetchall():
                history.append(dict(row))
            
            conn.close()
        except Exception as e:
            print(f"Error reading match history: {e}")
        
        return history
    
    def get_all_matches_with_latest(self, market_key: str = "moneyway_1x2") -> List[Dict[str, Any]]:
        """Get all matches with their latest snapshot - single query optimization"""
        matches = []
        
        if not os.path.exists(self.db_path):
            return matches
        
        table_name = f"{market_key}_hist"
        
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            
            cur.execute(f"""
                SELECT * FROM "{table_name}" t1
                WHERE t1.ScrapedAt = (
                    SELECT MAX(t2.ScrapedAt) 
                    FROM "{table_name}" t2 
                    WHERE t2.Home = t1.Home AND t2.Away = t1.Away
                )
                ORDER BY t1.Date DESC
            """)
            
            for row in cur.fetchall():
                d = dict(row)
                matches.append({
                    'home_team': d.get('Home', ''),
                    'away_team': d.get('Away', ''),
                    'league': d.get('League', ''),
                    'date': d.get('Date', ''),
                    'latest': d
                })
            
            conn.close()
        except Exception as e:
            print(f"Error reading matches with latest: {e}")
        
        return matches
    
    def get_available_markets(self) -> List[str]:
        markets = []
        
        if not os.path.exists(self.db_path):
            return markets
        
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_hist'")
            markets = [row[0].replace('_hist', '') for row in cur.fetchall()]
            
            conn.close()
        except Exception:
            pass
        
        return markets


class HybridDatabase:
    """Hybrid database that uses Supabase when available, falls back to SQLite"""
    
    def __init__(self):
        self.supabase = SupabaseClient()
        self.local = LocalDatabase()
    
    @property
    def is_supabase_available(self) -> bool:
        return self.supabase.is_available
    
    def get_all_matches(self) -> List[Dict[str, Any]]:
        if self.supabase.is_available:
            matches = self.supabase.get_all_matches()
            if matches:
                return matches
        return self.local.get_all_matches()
    
    def get_match_history(self, home: str, away: str, market: str, league: str = '') -> List[Dict[str, Any]]:
        if self.supabase.is_available:
            history = self.supabase.get_match_history(home, away, market, league)
            if history:
                return history
        return self.local.get_match_history(home, away, market)
    
    def get_all_matches_with_latest(self, market: str, date_filter: str = None) -> List[Dict[str, Any]]:
        """Get all matches with latest snapshot from Supabase or local"""
        if self.supabase.is_available:
            matches = self.supabase.get_all_matches_with_latest(market, date_filter=date_filter)
            if matches:
                return matches
        return self.local.get_all_matches_with_latest(market)
    
    def get_matches_paginated(self, market: str, limit: int = 20, offset: int = 0, today_only: bool = False) -> Dict[str, Any]:
        """FAST paginated match fetch - delegates to Supabase"""
        if self.supabase.is_available:
            return self.supabase.get_matches_paginated(market, limit=limit, offset=offset, today_only=today_only)
        # Fallback to local (no pagination - just return all)
        matches = self.local.get_all_matches_with_latest(market)
        return {
            'matches': matches[offset:offset + limit],
            'total': len(matches),
            'has_more': offset + limit < len(matches)
        }
    
    def save_scraped_data(self, market: str, rows: List[Dict[str, Any]]) -> int:
        if not self.supabase.is_available:
            return 0
        
        saved = 0
        for row in rows:
            home = row.get('Home', '')
            away = row.get('Away', '')
            league = row.get('League', '')
            date = row.get('Date', '')
            
            if not home or not away:
                continue
            
            match_id = self.supabase.get_or_create_match(home, away, league, date)
            if match_id:
                if self.supabase.save_snapshot(match_id, market, row):
                    saved += 1
        
        return saved
    
    def get_last_data_update(self) -> Optional[str]:
        """Get the most recent data update timestamp from Supabase"""
        if self.supabase.is_available:
            return self.supabase.get_last_data_update()
        return None
    
    def get_opening_odds_batch(self, market: str, match_hashes: List[str]) -> Dict[str, Dict]:
        """Get true opening odds from first history record - delegates to Supabase"""
        if self.supabase.is_available:
            return self.supabase.get_opening_odds_batch(market, match_hashes)
        return {}

    def get_24h_odds_batch(self, market: str, match_hashes: List[str]) -> Dict[str, Dict]:
        """Get 24h ago odds - delegates to Supabase"""
        if self.supabase.is_available:
            return self.supabase.get_24h_odds_batch(market, match_hashes)
        return {}

    def upload_to_storage(self, bucket: str, file_path: str, file_data: bytes, content_type: str = 'image/png') -> Optional[str]:
        if self.supabase.is_available:
            return self.supabase.upload_to_storage(bucket, file_path, file_data, content_type)
        return None

    def get_analyses(self, category: str = None) -> List[Dict]:
        if self.supabase.is_available:
            return self.supabase.get_analyses(category)
        return []

    def create_analysis(self, title: str, content: str, image_url: str = None, category: str = 'analysis', match_id_hash: str = None, odds: str = None, confidence: float = None, analyst_id: int = None, preference: str = None) -> Optional[Dict]:
        if self.supabase.is_available:
            return self.supabase.create_analysis(title, content, image_url, category, match_id_hash, odds, confidence, analyst_id, preference)
        return None

    def update_analysis(self, analysis_id: int, title: str, content: str, image_url: str = None, match_id_hash: str = None, odds: str = None, confidence: float = None, analyst_id: int = None, preference: str = None) -> bool:
        if self.supabase.is_available:
            return self.supabase.update_analysis(analysis_id, title, content, image_url, match_id_hash, odds, confidence, analyst_id, preference)
        return False

    def delete_analysis(self, analysis_id: int) -> bool:
        if self.supabase.is_available:
            return self.supabase.delete_analysis(analysis_id)
        return False

    def get_analysts(self, active_only: bool = False) -> List[Dict]:
        if self.supabase.is_available:
            return self.supabase.get_analysts(active_only)
        return []

    def create_analyst(self, name: str, avatar_url: str = None, bio: str = None) -> Optional[Dict]:
        if self.supabase.is_available:
            return self.supabase.create_analyst(name, avatar_url, bio)
        return None

    def update_analyst(self, analyst_id: int, data: Dict) -> bool:
        if self.supabase.is_available:
            return self.supabase.update_analyst(analyst_id, data)
        return False

    def delete_analyst(self, analyst_id: int) -> bool:
        if self.supabase.is_available:
            return self.supabase.delete_analyst(analyst_id)
        return False

    def get_analyst_stats(self) -> Dict[int, Dict]:
        if self.supabase.is_available:
            return self.supabase.get_analyst_stats()
        return {}

    def update_analysis_result(self, analysis_id: int, result: str, result_note: str = None) -> bool:
        if self.supabase.is_available:
            return self.supabase.update_analysis_result(analysis_id, result, result_note)
        return False

    def ensure_analyses_table(self):
        if self.supabase.is_available:
            self.supabase.ensure_analyses_table()

    def toggle_favorite(self, license_key: str, match_key: str) -> Dict:
        if self.supabase.is_available:
            return self.supabase.toggle_favorite(license_key, match_key)
        return {'favorited': False, 'total_count': 0}

    def get_favorites_bootstrap(self, license_key: str) -> Optional[Dict[str, Any]]:
        if self.supabase.is_available:
            return self.supabase.get_favorites_bootstrap(license_key)
        return None

    def get_user_favorites(self, license_key: str) -> list:
        if self.supabase.is_available:
            return self.supabase.get_user_favorites(license_key)
        return []

    def get_favorite_counts(self, match_keys: list) -> Dict:
        if self.supabase.is_available:
            return self.supabase.get_favorite_counts(match_keys)
        return {}

    def get_all_favorite_counts(self) -> Dict:
        if self.supabase.is_available:
            return self.supabase.get_all_favorite_counts()
        return {}


_database = None


def get_database() -> HybridDatabase:
    global _database
    if _database is None:
        _database = HybridDatabase()
    return _database


def get_supabase_client():
    return get_database().supabase if get_database().is_supabase_available else None


_alarm_last_good = {}

def fetch_alarms_from_supabase(table_name: str, order_by: str = 'created_at', limit: int = 500) -> Optional[List[Dict[str, Any]]]:
    """Fetch alarms from a Supabase alarm table
    Returns:
        - List (empty or with data) on success
        - None on error (Supabase unavailable, network error, etc.)
    """
    global _alarm_last_good
    client = get_supabase_client()
    if not client or not client.is_available:
        return _alarm_last_good.get(table_name)
    
    try:
        url = f"{client._rest_url(table_name)}?select=*&order={order_by}.desc&limit={limit}"
        resp = client._get_http_client().get(url, headers=client._headers(), timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if len(data) > 0:
                _alarm_last_good[table_name] = data
                return data
            else:
                cached = _alarm_last_good.get(table_name)
                if cached and len(cached) > 0:
                    import time
                    time.sleep(0.5)
                    resp2 = client._get_http_client().get(url, headers=client._headers(), timeout=15)
                    if resp2.status_code == 200:
                        data2 = resp2.json()
                        if len(data2) > 0:
                            _alarm_last_good[table_name] = data2
                            return data2
                    print(f"[Supabase] WARNING: {table_name} returned 0 rows (retry also empty), serving last known {len(cached)} alarms")
                    return cached
                return data
        else:
            print(f"[Supabase] Error fetching {table_name}: {resp.status_code} - {resp.text[:200]}")
            return _alarm_last_good.get(table_name)
    except Exception as e:
        print(f"[Supabase] Error fetching {table_name}: {e}")
        return _alarm_last_good.get(table_name)


def get_sharp_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get Sharp alarms from Supabase"""
    return fetch_alarms_from_supabase('sharp_alarms')


def get_insider_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get Insider alarms from Supabase"""
    return fetch_alarms_from_supabase('insider_alarms')


def get_bigmoney_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get BigMoney alarms from Supabase"""
    return fetch_alarms_from_supabase('bigmoney_alarms')


def get_volumeshock_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get VolumeShock alarms from Supabase"""
    return fetch_alarms_from_supabase('volumeshock_alarms')


def get_dropping_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get Dropping alarms from Supabase"""
    return fetch_alarms_from_supabase('dropping_alarms')


def get_volumeleader_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get VolumeLeader alarms from Supabase"""
    return fetch_alarms_from_supabase('volume_leader_alarms')


def get_mim_alarms_from_supabase() -> List[Dict[str, Any]]:
    """Get MIM (Market Impact Money) alarms from Supabase"""
    return fetch_alarms_from_supabase('mim_alarms')


def delete_alarms_from_supabase(table_name: str) -> bool:
    """Delete all alarms from a Supabase alarm table"""
    client = get_supabase_client()
    if not client or not client.is_available:
        return False
    
    try:
        url = f"{client._rest_url(table_name)}?id=gt.0"
        resp = httpx.delete(url, headers=client._headers(), timeout=15)
        return resp.status_code in [200, 204]
    except Exception as e:
        print(f"[Supabase] Error deleting from {table_name}: {e}")
        return False


def write_alarms_to_supabase(table_name: str, alarms: List[Dict[str, Any]], clear_first: bool = False, on_conflict: str = None) -> bool:
    """Write alarms to a Supabase alarm table using UPSERT
    
    Args:
        table_name: Name of the alarm table (e.g., 'insider_alarms')
        alarms: List of alarm dictionaries to write
        clear_first: If True, delete existing alarms before inserting new ones
        on_conflict: Comma-separated column names for upsert (e.g., 'home,away,market,selection')
    
    Returns:
        True if successful, False otherwise
    """
    client = get_supabase_client()
    if not client or not client.is_available:
        print(f"[Supabase] Cannot write to {table_name}: client not available")
        return False
    
    try:
        # Try to clear existing alarms if requested (ignore errors due to RLS)
        if clear_first:
            delete_alarms_from_supabase(table_name)
        
        if not alarms:
            print(f"[Supabase] No alarms to write to {table_name}")
            return True
        
        # Prepare alarms for insert (remove 'id' field if exists, Supabase auto-generates)
        clean_alarms = []
        for alarm in alarms:
            clean_alarm = {k: v for k, v in alarm.items() if k != 'id'}
            clean_alarms.append(clean_alarm)
        
        # Deduplicate alarms by on_conflict keys (keep last occurrence)
        if on_conflict:
            conflict_keys = [k.strip() for k in on_conflict.split(',')]
            seen = {}
            for alarm in clean_alarms:
                key = tuple(alarm.get(k, '') for k in conflict_keys)
                seen[key] = alarm  # Last one wins
            clean_alarms = list(seen.values())
            print(f"[Supabase] Deduplicated to {len(clean_alarms)} unique alarms for {table_name}")
        
        # UPSERT in batches of 100 (on conflict = update)
        batch_size = 100
        for i in range(0, len(clean_alarms), batch_size):
            batch = clean_alarms[i:i + batch_size]
            
            # Build URL with on_conflict parameter for upsert
            base_url = client._rest_url(table_name)
            if on_conflict:
                url = f"{base_url}?on_conflict={on_conflict}"
            else:
                url = base_url
            
            headers = client._headers()
            headers['Prefer'] = 'resolution=merge-duplicates,return=minimal'
            
            resp = client._get_http_client().post(url, headers=headers, json=batch, timeout=30)
            if resp.status_code not in [200, 201]:
                print(f"[Supabase] Error writing batch to {table_name}: {resp.status_code} - {resp.text[:200]}")
                return False
        
        print(f"[Supabase] Wrote {len(clean_alarms)} alarms to {table_name}")
        return True
        
    except Exception as e:
        print(f"[Supabase] Error writing to {table_name}: {e}")
        return False


def write_insider_alarms_to_supabase(alarms: List[Dict[str, Any]]) -> bool:
    """Write Insider alarms to Supabase - ADMIN.EXE ALANLARI"""
    import json as json_module
    mapped_alarms = []
    for alarm in alarms:
        snapshot_data = alarm.get('surrounding_snapshots') or []
        if isinstance(snapshot_data, str):
            try:
                snapshot_data = json_module.loads(snapshot_data)
            except:
                snapshot_data = []
        
        mapped = {
            'match_id': alarm.get('match_id', ''),
            'match_id_hash': alarm.get('match_id_hash', ''),
            'home': alarm.get('home', ''),
            'away': alarm.get('away', ''),
            'league': alarm.get('league', ''),
            'market': alarm.get('market', ''),
            'selection': alarm.get('selection', ''),
            'odds_drop_pct': alarm.get('odds_drop_pct', 0),
            'max_odds_drop': alarm.get('max_odds_drop', 0),
            'incoming_money': alarm.get('incoming_money', 0),
            'volume_shock': alarm.get('volume_shock', 0),
            'opening_odds': alarm.get('opening_odds'),
            'current_odds': alarm.get('current_odds'),
            'drop_moment_index': alarm.get('drop_moment_index'),
            'drop_moment': alarm.get('drop_moment', ''),
            'surrounding_snapshots': snapshot_data,
            'snapshot_count': alarm.get('snapshot_count', 0),
            'match_date': alarm.get('match_date', ''),
            'trigger_at': alarm.get('trigger_at', ''),
            'created_at': alarm.get('created_at', ''),
            'alarm_type': alarm.get('alarm_type', 'insider')
        }
        mapped_alarms.append(mapped)
    return write_alarms_to_supabase('insider_alarms', mapped_alarms, on_conflict='home,away,market,selection')


def write_sharp_alarms_to_supabase(alarms: List[Dict[str, Any]]) -> bool:
    """Write Sharp alarms to Supabase - ADMIN.EXE ALANLARI"""
    import json as json_module
    mapped_alarms = []
    for alarm in alarms:
        weights_data = alarm.get('weights')
        if isinstance(weights_data, dict):
            weights_data = json_module.dumps(weights_data)
        
        mapped = {
            'match_id': alarm.get('match_id', ''),
            'match_id_hash': alarm.get('match_id_hash', ''),
            'home': alarm.get('home', ''),
            'away': alarm.get('away', ''),
            'league': alarm.get('league', ''),
            'market': alarm.get('market', ''),
            'selection': alarm.get('selection', ''),
            'sharp_score': alarm.get('sharp_score', 0),
            'odds_drop_pct': alarm.get('odds_drop_pct', 0),
            'volume_shock_multiplier': alarm.get('volume_shock_multiplier', 0),
            'share_change': alarm.get('share_change', 0),
            'weights': weights_data,
            'volume_contrib': alarm.get('volume_contrib', 0),
            'odds_contrib': alarm.get('odds_contrib', 0),
            'share_contrib': alarm.get('share_contrib', 0),
            'incoming_money': alarm.get('incoming_money', 0),
            'opening_odds': alarm.get('opening_odds'),
            'previous_odds': alarm.get('previous_odds'),
            'current_odds': alarm.get('current_odds'),
            'previous_share': alarm.get('previous_share'),
            'current_share': alarm.get('current_share'),
            'match_date': alarm.get('match_date', ''),
            'trigger_at': alarm.get('trigger_at', ''),
            'created_at': alarm.get('created_at', ''),
            'alarm_type': alarm.get('alarm_type', 'sharp')
        }
        mapped_alarms.append(mapped)
    return write_alarms_to_supabase('sharp_alarms', mapped_alarms, on_conflict='home,away,market,selection')


def write_volumeleader_alarms_to_supabase(alarms: List[Dict[str, Any]]) -> bool:
    """Write VolumeLeader alarms to Supabase - ADMIN.EXE ALANLARI"""
    mapped_alarms = []
    for alarm in alarms:
        mapped = {
            'match_id': alarm.get('match_id', ''),
            'match_id_hash': alarm.get('match_id_hash', ''),
            'home': alarm.get('home', ''),
            'away': alarm.get('away', ''),
            'league': alarm.get('league', ''),
            'market': alarm.get('market', ''),
            'old_leader': alarm.get('old_leader', ''),
            'old_leader_share': alarm.get('old_leader_share', 0),
            'new_leader': alarm.get('new_leader', ''),
            'new_leader_share': alarm.get('new_leader_share', 0),
            'total_volume': alarm.get('total_volume', 0),
            'match_date': alarm.get('match_date', ''),
            'trigger_at': alarm.get('trigger_at', ''),
            'created_at': alarm.get('created_at', ''),
            'alarm_type': alarm.get('alarm_type', 'volumeleader')
        }
        mapped_alarms.append(mapped)
    return write_alarms_to_supabase('volume_leader_alarms', mapped_alarms, on_conflict='home,away,market,old_leader,new_leader')


def write_bigmoney_alarms_to_supabase(alarms: List[Dict[str, Any]]) -> bool:
    """Write BigMoney alarms to Supabase - alarm_history merge destekli
    
    Mevcut Supabase'deki alarm_history ile yeni hesaplanan alarm_history'yi birleştirir.
    Böylece Admin Panel veya hesaplama yeniden başlatıldığında eski tetiklenme kayıtları korunur.
    """
    import json as json_module
    
    client = get_supabase_client()
    if not client or not client.is_available:
        return False
    
    existing_map = {}
    existing_ids_map = {}
    try:
        existing = fetch_alarms_from_supabase('bigmoney_alarms', limit=1000)
        if existing:
            for ex in existing:
                key = f"{ex.get('home','')}|{ex.get('away','')}|{ex.get('market','')}|{ex.get('selection','')}"
                hist = ex.get('alarm_history', [])
                if isinstance(hist, str):
                    try: hist = json_module.loads(hist)
                    except: hist = []
                if key not in existing_map:
                    existing_map[key] = hist
                    existing_ids_map[key] = [ex.get('id')]
                else:
                    existing_map[key].extend(hist)
                    existing_ids_map[key].append(ex.get('id'))
    except Exception as e:
        print(f"[BigMoney] Error reading existing alarms for merge: {e}")
    
    grouped = {}
    for alarm in alarms:
        key = f"{alarm.get('home','')}|{alarm.get('away','')}|{alarm.get('market','')}|{alarm.get('selection','')}"
        if key not in grouped:
            grouped[key] = alarm.copy()
            new_hist = alarm.get('alarm_history', [])
            if isinstance(new_hist, str):
                try: new_hist = json_module.loads(new_hist)
                except: new_hist = []
            grouped[key]['_new_history'] = list(new_hist)
        else:
            new_hist = alarm.get('alarm_history', [])
            if isinstance(new_hist, str):
                try: new_hist = json_module.loads(new_hist)
                except: new_hist = []
            grouped[key]['_new_history'].extend(new_hist)
    
    def _to_utc_ms(ts_str):
        if not ts_str:
            return ts_str
        try:
            from datetime import datetime as dt_cls
            return str(int(dt_cls.fromisoformat(ts_str).timestamp() * 1000))
        except:
            return ts_str
    
    mapped_alarms = []
    affected_keys = set()
    
    for key, alarm in grouped.items():
        new_history = alarm.pop('_new_history', [])
        existing_history = existing_map.get(key, [])
        affected_keys.add(key)
        
        all_history = existing_history + new_history
        
        seen = set()
        merged = []
        for h in all_history:
            trigger = h.get('trigger_at', '')
            money = round(float(h.get('incoming_money', 0)))
            utc_key = _to_utc_ms(trigger)
            dedup_key = f"{utc_key}|{money}"
            if dedup_key not in seen:
                seen.add(dedup_key)
                merged.append(h)
        
        try:
            from datetime import datetime as dt_cls
            merged.sort(key=lambda h: dt_cls.fromisoformat(h.get('trigger_at', '1970-01-01T00:00:00+00:00')).timestamp())
        except:
            merged.sort(key=lambda h: h.get('trigger_at', ''))
        
        latest = merged[-1] if merged else {}
        latest_money = latest.get('incoming_money', alarm.get('incoming_money', 0))
        latest_trigger = latest.get('trigger_at', alarm.get('trigger_at', ''))
        latest_total = latest.get('selection_total', alarm.get('selection_total', 0))
        
        any_huge = any(h.get('is_huge', False) for h in merged)
        
        mapped = {
            'match_id': alarm.get('match_id', ''),
            'match_id_hash': alarm.get('match_id_hash', ''),
            'home': alarm.get('home', ''),
            'away': alarm.get('away', ''),
            'league': alarm.get('league', ''),
            'market': alarm.get('market', ''),
            'selection': alarm.get('selection', ''),
            'incoming_money': latest_money,
            'total_selection': latest_total,
            'selection_total': latest_total,
            'is_huge': any_huge or alarm.get('is_huge', False),
            'huge_total': alarm.get('huge_total', 0),
            'alarm_type': alarm.get('alarm_type', 'BIG MONEY'),
            'match_date': alarm.get('match_date', ''),
            'trigger_at': latest_trigger,
            'created_at': alarm.get('created_at', ''),
            'alarm_history': json_module.dumps(merged, ensure_ascii=False)
        }
        mapped_alarms.append(mapped)
    
    insert_ok = write_alarms_to_supabase('bigmoney_alarms', mapped_alarms)
    
    if insert_ok:
        try:
            ids_to_delete = []
            for key in affected_keys:
                if key in existing_ids_map:
                    ids_to_delete.extend(existing_ids_map[key])
            
            if ids_to_delete:
                id_filter = ','.join([str(i) for i in ids_to_delete if i])
                if id_filter:
                    url = f"{client._rest_url('bigmoney_alarms')}?id=in.({id_filter})"
                    httpx.delete(url, headers=client._headers(), timeout=15)
                    print(f"[BigMoney] Deleted {len(ids_to_delete)} old rows after successful merge insert")
        except Exception as e:
            print(f"[BigMoney] Error deleting old rows (data safe, may have duplicates): {e}")
    
    return insert_ok




def write_volumeshock_alarms_to_supabase(alarms: List[Dict[str, Any]]) -> bool:
    """Write VolumeShock alarms to Supabase - ADMIN.EXE ALANLARI"""
    mapped_alarms = []
    for alarm in alarms:
        mapped = {
            'match_id': alarm.get('match_id', ''),
            'match_id_hash': alarm.get('match_id_hash', ''),
            'home': alarm.get('home', ''),
            'away': alarm.get('away', ''),
            'league': alarm.get('league', ''),
            'market': alarm.get('market', ''),
            'selection': alarm.get('selection', ''),
            'volume_shock': alarm.get('volume_shock', 0),
            'volume_shock_multiplier': alarm.get('volume_shock_multiplier', 0),
            'incoming_money': alarm.get('incoming_money', 0),
            'avg_previous': alarm.get('avg_previous', 0),
            'match_date': alarm.get('match_date', ''),
            'trigger_at': alarm.get('trigger_at', ''),
            'created_at': alarm.get('created_at', ''),
            'alarm_type': alarm.get('alarm_type', 'volumeshock')
        }
        mapped_alarms.append(mapped)
    return write_alarms_to_supabase('volumeshock_alarms', mapped_alarms, on_conflict='home,away,market,selection')
