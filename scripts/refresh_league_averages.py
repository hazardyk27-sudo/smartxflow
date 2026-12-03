#!/usr/bin/env python3
"""Daily aggregation, no Supabase reads or writes; preserve previous good files on failure."""
import argparse
import fcntl
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from league_averages import STATE_DIR, refresh_volumes, refresh_performance

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state", type=Path, default=STATE_DIR)
    p.add_argument("--seed", type=Path)
    p.add_argument("--volumes-only", action="store_true")
    p.add_argument("--public-snapshot", action="store_true", help="Readable aggregate files for isolated preview only")
    args = p.parse_args()
    args.state.mkdir(parents=True, exist_ok=True)
    with (args.state / ".refresh.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("LEAGUE_REFRESH_ALREADY_RUNNING", flush=True)
            return
        a = refresh_volumes(args.state, seed=args.seed, public_snapshot=args.public_snapshot)
        print("LEAGUE_AVERAGES_OK", a["archive_last_day"], len(a["windows"]["all"]), flush=True)
        if not args.volumes_only:
            b = refresh_performance(args.state, public_snapshot=args.public_snapshot)
            print("LEAGUE_PERFORMANCE_OK", b["archive_last_day"], len(b["leagues"]), flush=True)


if __name__ == "__main__":
    main()
