"""Read-only daily league volume and canonical signal performance aggregates."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
from zoneinfo import ZoneInfo

import requests

CHECKPOINTS = (24, 16, 12, 8, 4, 1)
WINDOWS = (7, 15, 30, 45, 90, "all")
STATE_DIR = Path("/var/lib/smartxflow-league-averages")
TR = ZoneInfo("Europe/Istanbul")
CAPITALE = "hazardyk27-sudo/capitale"
SXF = "hazardyk27-sudo/smartxflow"
SHA = re.compile(r"^[0-9a-f]{40}$")
HASH = re.compile(r"^[0-9a-f]{64}$")
SCORE = re.compile(r"^(\d+)\s*-\s*(\d+)$")
SCHEMA = "SXF_LEAGUE_AVERAGES_V1"
_snapshot_lock = threading.Lock()
_snapshot_cache = {}


def instant(value):
    value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("timezone required")
    return value.astimezone(timezone.utc)


def money(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("invalid money")
    number = Decimal(str(value).replace("£", "").replace(",", "").strip())
    if not number.is_finite() or number < 0:
        raise ValueError("invalid money")
    return number


def valid_volume(checkpoint, kickoff):
    """Exact research basis: PRESENT 1X2, pre-kickoff, <=15m old."""
    try:
        h = checkpoint["t_minus_hours"]
        if type(h) is not int or h not in CHECKPOINTS:
            return None
        market = checkpoint["markets"]["1X2"]
        if market["status"] != "PRESENT":
            return None
        actual = instant(market["actual_at_utc"])
        target = instant(checkpoint["target_at_utc"])
        if target != kickoff - timedelta(hours=h):
            return None
        if actual >= kickoff or not 0 <= (target - actual).total_seconds() <= 900:
            return None
        total = sum(money(market["data"][key]) for key in ("amt1", "amtx", "amt2"))
        if total > Decimal("1000000000000"):
            return None
        return h, float(total)
    except (KeyError, ValueError, TypeError, AttributeError, InvalidOperation, OverflowError):
        return None


def archive_rows(raw):
    seen = set()
    result = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        uid, league = record.get("fixture_uid"), record.get("league")
        if not isinstance(uid, str) or not uid or not isinstance(league, str) or not league.strip():
            continue
        if uid in seen:
            continue
        seen.add(uid)
        try:
            kickoff = instant(record["kickoff_utc"])
        except (ValueError, KeyError, TypeError):
            continue
        volumes = {}
        for c in record["checkpoints"]:
            parsed = valid_volume(c, kickoff)
            if parsed:
                h, total = parsed
                volumes[str(h)] = total
        result.append({"uid": uid, "league": league.strip(), "volumes": volumes})
    return result


def volume_aggregates(days, as_of):
    # Each fixture contributes at most once, even if archived on two dates.
    seen = set()
    rows = []
    for day, day_rows in sorted(days.items()):
        if date.fromisoformat(day) > as_of:
            continue
        for r in day_rows:
            if r["uid"] not in seen:
                seen.add(r["uid"])
                rows.append((date.fromisoformat(day), r))
    out = {}
    for window in WINDOWS:
        start = as_of - timedelta(days=window - 1) if isinstance(window, int) else None
        by_league = defaultdict(lambda: {"fixtures": 0, "sum": defaultdict(float), "n": defaultdict(int)})
        for day, r in rows:
            if start and day < start:
                continue
            league = by_league[r["league"]]
            league["fixtures"] += 1
            for h, total in r["volumes"].items():
                league["sum"][h] += total
                league["n"][h] += 1
        out[str(window)] = [
            {"league": name, "fixtures": v["fixtures"], "checkpoint_sums_gbp": {str(h): round(v["sum"][str(h)], 2) for h in CHECKPOINTS}, "checkpoints": {
                str(h): {"n": v["n"][str(h)],
                         "mean_gbp": round(v["sum"][str(h)] / v["n"][str(h)], 2) if v["n"][str(h)] else None}
                for h in CHECKPOINTS}}
            for name, v in sorted(by_league.items(), key=lambda pair: pair[0].casefold())]
    return out


def canonical_signals(events):
    signals, status, settlement = {}, {}, {}
    for e in events:
        eid = e["event_id"]
        if e["event"] == "SIGNAL_RECORDED":
            signals[eid] = e
        elif e["event"] == "SIGNAL_STATUS_OBSERVED":
            status[eid] = e
        elif e["event"] in ("SETTLEMENT_RECORDED", "SETTLEMENT_CORRECTED"):
            settlement[eid] = e
    canonical = {}
    for eid, sig in signals.items():
        st = status.get(eid, {})
        if (st.get("valid_on_time") is not True or st.get("selection_status") != "ELIGIBLE"
                or st.get("review_state") != "VALID_PREMATCH_RECORD"
                or st.get("stage_status") == "T8_HISTORICAL" or st.get("retention_status") == "BROKEN"):
            continue
        if not sig.get("league") or not sig.get("fixture_uid") or not sig.get("engine"):
            continue
        if sig["engine"] in ("EARLY_T12", "EARLY_MONEY_T12"):
            continue
        key = sig["engine"], sig["fixture_uid"]
        if key not in canonical or (sig["recorded_at"], eid) < (canonical[key]["recorded_at"], canonical[key]["event_id"]):
            canonical[key] = sig
    return [{**sig, "settlement": settlement.get(sig["event_id"])} for sig in canonical.values()]


def performance_aggregates(rows):
    grouped = defaultdict(lambda: {"signals": 0, "settled": 0, "wins": 0, "losses": 0,
                                  "draws": 0, "pending": 0, "unverified": 0, "odds_n": 0,
                                  "odds_sum": 0.0, "roi_n": 0, "profit": 0.0})
    seen = set()
    for r in sorted(rows, key=lambda s: (s["recorded_at"], s["event_id"])):
        key = (r["engine"], r["fixture_uid"])
        if key in seen:
            continue
        seen.add(key)
        m = grouped[(r["league"], r["engine"])]
        m["signals"] += 1
        settle = r["settlement"]
        if not settle:
            m["pending"] += 1
            continue
        if settle.get("outcome") not in ("WIN", "LOSS"):
            m["unverified"] += 1
            continue
        m["settled"] += 1
        won = settle["outcome"] == "WIN"
        m["wins" if won else "losses"] += 1
        score = SCORE.fullmatch(str(settle.get("score_90m", "")))
        m["draws"] += int(bool(score and int(score[1]) == int(score[2])))
        try:
            odds = float(r["odds"])
            if not math.isfinite(odds) or odds <= 1:
                continue
        except (TypeError, ValueError, KeyError):
            continue
        m["odds_n"] += 1
        m["odds_sum"] += odds
        # SURPRISE_TEAM is graded non-loss, not an outright win bet.
        if r["engine"] != "SURPRISE_TEAM":
            m["roi_n"] += 1
            m["profit"] += odds - 1 if won else -1
    output = []
    for (league, engine), m in sorted(grouped.items()):
        output.append({"league": league, "engine": engine,
                       **{k: v for k, v in m.items() if k not in ("odds_sum", "profit")},
                       "hit_pct": round(100 * m["wins"] / m["settled"], 2) if m["settled"] else None,
                       "avg_odds": round(m["odds_sum"] / m["odds_n"], 3) if m["odds_n"] else None,
                       "roi_pct": round(100 * m["profit"] / m["roi_n"], 2) if m["roi_n"] else None})
    return output


def head(repo, branch):
    result = subprocess.run(["git", "ls-remote", "--heads", f"https://github.com/{repo}.git", branch],
                            check=True, capture_output=True, text=True, timeout=25)
    sha = result.stdout.split()[0]
    if not SHA.fullmatch(sha):
        raise ValueError("invalid source commit")
    return sha


def get_bytes(repo, ref, path, maximum=20_000_000):
    if not SHA.fullmatch(ref) or ".." in Path(path).parts:
        raise ValueError("invalid source path")
    with requests.get(f"https://raw.githubusercontent.com/{repo}/{ref}/{path}",
                      timeout=(8, 35), stream=True) as response:
        response.raise_for_status()
        out = bytearray()
        for chunk in response.iter_content(65536):
            out.extend(chunk)
            if len(out) > maximum:
                raise ValueError("source size limit exceeded")
    return bytes(out)


def atomic_json(path, value, mode=0o640):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def decompress(payload, maximum=120_000_000):
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as f:
        raw = f.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError("decompressed archive size limit")
    return raw


def read_cached_day(file, fingerprint, version):
    try:
        value = json.loads(file.read_text(encoding="utf-8"))
        if value.get("source_checksum") == fingerprint and value.get("version") == version and isinstance(value.get("rows"), list):
            return value["rows"]
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return None


def prune_cache(directory, keep, pattern):
    """Only remove superseded, owned cache filenames after a successful publication."""
    if not directory.is_dir():
        return
    for file in directory.iterdir():
        if file.name not in keep and re.fullmatch(pattern, file.name) and file.is_file() and not file.is_symlink():
            try:
                file.unlink()
            except OSError:
                # Cache cleanup is best-effort; never invalidate the published snapshot.
                pass


def signal_blob_ids(ref, root):
    if not SHA.fullmatch(ref):
        raise ValueError("invalid source commit")
    response = requests.get(f"https://api.github.com/repos/{SXF}/git/trees/{ref}",
                            params={"recursive": "1"}, timeout=(8, 35))
    response.raise_for_status()
    tree = response.json()
    if tree.get("truncated") is not False:
        raise ValueError("incomplete signal archive tree")
    return {entry["path"]: entry["sha"] for entry in tree["tree"]
            if entry.get("type") == "blob" and entry["path"].startswith(root + "/days/")
            and SHA.fullmatch(entry["sha"])}


def refresh_volumes(state=STATE_DIR, as_of=None, seed=None, public_snapshot=False):
    as_of = as_of or (datetime.now(TR).date() - timedelta(days=1))
    ref = head(CAPITALE, "main")
    idx = json.loads(get_bytes(CAPITALE, ref, "archive/pratik_arsiv/index.json"))
    entries = [v for v in idx["days"] if date.fromisoformat(v["date"]) <= as_of]
    if not entries or len({v["date"] for v in entries}) != len(entries):
        raise ValueError("empty/duplicate archive days")

    def load_day(entry):
        day = date.fromisoformat(entry["date"]).isoformat()
        digest = entry["checksums"]["checkpoints"]
        if not HASH.fullmatch(digest):
            raise ValueError("invalid archive checksum")
        file = state / "days" / (day + "-" + digest + ".json")
        cached = read_cached_day(file, digest, 3)
        if cached is not None:
            return day, cached
        path = f"archive/{day.replace('-', '/')}/05_pratik_arsiv/checkpoints.jsonl.gz"
        raw = None
        if seed and (seed / path).is_file():
            candidate = decompress((seed / path).read_bytes())
            if hashlib.sha256(candidate).hexdigest() == digest:
                raw = candidate
        if raw is None:
            raw = decompress(get_bytes(CAPITALE, ref, path))
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("checkpoint checksum mismatch: " + day)
        if sum(bool(line.strip()) for line in raw.splitlines()) != entry["fixtures"]:
            raise ValueError("checkpoint count mismatch: " + day)
        rows = archive_rows(raw)
        atomic_json(file, {"version": 3, "source_checksum": digest, "rows": rows})
        return day, rows

    with ThreadPoolExecutor(max_workers=4) as pool:
        days = dict(pool.map(load_day, entries))
    last = max(days)
    old = state / "averages.json"
    if old.is_file() and json.loads(old.read_text()).get("archive_last_day", "") > last:
        raise ValueError("archive regression; retain previous snapshot")
    value = {"schema": SCHEMA, "source_commit": ref, "updated_at_utc": datetime.now(timezone.utc).isoformat(),
             "as_of": as_of.isoformat(), "archive_first_day": min(days), "archive_last_day": last,
             "archive_days": len(days), "checkpoint_hours": list(CHECKPOINTS),
             "windows": volume_aggregates(days, as_of)}
    atomic_json(old, value, mode=0o644 if public_snapshot else 0o640)
    keep = {entry["date"] + "-" + entry["checksums"]["checkpoints"] + ".json" for entry in entries}
    prune_cache(state / "days", keep, r"\d{4}-\d{2}-\d{2}-[0-9a-f]{64}\.json")
    return value


def refresh_performance(state=STATE_DIR, as_of=None, public_snapshot=False):
    as_of = as_of or (datetime.now(TR).date() - timedelta(days=1))
    ref = head(SXF, "learning-archive")
    root = "learning_archive_data/signal_engine_performance"
    index = json.loads(get_bytes(SXF, ref, root + "/index.json"))
    if index.get("schema_version") != "SXF_SIGNAL_PERFORMANCE_DAY_V1":
        raise ValueError("unsupported signal archive")
    days = sorted(day for day in index["days"] if date.fromisoformat(day) <= as_of)
    if not days:
        raise ValueError("empty signal archive")
    blobs = signal_blob_ids(ref, root)
    paths = {day: f"{root}/days/{day.replace('-', '/')}.jsonl.gz" for day in days}
    if any(path not in blobs for path in paths.values()):
        raise ValueError("missing signal archive blob")

    def load_day(day):
        path = paths[day]
        digest = blobs[path]
        file = state / "signal-days" / (day + "-" + digest + ".json")
        cached = read_cached_day(file, digest, 1)
        if cached is not None:
            return cached
        payload = get_bytes(SXF, ref, path)
        # Git object identity, not a mutable date/size heuristic.
        actual = hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()
        if actual != digest:
            raise ValueError("signal blob checksum mismatch: " + day)
        rows = canonical_signals([json.loads(line) for line in decompress(payload).splitlines() if line.strip()])
        atomic_json(file, {"version": 1, "source_checksum": digest, "rows": rows})
        return rows

    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(load_day, days))
    rows = [r for batch in batches for r in batch]
    value = {"schema": "SXF_LEAGUE_SIGNAL_PERFORMANCE_V1", "source_commit": ref,
             "updated_at_utc": datetime.now(timezone.utc).isoformat(), "as_of": as_of.isoformat(),
             "archive_first_day": min(days) if days else None, "archive_last_day": max(days) if days else None,
             "source": "canonical on-time eligible runtime signals; excludes research-only history",
             "leagues": performance_aggregates(rows)}
    old = state / "performance.json"
    if old.is_file() and (json.loads(old.read_text()).get("archive_last_day") or "") > max(days):
        raise ValueError("signal archive regression; retain previous snapshot")
    atomic_json(old, value, mode=0o644 if public_snapshot else 0o640)
    keep = {day + "-" + blobs[path] + ".json" for day, path in paths.items()}
    prune_cache(state / "signal-days", keep, r"\d{4}-\d{2}-\d{2}-[0-9a-f]{40}\.json")
    return value


def cached_snapshot(path):
    """One parsed immutable snapshot per process, invalidated on atomic replacement."""
    path = Path(path).resolve()
    def signature(st):
        return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns
    with _snapshot_lock:
        key = signature(path.stat())
        cached = _snapshot_cache.get(path)
        if cached and cached[0] == key:
            return cached[1]
        with path.open(encoding="utf-8") as stream:
            key = signature(os.fstat(stream.fileno()))
            value = json.load(stream)
        if value.get("schema") != SCHEMA or not isinstance(value.get("windows"), dict):
            raise ValueError("invalid snapshot")
        if len(_snapshot_cache) >= 8:
            _snapshot_cache.clear()
        _snapshot_cache[path] = (key, value)
        return value


def load_window(window, state=STATE_DIR):
    if str(window) not in {str(w) for w in WINDOWS}:
        raise ValueError("invalid window")
    v = cached_snapshot(state / "averages.json")
    if v.get("schema") != SCHEMA:
        raise ValueError("invalid snapshot")
    return {k: v[k] for k in ("schema", "source_commit", "updated_at_utc", "as_of", "archive_first_day",
                               "archive_last_day", "archive_days", "checkpoint_hours")} | {
        "window": str(window),
        "expected_as_of": (datetime.now(TR).date() - timedelta(days=1)).isoformat(),
        "window_start": max(v["archive_first_day"], (date.fromisoformat(v["as_of"]) - timedelta(days=int(window)-1)).isoformat()) if str(window) != "all" else v["archive_first_day"],
        "leagues": v["windows"][str(window)]}
