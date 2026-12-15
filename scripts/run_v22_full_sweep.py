#!/usr/bin/env python3
"""Full 11-Model Sweep & Release Promotion Orchestrator for MobileHarbor-Frontier @2.2.

Why this exists:
  `harbor_datasets/mobileharbor-frontier@2.2` (64 tasks = 42 unchanged @2.1 + 22 adjudicated
  v22_* clones) is intentionally held at `status: "staged"` until a full, single-cohort
  evaluation completes across all 11 primary leaderboard models with `--strict-tap-xy`,
  `--save-snapshots`, `--save-raw-logs`, plus the dual-track `normalized_1000` track for
  Google & Alibaba models, and passes offline `--strict-provenance` regrade with +0/-0 drift.

Usage:
  # Preview planned commands without running:
  PYTHONPATH=. ./venv/bin/python scripts/run_v22_full_sweep.py --dry-run

  # Execute full sweep (requires mgpp Vite server at --mgpp-url) and auto-promote if 100% green:
  PYTHONPATH=. ./venv/bin/python scripts/run_v22_full_sweep.py --promote-on-pass
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_V22 = ROOT / "benchmarks" / "mobileharbor_v22_frontier.json"

PRIMARY_MODELS: List[str] = [
    "gemini-4-neon",
    "gpt-6.2-astra",
    "gpt-6.2-sol",
    "gpt-6-astra",
    "gpt-6.1-sol",
    "claude-opus-4-8",
    "claude-opus-4-7",
    "gpt-5.4",
    "gemini-3.1-pro-preview",
    "qwen3.5-plus",
    "gemini-2.5-flash",
]

DUAL_TRACK_NORM1000_MODELS: List[str] = [
    "gemini-4-neon",
    "gemini-3.1-pro-preview",
    "qwen3.5-plus",
    "gemini-2.5-flash",
]

STAGED_DATASET_JSONS: List[Path] = [
    ROOT / "harbor_datasets" / "mobileharbor-frontier@2.2" / "dataset.json",
    ROOT / "harbor_datasets" / "mobileharbor-frontier-lite@2.2" / "dataset.json",
    ROOT / "harbor_datasets_private" / "mobileharbor-frontier@2.2-holdout" / "dataset.json",
]


def _build_eval_cmd(
    *,
    model: str,
    out_dir: Path,
    coord_mode: str,
    mgpp_url: str,
    concurrency: int,
    max_turns: int,
) -> List[str]:
    return [
        sys.executable,
        str(ROOT / "scripts" / "run_frontier_v2.py"),
        "--model",
        model,
        "--manifest",
        str(MANIFEST_V22),
        "--out-dir",
        str(out_dir),
        "--mgpp-url",
        mgpp_url,
        "--max-turns",
        str(max_turns),
        "--concurrency",
        str(concurrency),
        "--coord-mode",
        coord_mode,
        "--strict-tap-xy",
        "--save-snapshots",
        "--save-raw-logs",
    ]


def _verify_complete_and_regrade(out_dir: Path, expected_models: List[str], expected_tasks: int) -> Tuple[bool, str]:
    for m in expected_models:
        mdir = out_dir / m
        res_file = mdir / "results.json"
        if not res_file.exists():
            return False, f"Missing results.json for {m} under {out_dir}"
        data = json.loads(res_file.read_text(encoding="utf-8"))
        eps = data.get("episodes") if isinstance(data, dict) else data
        n_eps = len(eps) if isinstance(eps, list) else 0
        if n_eps < expected_tasks:
            return False, f"Incomplete episodes for {m}: {n_eps}/{expected_tasks}"
        snaps = list((mdir / "snapshots").glob("*.json.gz")) if (mdir / "snapshots").exists() else []
        if len(snaps) < expected_tasks:
            return False, f"Incomplete snapshots for {m}: {len(snaps)}/{expected_tasks}"

    cmd = [
        sys.executable,
        "-m",
        "mobile_harbor.regrade",
        "--eval-dir",
        str(out_dir),
        "--strict-provenance",
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        return False, f"Offline regrade failed ({proc.returncode}): {proc.stdout}\n{proc.stderr}"
    if "drift" in proc.stdout.lower() and "+0/-0" not in proc.stdout and "+0 / -0" not in proc.stdout and "0 changed" not in proc.stdout.lower():
        return False, f"Unexpected regrade output:\n{proc.stdout}"
    return True, f"Verified {len(expected_models)} models x {expected_tasks} tasks with +0/-0 strict-provenance regrade."


def _promote_staged_datasets() -> None:
    for p in STAGED_DATASET_JSONS:
        if not p.exists():
            continue
        meta = json.loads(p.read_text(encoding="utf-8"))
        meta["status"] = "active"
        meta["status_note"] = (
            "Promoted from staged to active after full 11-model @2.2 sweep (--strict-tap-xy, 100% snapshots) "
            "+ Google/Alibaba normalized_1000 dual-track + offline --strict-provenance regrade (+0/-0)."
        )
        p.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  [PROMOTED] {p.relative_to(ROOT)} -> status='active'", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run full 11-model sweep for MobileHarbor-Frontier @2.2")
    ap.add_argument("--models", nargs="*", default=PRIMARY_MODELS, help="Primary models to sweep (default: all 11)")
    ap.add_argument("--no-dual-track", action="store_true", help="Skip Google/Alibaba normalized_1000 dual-track")
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "results" / "frontier_v22_verified")
    ap.add_argument("--dual-track-dir", type=Path, default=ROOT / "results" / "frontier_v22_coord_norm1000")
    ap.add_argument("--concurrency", type=int, default=4, help="Per-model concurrent Playwright contexts (<= 8)")
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--promote-on-pass", action="store_true", help="Flip @2.2 dataset.json status from staged -> active if 100% green")
    ap.add_argument("--dry-run", action="store_true", help="Print planned commands and exit 0")
    args = ap.parse_args()

    if not MANIFEST_V22.exists():
        print(f"ERROR: missing manifest {MANIFEST_V22}", file=sys.stderr)
        return 2

    manifest = json.loads(MANIFEST_V22.read_text(encoding="utf-8"))
    expected_tasks = len(manifest.get("tasks") or manifest.get("task_ids") or [])
    conc = max(1, min(8, args.concurrency))

    planned: List[Tuple[str, List[str]]] = []
    for m in args.models:
        planned.append(
            (
                f"primary:{m}:raw_pixels",
                _build_eval_cmd(
                    model=m,
                    out_dir=args.out_dir,
                    coord_mode="raw_pixels",
                    mgpp_url=args.mgpp_url,
                    concurrency=conc,
                    max_turns=args.max_turns,
                ),
            )
        )
    if not args.no_dual_track:
        for m in DUAL_TRACK_NORM1000_MODELS:
            planned.append(
                (
                    f"dual_track:{m}:normalized_1000",
                    _build_eval_cmd(
                        model=m,
                        out_dir=args.dual_track_dir,
                        coord_mode="normalized_1000",
                        mgpp_url=args.mgpp_url,
                        concurrency=conc,
                        max_turns=args.max_turns,
                    ),
                )
            )

    print(
        f"=== MobileHarbor-Frontier @2.2 Full Sweep Plan: {len(planned)} runs x {expected_tasks} tasks "
        f"= {len(planned) * expected_tasks} episodes (strict_tap_xy=True, snapshots=True, raw_logs=True) ===",
        flush=True,
    )
    for label, cmd in planned:
        print(f"  [{label}] {' '.join(cmd)}", flush=True)

    if args.dry_run:
        print("\n[DRY RUN] No commands executed; @2.2 datasets remain status='staged'.", flush=True)
        return 0

    for label, cmd in planned:
        print(f"\n>>> Starting {label} ...", flush=True)
        proc = subprocess.run(cmd, cwd=str(ROOT))
        if proc.returncode != 0:
            print(f"ERROR: run {label} failed with exit code {proc.returncode}; aborting sweep.", file=sys.stderr)
            return proc.returncode

    ok_primary, msg_primary = _verify_complete_and_regrade(args.out_dir, list(args.models), expected_tasks)
    print(f"\n[Primary Regrade] ok={ok_primary} -> {msg_primary}", flush=True)
    if not ok_primary:
        return 1

    if not args.no_dual_track:
        ok_dual, msg_dual = _verify_complete_and_regrade(args.dual_track_dir, DUAL_TRACK_NORM1000_MODELS, expected_tasks)
        print(f"[Dual-Track Regrade] ok={ok_dual} -> {msg_dual}", flush=True)
        if not ok_dual:
            return 1

    is_full_11 = set(PRIMARY_MODELS).issubset(set(args.models)) and (not args.no_dual_track)
    if args.promote_on_pass:
        if not is_full_11:
            print(
                "Refusing to promote @2.2 from staged -> active because this run did not cover all 11 primary models + dual-track.",
                file=sys.stderr,
            )
            return 1
        _promote_staged_datasets()
    else:
        print("\nSweep passed 100%. Re-run with --promote-on-pass (or flip dataset.json status) to publish @2.2 as active.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
