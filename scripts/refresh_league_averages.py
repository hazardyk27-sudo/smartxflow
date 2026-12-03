#!/usr/bin/env python3
"""Daily aggregation, no Supabase reads or writes; preserve previous good files on failure."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from league_averages import STATE_DIR, refresh_volumes, refresh_performance

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state", type=Path, default=STATE_DIR)
    p.add_argument("--seed", type=Path)
    p.add_argument("--volumes-only", action="store_true")
    args = p.parse_args()
    a = refresh_volumes(args.state, seed=args.seed)
    print("LEAGUE_AVERAGES_OK", a["archive_last_day"], len(a["windows"]["all"]), flush=True)
    if not args.volumes_only:
        b = refresh_performance(args.state)
        print("LEAGUE_PERFORMANCE_OK", b["archive_last_day"], len(b["leagues"]), flush=True)

if __name__ == "__main__":
    main()
