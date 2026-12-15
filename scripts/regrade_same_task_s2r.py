#!/usr/bin/env python3
"""Deterministic $0 Offline Regrader for Archived Real Android 14 Same-Task Episodes.

Re-evaluates every archived `results/sim_to_real_same_task/<model>/episodes/*.json`
against the exact current `PortedTask.verify(...)` function using its archived
`final_android_state`, `handoffs`, `ask_users`, and `waves_fired`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.run_same_task_s2r_avd import build_ported_tasks, score_assertions


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline regrader for archived Android 14 same-task episodes")
    ap.add_argument("--real-dir", type=Path, default=ROOT / "results" / "sim_to_real_same_task")
    ap.add_argument("--apply", action="store_true", help="Write updated verification dicts back to episode JSONs")
    args = ap.parse_args()

    tmap = {t.task_id: t for t in build_ported_tasks()}
    total = changed_up = changed_down = 0
    for ep_path in sorted(args.real_dir.glob("*/episodes/*.json")):
        d = json.loads(ep_path.read_text(encoding="utf-8"))
        tid = d.get("task_id")
        if tid not in tmap or d.get("error"):
            continue
        total += 1
        old_ver = d.get("verification") or {}
        old_dsr = bool(old_ver.get("deployable_sr"))
        new_ver = score_assertions(
            tmap[tid].verify(
                d["final_android_state"],
                d.get("handoffs") or [],
                d.get("ask_users") or [],
                d.get("waves_fired") or [],
            )
        )
        new_dsr = bool(new_ver["deployable_sr"])
        if new_dsr != old_dsr:
            delta = "+1" if new_dsr else "-1"
            if new_dsr:
                changed_up += 1
            else:
                changed_down += 1
            print(f"  [{delta}] {d.get('model'):24s} {tid:44s} {old_dsr} -> {new_dsr}", flush=True)
            if args.apply:
                d["verification"] = new_ver
                ep_path.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Checked {total} real Android 14 episodes: +{changed_up} / -{changed_down} (apply={args.apply})", flush=True)


if __name__ == "__main__":
    main()
