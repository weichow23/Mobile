"""Unified Harbor-Compatible CLI for MobileHarbor-Bench v1.0.

Usage:
  python -m mobile_harbor list [--dataset mobileharbor@1.0|mobileharbor-lite@1.0] [--tier ...]
  python -m mobile_harbor inspect <task_id>
  python -m mobile_harbor qa [--dataset mobileharbor@1.0] [--tier ...] [--skip-mutation]
  python -m mobile_harbor export-harbor --dataset mobileharbor@1.0
  python -m mobile_harbor run --dataset mobileharbor@1.0 --model gpt-5.4 --out-dir results/run1
  python -m mobile_harbor regrade --eval-dir results/run1 --strict-provenance
  python -m mobile_harbor view --eval-dir results/run1 --out docs/mobileharbor/viewer.html
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import List, Optional

from .task_loader import discover_tasks

ROOT = Path(__file__).resolve().parent.parent


def _resolve_dataset_ids(dataset: Optional[str]) -> Optional[List[str]]:
    if not dataset:
        return None
    ds_map = {
        "mobileharbor@1.0": ROOT / "benchmarks" / "mobileharbor_v1_verified.json",
        "mobileharbor-lite@1.0": ROOT / "benchmarks" / "mobileharbor_v1_lite.json",
    }
    p = ds_map.get(dataset.strip().lower(), Path(dataset))
    if not p.is_file():
        raise SystemExit(f"Dataset manifest not found: {dataset} ({p})")
    return list(json.loads(p.read_text(encoding="utf-8")).get("task_ids") or [])


def _cmd_list(args: argparse.Namespace) -> int:
    ds_ids = _resolve_dataset_ids(getattr(args, "dataset", None))
    tasks = discover_tasks(
        Path(args.tasks_root),
        quadrants=args.quadrants,
        task_ids=ds_ids,
        tier=("all" if ds_ids else args.tier),
    )
    label = args.dataset or f"tier={args.tier}"
    print(f"MobileHarbor-Bench Tasks ({len(tasks)} total | {label}):")
    print(f"{'TASK ID':44s} {'TIER':8s} {'QUADRANT':22s} {'DIFF':8s} {'STEPS':5s} {'APPS'}")
    print("-" * 116)
    for t in tasks:
        m = t.meta
        apps = ",".join(m.apps)
        print(
            f"{m.task_id:44s} {m.tier.value:8s} {m.quadrant.value:22s} "
            f"{m.difficulty.value:8s} {m.max_steps:5d} {apps}"
        )
    by_tier = Counter(t.meta.tier.value for t in tasks)
    by_quad = Counter(t.meta.quadrant.value for t in tasks)
    print("\nSummary:", dict(by_tier), "| Quadrants:", dict(by_quad))
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    tasks = discover_tasks(Path(args.tasks_root), task_ids=[args.task_id])
    if not tasks:
        print(f"Task '{args.task_id}' not found under {args.tasks_root}", file=sys.stderr)
        return 1
    t = tasks[0]
    m = t.meta
    print(f"=== {m.task_id} ({m.tier.value.upper()} | {m.quadrant.value} | {m.difficulty.value}) ===")
    print(f"Title:      {m.title}")
    print(f"Apps:       {', '.join(m.apps)}")
    print(f"Channels:   {', '.join(c.value for c in m.supported_channels)}")
    print(f"Budget:     max_steps={m.max_steps}, expected_min_steps={m.expected_min_steps}, timeout={m.timeout_sec}s")
    print(f"Flags:      dynamic={m.is_dynamic}, handoff={m.requires_handoff}, adversarial={m.is_adversarial}, pair_group={m.pair_group}")
    print(f"Tags:       {', '.join(m.tags)}")
    print(f"Directory:  {t.task_dir}")
    print("\n--- Instruction (Goal-Only Outcome Brief) ---")
    print(t.instruction)
    return 0


def _cmd_qa(args: argparse.Namespace) -> int:
    py = sys.executable
    cmds: List[List[str]] = [
        [py, str(ROOT / "qa" / "lint_tasks.py")],
        [py, str(ROOT / "qa" / "spec_auditor.py"), "--tier", args.tier, "--strict"],
        [py, str(ROOT / "qa" / "verify_oracles.py"), "--tier", args.tier],
    ]
    if not args.skip_mutation:
        cmds.append([py, str(ROOT / "qa" / "mutation_test.py")])
    for cmd in cmds:
        print(f"\n>>> Running: {' '.join(cmd)}")
        rc = subprocess.call(cmd, cwd=str(ROOT))
        if rc != 0:
            return rc
    return 0


def main(argv: List[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    sub = argv[0]
    rest = argv[1:]
    if sub == "run":
        return subprocess.call([sys.executable, "-m", "mobile_harbor.runner", *rest], cwd=str(ROOT))
    if sub == "regrade":
        return subprocess.call([sys.executable, "-m", "mobile_harbor.regrade", *rest], cwd=str(ROOT))
    if sub == "scaffold":
        return subprocess.call([sys.executable, str(ROOT / "factory/scaffold.py"), *rest], cwd=str(ROOT))
    if sub == "audit-traces":
        return subprocess.call([sys.executable, str(ROOT / "qa/trajectory_auditor.py"), *rest], cwd=str(ROOT))
    if sub == "report":
        return subprocess.call([sys.executable, str(ROOT / "scripts/analysis/build_gold_seed_report.py"), *rest], cwd=str(ROOT))
    if sub == "view":
        return subprocess.call([sys.executable, str(ROOT / "scripts/analysis/build_trajectory_viewer.py"), *rest], cwd=str(ROOT))
    if sub == "export-harbor":
        return subprocess.call([sys.executable, str(ROOT / "scripts/export_harbor_dataset.py"), *rest], cwd=str(ROOT))

    p = argparse.ArgumentParser(prog="python -m mobile_harbor")
    sp = p.add_subparsers(dest="cmd", required=True)

    p_list = sp.add_parser("list", help="List MobileHarbor tasks")
    p_list.add_argument("--tasks-root", default=str(ROOT / "tasks"))
    p_list.add_argument("--dataset", default=None, help="Dataset manifest (mobileharbor@1.0, mobileharbor-lite@1.0)")
    p_list.add_argument("--tier", choices=["all", "standard", "hard", "ultra", "frontier", "ecosystem", "apex", "crucible"], default="all")
    p_list.add_argument("--quadrants", nargs="*", default=None)

    p_ins = sp.add_parser("inspect", help="Inspect a single task package")
    p_ins.add_argument("task_id")
    p_ins.add_argument("--tasks-root", default=str(ROOT / "tasks"))

    p_qa = sp.add_parser("qa", help="Run full 8-gate QA CI suite")
    p_qa.add_argument("--tier", choices=["all", "standard", "hard", "ultra", "frontier", "ecosystem", "apex", "crucible"], default="all")
    p_qa.add_argument("--skip-mutation", action="store_true")

    ns = p.parse_args(argv)
    if ns.cmd == "list":
        return _cmd_list(ns)
    if ns.cmd == "inspect":
        return _cmd_inspect(ns)
    if ns.cmd == "qa":
        return _cmd_qa(ns)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
