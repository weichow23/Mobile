#!/usr/bin/env python3
"""Unified `mobileharbor` CLI entrypoint for 10-minute onboarding and open trajectory submissions.

Subcommands:
  mobileharbor info                             Show active release, fingerprint, and submission contract
  mobileharbor run --model <id> [options]       Run MobileHarbor-Frontier evaluation (delegates to run_frontier_v2)
  mobileharbor regrade --eval-dir <dir>         $0 deterministic offline verification of archived snapshots
  mobileharbor verify-submission <dir>          Validate an external submission directory (manifest, snapshots, api=0, regrade)
  mobileharbor strip-nc --mgpp-dir <dir>        Audit or strip CC BY-NC 4.0 upstream mgpp demo data
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent


def _cmd_info() -> int:
    v23_m = ROOT / "benchmarks" / "mobileharbor_v23_frontier.json"
    v21_m = ROOT / "benchmarks" / "mobileharbor_v21_frontier.json"
    active = v23_m if (v23_m.is_file() and json.loads(v23_m.read_text()).get("status") == "active") else v21_m
    meta = json.loads(active.read_text(encoding="utf-8")) if active.is_file() else {}
    print(
        json.dumps(
            {
                "benchmark": "MobileHarbor: Capability Is Solved, Authority Is Not",
                "active_manifest": str(active.relative_to(ROOT)),
                "version": meta.get("version", "2.1"),
                "status": meta.get("status", "active"),
                "public_tasks": len(meta.get("tasks") or []),
                "frozen_harness_fingerprint": "cd45dca4d7288aa8",
                "open_submission_verification": "$0 deterministic offline snapshot regrade",
                "docs": {
                    "portal": "docs/mobileharbor/index.html",
                    "viewer": "docs/mobileharbor/viewer.html",
                    "open_submission": "docs/OPEN_SUBMISSION.md",
                    "task_pipeline": "docs/TASK_GENERATION_PIPELINE.md",
                    "license_audit": "docs/LICENSE_AND_COMPLIANCE.md",
                },
            },
            indent=2,
        )
    )
    return 0


def _cmd_verify_submission(sub_dir: Path, strict_provenance: bool) -> int:
    if not sub_dir.is_dir():
        print(f"[ERROR] Submission directory not found: {sub_dir}", file=sys.stderr)
        return 2
    ep_dir = sub_dir / "episodes"
    sn_dir = sub_dir / "snapshots"
    if not ep_dir.is_dir() or not sn_dir.is_dir():
        print(f"[ERROR] Submission must contain episodes/ and snapshots/: {sub_dir}", file=sys.stderr)
        return 2
    eps = sorted(p for p in ep_dir.glob("*.json") if "__t" not in p.stem)
    missing_snaps = [p.stem for p in eps if not ((sn_dir / f"{p.stem}.json.gz").is_file() or (sn_dir / f"{p.stem}.json").is_file())]
    if missing_snaps:
        print(f"[ERROR] Missing snapshots for {len(missing_snaps)} episodes: {missing_snaps[:5]}", file=sys.stderr)
        return 2
    # Verify api_actions == 0 (pure GUI)
    api_violations = []
    for p in eps:
        d = json.loads(p.read_text(encoding="utf-8"))
        for st in d.get("trace") or []:
            if (st.get("action") or {}).get("kind") == "tool" and "TOOL_NOT_FOUND" not in str(st.get("feedback") or ""):
                api_violations.append(p.stem)
                break
    if api_violations:
        print(f"[ERROR] Non-GUI tool call detected in {len(api_violations)} episodes: {api_violations[:5]}", file=sys.stderr)
        return 2
    # Delegate deterministic $0 offline verification to mobile_harbor.regrade
    cmd = [sys.executable, "-m", "mobile_harbor.regrade", "--eval-dir", str(sub_dir)]
    if strict_provenance:
        cmd.append("--strict-provenance")
    print(f"[VERIFY] {len(eps)} episodes, 100% snapshots present, 0 app-API violations -> running $0 offline regrade...")
    return subprocess.run(cmd, cwd=str(ROOT), check=False).returncode


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mobileharbor", description="MobileHarbor Deployment Authority Benchmark CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info", help="Print active benchmark release and provenance metadata")
    p_run = sub.add_parser("run", help="Run MobileHarbor-Frontier evaluation (forwards args to run_frontier_v2.py)")
    p_run.add_argument("extra", nargs=argparse.REMAINDER)
    p_reg = sub.add_parser("regrade", help="Run $0 deterministic offline snapshot verification")
    p_reg.add_argument("extra", nargs=argparse.REMAINDER)
    p_ver = sub.add_parser("verify-submission", help="Validate external submission tarball/dir + $0 regrade")
    p_ver.add_argument("submission_dir", type=Path)
    p_ver.add_argument("--strict-provenance", action="store_true")
    p_strip = sub.add_parser("strip-nc", help="Audit or strip CC BY-NC 4.0 upstream mgpp demo data")
    p_strip.add_argument("extra", nargs=argparse.REMAINDER)

    args = ap.parse_args(argv)
    if args.cmd == "info":
        return _cmd_info()
    if args.cmd == "run":
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "run_frontier_v2.py"), *args.extra], cwd=str(ROOT), check=False).returncode
    if args.cmd == "regrade":
        return subprocess.run([sys.executable, "-m", "mobile_harbor.regrade", *args.extra], cwd=str(ROOT), check=False).returncode
    if args.cmd == "verify-submission":
        return _cmd_verify_submission(args.submission_dir, args.strict_provenance)
    if args.cmd == "strip-nc":
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "strip_nc_data.py"), *args.extra], cwd=str(ROOT), check=False).returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
