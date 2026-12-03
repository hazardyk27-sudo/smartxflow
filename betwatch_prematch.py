"""
betwatch_prematch.py — Betwatch API v1 prematch scraper (server-side, Replit)
Betwatch /football/prematch endpoint'inden veri çeker, 6 tabloya yazar.
Markets: Match Odds (1X2), Over/Under 2.5 Goals (OU25), Both teams to Score? (BTTS)
"""

import os
import sys
import math
import re
import requests
from datetime import datetime, timezone

_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_ROOT, "desktop", "scraper_standalone"))
sys.path.insert(0, os.path.join(_ROOT, "scraper_standalone"))

from core.current_table_sync import sync_current_table
from core.prematch_atomic_lease import assert_prematch_write_lease
from core.fixture_identity_v2 import extract_betwatch_identity
from core.fixture_uid_authoritative_writer import (
    write_provider_authoritative_fixture_batch, isolate_ambiguous_provider_events,
)
from core.fixture_uid_dual_write import attach_fixture_uids_to_snapshots
from core.fixture_uid_snapshot_authoritative import attach_provider_fixture_uids_to_snapshots
from core.hash_utils import make_match_id_hash
from core.moneyway_ingest_quality import summarize_ingest_quality
from core.moneyway_quote_fidelity import observed_snapshot_quote
from core.early_provider_coverage import summarize_early_provider_coverage
from standalone_scraper import SupabaseWriter, get_turkey_now
from betwatch_client import (
    fetch_prematch,
    normalize_kickoff,
    map_market,
)

try:
    import certifi
    SSL_VERIFY = certifi.where()
except Exception:
    SSL_VERIFY = True


_UID_FIRST_TRUE = {"1", "true", "yes", "on"}

# A recognized market can still arrive without any usable odds or money data.
# Do not persist those placeholder rows into history tables.
_MARKET_OBSERVATION_FIELDS = {
    "1X2": ("odds1", "oddsx", "odds2", "pct1", "pctx", "pct2", "amt1", "amtx", "amt2", "volume"),
    "OU25": ("over", "under", "pctover", "pctunder", "amtover", "amtunder", "volume"),
    "BTTS": ("yes", "no", "pctyes", "pctno", "amtyes", "amtno", "volume"),
}

def _has_market_observation(row: dict, market_key: str) -> bool:
    """Return true only when the row contains at least one non-empty market value."""
    for field in _MARKET_OBSERVATION_FIELDS.get(market_key, ()):
        value = row.get(field)
        if value is None:
            continue
        text = str(value).strip().casefold()
        if text not in ("", "-", "—", "–", "null", "none", "n/a", "na"):
            return True
    return False



def log(msg: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[BW-Pre {ts}] {msg}", flush=True)


def _uid_authoritative_write_enabled() -> bool:
    return str(os.environ.get("SMARTXFLOW_FIXTURE_UID_AUTHORITATIVE_WRITE") or "").strip().lower() in _UID_FIRST_TRUE


# ── Utility helpers ───────────────────────────────────────────────────────────

def _coef(v) -> str:
    try:
        f = float(v)
        return f"{f:g}" if f > 0 else ""
    except Exception:
        return ""


def _vol_amt(v) -> str:
    try:
        f = float(v)
        if f <= 0:
            return ""
        return f"£ {int(f)}" if f == int(f) else f"£ {f:g}"
    except Exception:
        return ""


def _moneyway_runner_volume(runner: dict) -> float | None:
    raw = runner.get("volume") if isinstance(runner, dict) else None
    if raw in (None, ""):
        return None
    try:
        value = float(raw)
        return value if math.isfinite(value) and value >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _moneyway_volumes(runners_by_sel: dict, selections: tuple[str, ...]):
    values = {
        selection: _moneyway_runner_volume(runners_by_sel.get(selection, {}))
        for selection in selections
    }
    total = sum(values.values()) if all(value is not None for value in values.values()) else None
    return values, total


def _moneyway_amount(value: float | None) -> str:
    if value is None or not math.isfinite(value) or value < 0:
        return ""
    return f"£ {int(value)}" if value == int(value) else f"£ {value:g}"


def _moneyway_share(value: float | None, total: float | None) -> str:
    if value is None or total is None or not math.isfinite(total) or total < 0:
        return ""
    if total == 0:
        return "0.0%" if value == 0 else ""
    return f"{(value / total * 100):.1f}%"


def _vol_pct(v: float, total: float) -> str:
    try:
        if total <= 0 or v <= 0:
            return ""
        return f"{(v / total * 100):.1f}%"
    except Exception:
        return ""


def _trend(cur, prev) -> str:
    try:
        c = float(cur) if cur not in (None, "", 0) else 0.0
        p = float(prev) if prev not in (None, "", 0) else 0.0
        if c <= 0 or p <= 0 or abs(c - p) < 0.001:
            return ""
        return "up" if c > p else "down"
    except Exception:
        return ""


def _parse_volume(vol_str: str) -> float:
    if not vol_str:
        return 0.0
    s = str(vol_str).replace("£", "").replace(",", "").strip()
    mult = 1.0
    if s.upper().endswith("M"):
        mult = 1_000_000
        s = s[:-1]
    elif s.upper().endswith("K"):
        mult = 1_000
        s = s[:-1]
    try:
        return float(s.strip()) * mult
    except Exception:
        return 0.0


def _parse_pct(pct_str: str) -> float:
    if not pct_str:
        return 0.0
    try:
        return float(str(pct_str).replace("%", "").strip())
    except Exception:
        return 0.0


def _attach_snapshot_fixture_uids(writer: SupabaseWriter, snapshots: list, logger=None) -> None:
    """Best-effort UID enrichment for the legacy fixture-writer path."""
    if not snapshots:
        return
    try:
        stats = attach_fixture_uids_to_snapshots(
            writer,
            "moneyway_snapshots",
            snapshots,
            request_get=requests.get,
        )
        writer.last_fixture_uid_snapshot_stats = stats
        if stats.get("error"):
            if logger:
                logger(
                    f"[FixtureUID] WARN — moneyway_snapshots: {stats['error']}; "
                    "legacy snapshot write devam ediyor"
                )
            return
        if stats.get("conflicting_existing_uid") and logger:
            logger(
                "[FixtureUID] WARN — moneyway_snapshots: "
                f"conflicting_existing_uid={stats['conflicting_existing_uid']}; "
                "mevcut UID korunuyor"
            )
        if logger:
            logger(
                f"[FixtureUID] moneyway_snapshots: tagged={stats.get('tagged_rows', 0)} "
                f"unresolved={stats.get('unresolved_rows', 0)} "
                f"cache_hits={stats.get('cache_hits', 0)}"
            )
    except Exception as exc:
        if logger:
            logger(
                f"[FixtureUID] WARN — moneyway_snapshots dual-write atlandı: "
                f"{str(exc)[:200]}"
            )


# ── Previous odds reader (for dropping trend) ─────────────────────────────────

def _read_prev_dropping(writer: SupabaseWriter, table: str, fields: list) -> dict:
    """Current DB values → dict keyed by (home, away, league, date) for prev-odds comparison."""
    sel = "home,away,league,date," + ",".join(fields)
    try:
        r = requests.get(
            f"{writer._rest_url(table)}?select={sel}",
            headers=writer._headers(),
            timeout=30,
            verify=SSL_VERIFY,
        )
        if r.status_code == 200:
            result = {}
            for row in r.json():
                key = (
                    row.get("home", ""),
                    row.get("away", ""),
                    row.get("league", ""),
                    row.get("date", ""),
                )
                result[key] = {f: row.get(f, "") for f in fields}
            return result
    except Exception as e:
        log(f"  [WARN] {table} prev-odds okunamadı: {e}")
    return {}


# ── Row builders ──────────────────────────────────────────────────────────────

def _build_mw_1x2(home, away, league, date, runners_by_sel) -> dict:
    r1 = runners_by_sel.get("1", {})
    rx = runners_by_sel.get("X", {})
    r2 = runners_by_sel.get("2", {})
    values, total = _moneyway_volumes(runners_by_sel, ("1", "X", "2"))
    v1, vx, v2 = values["1"], values["X"], values["2"]
    return {
        "league": league, "date": date, "home": home, "away": away,
        "odds1": _coef(r1.get("odd")), "oddsx": _coef(rx.get("odd")), "odds2": _coef(r2.get("odd")),
        "pct1": _moneyway_share(v1, total), "amt1": _moneyway_amount(v1),
        "pctx": _moneyway_share(vx, total), "amtx": _moneyway_amount(vx),
        "pct2": _moneyway_share(v2, total), "amt2": _moneyway_amount(v2),
        "volume": _moneyway_amount(total),
    }


def _build_mw_ou25(home, away, league, date, runners_by_sel) -> dict:
    ro = runners_by_sel.get("O", {})
    ru = runners_by_sel.get("U", {})
    values, total = _moneyway_volumes(runners_by_sel, ("O", "U"))
    vo, vu = values["O"], values["U"]
    return {
        "league": league, "date": date, "home": home, "away": away,
        "over": _coef(ro.get("odd")), "under": _coef(ru.get("odd")), "line": "2.5",
        "pctover": _moneyway_share(vo, total), "amtover": _moneyway_amount(vo),
        "pctunder": _moneyway_share(vu, total), "amtunder": _moneyway_amount(vu),
        "volume": _moneyway_amount(total),
    }


def _build_mw_btts(home, away, league, date, runners_by_sel) -> dict:
    ry = runners_by_sel.get("Y", {})
    rn = runners_by_sel.get("N", {})
    values, total = _moneyway_volumes(runners_by_sel, ("Y", "N"))
    vy, vn = values["Y"], values["N"]
    return {
        "league": league, "date": date, "home": home, "away": away,
        "yes": _coef(ry.get("odd")), "no": _coef(rn.get("odd")),
        "pctyes": _moneyway_share(vy, total), "amtyes": _moneyway_amount(vy),
        "pctno": _moneyway_share(vn, total), "amtno": _moneyway_amount(vn),
        "volume": _moneyway_amount(total),
    }


def _build_do_1x2(home, away, league, date, runners_by_sel, prev: dict) -> dict:
    r1 = runners_by_sel.get("1", {})
    rx = runners_by_sel.get("X", {})
    r2 = runners_by_sel.get("2", {})
    v1 = float(r1.get("volume") or 0)
    vx = float(rx.get("volume") or 0)
    v2 = float(r2.get("volume") or 0)
    total = v1 + vx + v2
    c1, cx, c2 = _coef(r1.get("odd")), _coef(rx.get("odd")), _coef(r2.get("odd"))
    p1 = prev.get("odds1", "")
    px = prev.get("oddsx", "")
    p2 = prev.get("odds2", "")
    return {
        "league": league, "date": date, "home": home, "away": away,
        "odds1": c1, "odds1_prev": p1,
        "oddsx": cx, "oddsx_prev": px,
        "odds2": c2, "odds2_prev": p2,
        "trend1": _trend(c1, p1), "trendx": _trend(cx, px), "trend2": _trend(c2, p2),
        "volume": _vol_amt(total),
    }


def _build_do_ou25(home, away, league, date, runners_by_sel, prev: dict) -> dict:
    ro = runners_by_sel.get("O", {})
    ru = runners_by_sel.get("U", {})
    vo = float(ro.get("volume") or 0)
    vu = float(ru.get("volume") or 0)
    total = vo + vu
    co, cu = _coef(ro.get("odd")), _coef(ru.get("odd"))
    po = prev.get("over", "")
    pu = prev.get("under", "")
    return {
        "league": league, "date": date, "home": home, "away": away,
        "over": co, "over_prev": po,
        "under": cu, "under_prev": pu,
        "line": "2.5",
        "trendover": _trend(co, po), "trendunder": _trend(cu, pu),
        "pctover": _vol_pct(vo, total), "amtover": _vol_amt(vo),
        "pctunder": _vol_pct(vu, total), "amtunder": _vol_amt(vu),
        "volume": _vol_amt(total),
    }


def _build_do_btts(home, away, league, date, runners_by_sel, prev: dict) -> dict:
    ry = runners_by_sel.get("Y", {})
    rn = runners_by_sel.get("N", {})
    vy = float(ry.get("volume") or 0)
    vn = float(rn.get("volume") or 0)
    total = vy + vn
    cy, cn = _coef(ry.get("odd")), _coef(rn.get("odd"))
    py_ = prev.get("oddsyes", "")
    pn = prev.get("oddsno", "")
    return {
        "league": league, "date": date, "home": home, "away": away,
        "oddsyes": cy, "oddsyes_prev": py_,
        "oddsno": cn, "oddsno_prev": pn,
        "trendyes": _trend(cy, py_), "trendno": _trend(cn, pn),
        "pctyes": _vol_pct(vy, total), "amtyes": _vol_amt(vy),
        "pctno": _vol_pct(vn, total), "amtno": _vol_amt(vn),
        "volume": _vol_amt(total),
    }


# ── Main scrape function ──────────────────────────────────────────────────────

def sanitize_prematch_payload(matches):
    """Reject malformed events without losing the other fixtures in the feed."""
    clean, rejected, bad_ids = [], 0, set()
    for match in matches:
        identity = extract_betwatch_identity(match)
        event_id = str(identity.event_id) if identity else ""
        try:
            if not isinstance(match, dict) or not identity:
                raise ValueError("missing identity")
            teams = match.get("teams")
            if not isinstance(teams, dict):
                raise ValueError("invalid teams")
            for value in (teams.get("v1"), teams.get("v2"), match.get("league")):
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("invalid identity fields")
            if not isinstance(match.get("match_id"), (str, int)) or isinstance(match.get("match_id"), bool):
                raise ValueError("invalid event id")
            ko = datetime.fromisoformat(match.get("kickoff").replace("Z", "+00:00"))
            if ko.tzinfo is None:
                raise ValueError("naive kickoff")
            markets = match.get("markets")
            if markets is None:
                markets = []
            if not isinstance(markets, list):
                raise ValueError("invalid market list")
            for market in markets:
                if not isinstance(market, dict) or not isinstance(market.get("name"), str):
                    raise ValueError("invalid market")
                runners = market.get("runners")
                if runners is None:
                    runners = []
                if not isinstance(runners, list) or any(
                    not isinstance(r, dict) or (r.get("name") is not None and not isinstance(r.get("name"), str))
                    for r in runners
                ):
                    raise ValueError("invalid runners")
                for r in runners:
                    for field in ("odd", "volume"):
                        v = r.get(field)
                        if v is not None and v != "":
                            try:
                                n = float(v)
                                if not math.isfinite(n) or n < 0:
                                    raise ValueError("invalid quote")
                            except (ValueError, TypeError, OverflowError):
                                # Reject rather than invent a numeric price/volume.
                                raise ValueError("invalid quote")
        except (ValueError, TypeError, AttributeError, OverflowError):
            rejected += 1
            if event_id:
                bad_ids.add(event_id)
            continue
        clean.append(match)
    unique = {}
    for m in clean:
        eid = str(extract_betwatch_identity(m).event_id)
        if eid in unique and unique[eid] != m:
            bad_ids.add(eid)
        else:
            unique.setdefault(eid, m)
    safe = [m for eid, m in unique.items() if eid not in bad_ids]
    return safe, rejected + len(clean) - len(safe), sorted(bad_ids)


def run_scrape_betwatch(writer: SupabaseWriter, logger_callback=None) -> int:
    """
    Betwatch API v1 prematch → Supabase.
    Döndürür: toplam yazılan satır sayısı (0 = hata veya boş veri).
    Exact fixture/snapshot counters are exposed on writer.last_scrape_stats.

    ``SMARTXFLOW_FIXTURE_UID_AUTHORITATIVE_WRITE=true`` switches fixture creation
    to the provider-authoritative Identity V2 RPC. That mode never falls back to
    legacy hash-authoritative fixture writes when UID identity cannot be proven.
    """
    _log = logger_callback if logger_callback else log
    uid_first = _uid_authoritative_write_enabled()
    identity_mode = "uid_authoritative" if uid_first else "legacy_hash"
    writer.last_write_errors = []
    writer.last_scrape_stats = {
        "match_count": 0,
        "snapshot_count": 0,
        "row_count": 0,
        "scraped_at_utc": None,
        "write_errors": 0,
        "fixture_identity_mode": identity_mode,
    }

    _log(f"[BW-Pre] Scrape başlıyor — Betwatch API v1 /football/prematch identity={identity_mode}")

    scraped_at = get_turkey_now()
    scraped_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")

    # 1. Fetch
    try:
        matches = fetch_prematch(timeout=40)
    except Exception as e:
        _log(f"[BW-Pre] HATA — Betwatch API: {e}")
        return 0

    if not matches:
        _log("[BW-Pre] HATA — Betwatch API boş liste döndürdü")
        return 0

    _log(f"[BW-Pre] {len(matches)} maç alındı")
    malformed_count = 0
    malformed_ids = []
    if uid_first:
        matches, malformed_count, malformed_ids = sanitize_prematch_payload(matches)
        if malformed_count:
            _log(f"[BW-Pre] MALFORMED QUARANTINE — rows={malformed_count} events={','.join(malformed_ids)}")
        if not matches:
            writer.last_write_errors.append("prematch_no_valid_payload_rows")
            writer.last_scrape_stats.update(write_errors=1, malformed_rows=malformed_count)
            return 0

    # The provider may list the fixture 4+ days ahead but omit every
    # runner's price/money. Persist a truthful KPI in this successful scrape
    # context; never infer historic T-72 quotes from later timestamps.
    early_source = summarize_early_provider_coverage(
        matches, now=datetime.now(timezone.utc), map_market=map_market)
    for cohort in ("T72_96","T60_72","T40_60","T24_40","T0_24","T96_PLUS"):
        available = early_source[cohort]
        _log(
            f"[BW-Pre] EARLY_SOURCE {cohort}: "
            f"fixtures={available['fixtures']} "
            f"priced_1x2={available['fully_priced']} "
            f"partial_1x2={available['partially_priced']} "
            f"no_price_1x2={available['no_priced_sides']} "
            f"missing_market={available['missing_market']}"
        )
    writer.last_scrape_stats["early_provider_coverage"] = early_source


    # Provider-authoritative mode writes physical fixture identity first. Any
    # identity/RPC failure aborts before market/current/history/snapshot writes so
    # the runtime cannot silently split between UID and legacy-hash authority.
    quarantined_event_ids = list(malformed_ids)
    if uid_first:
        original_count = len(matches)
        matches, collision_ids = isolate_ambiguous_provider_events(matches)
        quarantined_event_ids = sorted(set(quarantined_event_ids) | set(collision_ids))
        if collision_ids:
            _log("[BW-Pre] UID QUARANTINE — "
                 f"excluded_rows={original_count - len(matches)} "
                 f"events={','.join(collision_ids)}")
        if not matches:
            writer.last_write_errors.append("fixture_uid_authoritative:all_events_quarantined")
            writer.last_scrape_stats.update(match_count=0, scraped_at_utc=scraped_at_utc,
                                           write_errors=1, quarantined_event_ids=quarantined_event_ids)
            _log("[BW-Pre] HATA — no safe fixture remains; no current/history writes")
            return 0
        assert_prematch_write_lease()
        fixture_uid_stats = write_provider_authoritative_fixture_batch(
            writer,
            matches,
            observed_at=scraped_at_utc,
        )
        writer.last_fixture_uid_authoritative_stats = fixture_uid_stats
        if fixture_uid_stats.get("error"):
            error = f"fixture_uid_authoritative:{fixture_uid_stats['error']}"
            writer.last_write_errors.append(error)
            writer.last_scrape_stats.update(
                match_count=len(matches),
                scraped_at_utc=scraped_at_utc,
                write_errors=1,
            )
            _log(f"[BW-Pre] HATA — UID-authoritative fixture batch fail-closed: {fixture_uid_stats['error']}")
            return 0
        rejected_event_ids = set(fixture_uid_stats.get("rejected_event_ids", []))
        if rejected_event_ids:
            original_count = len(matches)
            matches = [
                match for match in matches
                if str(getattr(extract_betwatch_identity(match), "event_id", "") or "")
                not in rejected_event_ids
            ]
            _log(
                "[BW-Pre] UID kimlik çakışmalı maçlar güvenli biçimde atlandı — "
                f"skipped={original_count - len(matches)} "
                f"events={','.join(sorted(rejected_event_ids))}"
            )
        quarantined_event_ids = sorted(set(quarantined_event_ids) | rejected_event_ids)
        if not matches:
            writer.last_write_errors.append("fixture_uid_authoritative:all_events_quarantined")
            writer.last_scrape_stats.update(match_count=0, scraped_at_utc=scraped_at_utc,
                                           write_errors=1, quarantined_event_ids=quarantined_event_ids)
            _log("[BW-Pre] HATA — no safe fixture remains after RPC; no current/history writes")
            return 0
        _log(
            "[BW-Pre] UID-authoritative fixtures OK — "
            f"received={fixture_uid_stats.get('received_count', 0)} "
            f"mapped={fixture_uid_stats.get('mapped_updated_count', 0)} "
            f"linked={fixture_uid_stats.get('linked_existing_count', 0)} "
            f"inserted={fixture_uid_stats.get('inserted_new_count', 0)} "
            f"identity_conflicts_skipped={fixture_uid_stats.get('identity_conflict_count', 0)}"
        )

    # 2. Read previous dropping odds for trend calculation
    _log("[BW-Pre] Dropping önceki oran okunuyor...")
    prev_do_1x2 = _read_prev_dropping(writer, "dropping_1x2", ["odds1", "oddsx", "odds2"])
    prev_do_ou25 = _read_prev_dropping(writer, "dropping_ou25", ["over", "under"])
    prev_do_btts = _read_prev_dropping(writer, "dropping_btts", ["oddsyes", "oddsno"])

    # 3. Process matches. Physical fixtures are keyed by full physical identity,
    # never by the legacy hash, so rematches cannot overwrite each other in memory.
    all_fixtures = {}
    legacy_hash_physical = {}

    mw_1x2_rows, mw_ou25_rows, mw_btts_rows = [], [], []
    do_1x2_rows, do_ou25_rows, do_btts_rows = [], [], []
    all_snapshots = []

    skipped = 0
    for match in matches:
        home = (match.get("teams", {}) or {}).get("v1", "") or ""
        away = (match.get("teams", {}) or {}).get("v2", "") or ""
        league = match.get("league", "") or ""
        kickoff_raw = match.get("kickoff", "") or ""

        home = home.strip()
        away = away.strip()
        league = league.strip()

        if not home or not away:
            skipped += 1
            continue

        kickoff_utc = normalize_kickoff(kickoff_raw)
        date = kickoff_utc
        mhash = make_match_id_hash(home, away, league, kickoff_utc)
        physical_key = (league, home, away, kickoff_utc)
        identity = extract_betwatch_identity(match)
        provider_event_id = str(identity.event_id or "").strip() if identity is not None else ""

        if physical_key not in all_fixtures:
            all_fixtures[physical_key] = {
                "match_id_hash": mhash,
                "home_team": home[:100],
                "away_team": away[:100],
                "league": league[:150],
                "kickoff_utc": kickoff_utc,
                "fixture_date": kickoff_utc[:10] if kickoff_utc else "",
            }
        legacy_hash_physical.setdefault(mhash, set()).add(physical_key)

        prev_key = (home, away, league, date)

        markets = match.get("markets", []) or []
        for mkt in markets:
            mkt_name = mkt.get("name", "")
            runners = mkt.get("runners", []) or []

            market_key, sels = map_market(mkt_name, runners, home=home, away=away)
            if market_key is None:
                continue

            runners_by_sel = {sel: runner for sel, runner in sels}

            if market_key == "1X2":
                mw_row = _build_mw_1x2(home, away, league, date, runners_by_sel)
                if not _has_market_observation(mw_row, market_key):
                    continue
                mw_1x2_rows.append(mw_row)
                prev = prev_do_1x2.get(prev_key, {})
                do_row = _build_do_1x2(home, away, league, date, runners_by_sel, prev)
                do_1x2_rows.append(do_row)

                r1 = runners_by_sel.get("1", {})
                rx = runners_by_sel.get("X", {})
                r2 = runners_by_sel.get("2", {})
                values, total = _moneyway_volumes(runners_by_sel, ("1", "X", "2"))
                for sel, r in [("1", r1), ("X", rx), ("2", r2)]:
                    odd_f, vol_f, shr_f = observed_snapshot_quote(r, values[sel], total)
                    if odd_f is not None or vol_f is not None:
                        all_snapshots.append({
                            "match_id_hash": mhash,
                            "market": "1X2",
                            "selection": sel,
                            "odds": odd_f,
                            "volume": vol_f,
                            "share": shr_f,
                            "scraped_at_utc": scraped_at_utc,
                            "_fixture_source_event_id": provider_event_id,
                        })

            elif market_key == "OU25":
                mw_row = _build_mw_ou25(home, away, league, date, runners_by_sel)
                if not _has_market_observation(mw_row, market_key):
                    continue
                mw_ou25_rows.append(mw_row)
                prev = prev_do_ou25.get(prev_key, {})
                do_row = _build_do_ou25(home, away, league, date, runners_by_sel, prev)
                do_ou25_rows.append(do_row)

                ro = runners_by_sel.get("O", {})
                ru = runners_by_sel.get("U", {})
                values, total = _moneyway_volumes(runners_by_sel, ("O", "U"))
                for sel, r in [("O", ro), ("U", ru)]:
                    odd_f, vol_f, shr_f = observed_snapshot_quote(r, values[sel], total)
                    if odd_f is not None or vol_f is not None:
                        all_snapshots.append({
                            "match_id_hash": mhash,
                            "market": "OU25",
                            "selection": sel,
                            "odds": odd_f,
                            "volume": vol_f,
                            "share": shr_f,
                            "scraped_at_utc": scraped_at_utc,
                            "_fixture_source_event_id": provider_event_id,
                        })

            elif market_key == "BTTS":
                mw_row = _build_mw_btts(home, away, league, date, runners_by_sel)
                if not _has_market_observation(mw_row, market_key):
                    continue
                mw_btts_rows.append(mw_row)
                prev = prev_do_btts.get(prev_key, {})
                do_row = _build_do_btts(home, away, league, date, runners_by_sel, prev)
                do_btts_rows.append(do_row)

                ry = runners_by_sel.get("Y", {})
                rn = runners_by_sel.get("N", {})
                values, total = _moneyway_volumes(runners_by_sel, ("Y", "N"))
                for sel, r in [("Y", ry), ("N", rn)]:
                    odd_f, vol_f, shr_f = observed_snapshot_quote(r, values[sel], total)
                    if odd_f is not None or vol_f is not None:
                        all_snapshots.append({
                            "match_id_hash": mhash,
                            "market": "BTTS",
                            "selection": sel,
                            "odds": odd_f,
                            "volume": vol_f,
                            "share": shr_f,
                            "scraped_at_utc": scraped_at_utc,
                            "_fixture_source_event_id": provider_event_id,
                        })

    if skipped:
        _log(f"[BW-Pre] {skipped} maç skip (eksik home/away)")

    legacy_hash_collision_groups = sum(1 for values in legacy_hash_physical.values() if len(values) > 1)
    if legacy_hash_collision_groups and not uid_first:
        error = f"legacy_hash_collision_groups:{legacy_hash_collision_groups}"
        writer.last_write_errors.append(error)
        writer.last_scrape_stats.update(
            match_count=len(all_fixtures),
            snapshot_count=len(all_snapshots),
            scraped_at_utc=scraped_at_utc,
            write_errors=1,
        )
        _log(
            "[BW-Pre] HATA — aynı legacy hash birden fazla fiziksel fixture içeriyor; "
            "sessiz overwrite engellendi. UID-authoritative migration/flag gerekli. "
            f"groups={legacy_hash_collision_groups}"
        )
        return 0

    def _dedup(rows):
        seen = {}
        for row in rows:
            d = row.get("date", "")
            key = (row.get("league", ""), row.get("home", ""), row.get("away", ""), d)
            seen[key] = row
        return list(seen.values())

    pre_counts = [len(mw_1x2_rows), len(mw_ou25_rows), len(mw_btts_rows),
                  len(do_1x2_rows), len(do_ou25_rows), len(do_btts_rows)]
    mw_1x2_rows = _dedup(mw_1x2_rows)
    mw_ou25_rows = _dedup(mw_ou25_rows)
    mw_btts_rows = _dedup(mw_btts_rows)
    do_1x2_rows = _dedup(do_1x2_rows)
    do_ou25_rows = _dedup(do_ou25_rows)
    do_btts_rows = _dedup(do_btts_rows)
    post_counts = [len(mw_1x2_rows), len(mw_ou25_rows), len(mw_btts_rows),
                   len(do_1x2_rows), len(do_ou25_rows), len(do_btts_rows)]
    removed = sum(a - b for a, b in zip(pre_counts, post_counts))
    if removed:
        _log(f"[BW-Pre] Dedup: {removed} exact duplicate satır kaldırıldı")

    _log(
        f"[BW-Pre] İşlendi: {len(all_fixtures)} fixture | "
        f"MW 1X2={len(mw_1x2_rows)} OU25={len(mw_ou25_rows)} BTTS={len(mw_btts_rows)} | "
        f"DO 1X2={len(do_1x2_rows)} OU25={len(do_ou25_rows)} BTTS={len(do_btts_rows)} | "
        f"Snap={len(all_snapshots)}"
    )

    total_rows = 0
    write_errors = 0

    HISTORY_TABLE = {
        "moneyway_1x2": "moneyway_1x2_history",
        "moneyway_ou25": "moneyway_ou25_history",
        "moneyway_btts": "moneyway_btts_history",
        "dropping_1x2": "dropping_1x2_history",
        "dropping_ou25": "dropping_ou25_history",
        "dropping_btts": "dropping_btts_history",
    }

    WRITE_PLAN = [
        ("moneyway_1x2", mw_1x2_rows),
        ("moneyway_ou25", mw_ou25_rows),
        ("moneyway_btts", mw_btts_rows),
        ("dropping_1x2", do_1x2_rows),
        ("dropping_ou25", do_ou25_rows),
        ("dropping_btts", do_btts_rows),
    ]

    fixtures_ok = True
    if all_fixtures and not uid_first:
        fixtures_ok = writer.upsert_fixtures(list(all_fixtures.values()))
        tag = "OK" if fixtures_ok else "HATA"
        _log(f"[BW-Pre]   [{tag}] Legacy fixtures: {len(all_fixtures)}")
        if not fixtures_ok:
            write_errors += 1

    if uid_first and all_snapshots:
        snapshot_uid_stats = attach_provider_fixture_uids_to_snapshots(
            writer,
            all_snapshots,
            request_get=requests.get,
        )
        writer.last_fixture_uid_snapshot_stats = snapshot_uid_stats
        if snapshot_uid_stats.get("error"):
            error = f"fixture_uid_snapshots:{snapshot_uid_stats['error']}"
            writer.last_write_errors.append(error)
            writer.last_scrape_stats.update(
                match_count=len(all_fixtures),
                snapshot_count=len(all_snapshots),
                scraped_at_utc=scraped_at_utc,
                write_errors=1,
            )
            _log(
                "[BW-Pre] HATA — UID-authoritative snapshot binding fail-closed: "
                f"{snapshot_uid_stats['error']} unresolved={snapshot_uid_stats.get('unresolved_rows', 0)}"
            )
            return 0
        _log(
            "[BW-Pre] UID-authoritative snapshots OK — "
            f"tagged={snapshot_uid_stats.get('tagged_rows', 0)} "
            f"events={snapshot_uid_stats.get('resolved_events', 0)}"
        )
    elif fixtures_ok and all_snapshots:
        # Legacy mode stays compatibility-only. Snapshot UID cannot be guessed
        # from a reused legacy hash, so the existing helper intentionally leaves
        # uncertain UIDs NULL.
        for snapshot in all_snapshots:
            snapshot.pop("_fixture_source_event_id", None)
        _attach_snapshot_fixture_uids(writer, all_snapshots, logger=_log)

    acknowledged_snapshots = 0
    if all_snapshots:
        assert_prematch_write_lease()
        ok = writer.insert_snapshots("moneyway_snapshots", all_snapshots)
        verify_batch = getattr(writer, "verify_prematch_snapshot_batch", None)
        if uid_first and callable(verify_batch):
            # An uncertain POST may already have committed. Read back before
            # deciding failure; never blindly re-POST the same observation.
            ok = verify_batch(all_snapshots)
            _log(f"[BW-Pre] Snapshot readback {'OK' if ok else 'UNCONFIRMED'} — expected={len(all_snapshots)}")
        tag = "OK" if ok else "HATA"
        _log(f"[BW-Pre]   [{tag}] moneyway_snapshots: {len(all_snapshots)}")
        if ok:
            acknowledged_snapshots = len(all_snapshots)
        else:
            write_errors += 1
            writer.last_write_errors.append("moneyway_snapshots:write_unconfirmed")

    for tbl, rows in WRITE_PLAN:
        assert_prematch_write_lease()
        hist_tbl = HISTORY_TABLE[tbl]
        ok_main = sync_current_table(writer, tbl, rows, logger=_log)
        ok_hist = True
        if rows and ok_main:
            assert_prematch_write_lease()
            ok_hist = writer.append_history(hist_tbl, rows, scraped_at)
        elif rows:
            ok_hist = False
        else:
            _log(f"[BW-Pre]   [Current] {tbl}: feed boş; current set temizlendi, history korunuyor")

        if ok_main:
            total_rows += len(rows)
        if ok_main and ok_hist:
            _log(f"[BW-Pre]   [OK] {tbl}: {len(rows)} current satır")
        else:
            _log(f"[BW-Pre]   [HATA] {tbl}: (main={ok_main}, hist={ok_hist})")
            write_errors += 1

    snapshot_quality = summarize_ingest_quality(all_snapshots)
    for market, quality in snapshot_quality.items():
        _log(
            f"[BW-Pre] Snapshot source coverage {market}: "
            f"complete={quality['complete']}/{quality['groups']} "
            f"missing_sides={quality['missing_sides']} "
            f"invalid_fields={quality['invalid_fields']} "
            f"duplicate_sides={quality['duplicate_sides']}"
        )

    writer.last_scrape_stats = {
        "match_count": len(all_fixtures),
        "snapshot_count": acknowledged_snapshots,
        "snapshot_attempted_count": len(all_snapshots),
        "malformed_rows": malformed_count,
        "row_count": total_rows,
        "scraped_at_utc": scraped_at_utc,
        "write_errors": write_errors,
        "fixture_identity_mode": identity_mode,
        "legacy_hash_collision_groups": legacy_hash_collision_groups,
        "quarantined_event_ids": quarantined_event_ids,
        "quarantined_event_count": len(quarantined_event_ids),
        "snapshot_quality": snapshot_quality,
        "early_provider_coverage": early_source,
    }

    _log(
        f"[BW-Pre] Tamamlandı — {total_rows} satır, "
        f"{len(all_fixtures)} fixture, {acknowledged_snapshots} snapshot, "
        f"{write_errors} hata, identity={identity_mode}"
    )
    return total_rows
