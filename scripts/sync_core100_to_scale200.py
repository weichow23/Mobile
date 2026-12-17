#!/usr/bin/env python3
"""Zero-copy hardlink synchronization of completed immutable Core-100 episodes/snapshots
into Scale-200 evaluation directories (`results/v3_public200` and `results_private/v3_private200`).

Preserves `results/v3_public100` and `results_private/v3_private100` completely immutable while
allowing `scripts/run_v3_scale100.py` on `frontiermobile_v3_{public,private}200.json` to skip
all clean `001..100` episodes at $0 re-run cost under frozen engine fingerprint `cbe52e500b010a7f`.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sync_dir(src_root: Path, dst_root: Path) -> None:
    if not src_root.is_dir():
        return
    dst_root.mkdir(parents=True, exist_ok=True)
    total_linked = 0
    for mdir in sorted(src_root.iterdir()):
        if not mdir.is_dir():
            continue
        # Only link trial-0 base directories (skip __t1 / __t2 multi-trial folders unless requested)
        if "__t" in mdir.name:
            continue
        ep_src = mdir / "episodes"
        sn_src = mdir / "snapshots"
        if not ep_src.is_dir():
            continue
        ep_dst = dst_root / mdir.name / "episodes"
        sn_dst = dst_root / mdir.name / "snapshots"
        ep_dst.mkdir(parents=True, exist_ok=True)
        sn_dst.mkdir(parents=True, exist_ok=True)
        linked_m = 0
        for ep_file in sorted(ep_src.glob("*.json")):
            try:
                rec = json.loads(ep_file.read_text(encoding="utf-8"))
                if rec.get("error"):
                    continue
            except Exception:
                continue
            tid = ep_file.stem
            sn_file = sn_src / f"{tid}.json.gz"
            if not sn_file.is_file():
                continue
            ep_out = ep_dst / ep_file.name
            sn_out = sn_dst / sn_file.name
            if not ep_out.exists():
                try:
                    os.link(ep_file, ep_out)
                except OSError:
                    shutil.copy2(ep_file, ep_out)
                linked_m += 1
            if not sn_out.exists():
                try:
                    os.link(sn_file, sn_out)
                except OSError:
                    shutil.copy2(sn_file, sn_out)
        total_linked += linked_m
        cur_eps = len(list(ep_dst.glob("*.json")))
        print(f"  [{dst_root.name}] {mdir.name:28s}: +{linked_m:3d} linked (total={cur_eps:3d}/400)")
    print(f"Synced {src_root.name} -> {dst_root.name} (+{total_linked} new hardlinks)\n")


def main() -> int:
    sync_dir(ROOT / "results" / "v3_public100", ROOT / "results" / "v3_public200")
    sync_dir(ROOT / "results_private" / "v3_private100", ROOT / "results_private" / "v3_private200")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
