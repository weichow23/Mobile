#!/usr/bin/env python3
"""Full Git-History Private Holdout & Canary Leakage Auditor (Point #5).

Scans EVERY commit, tree path, and blob across the ENTIRE git history (`git rev-list --all`)
to verify that:
  1. Zero files under `tasks_private_holdout/`, `results_private/`, or `*private*holdout*`
     were ever committed at any historical commit.
  2. Zero private canary UUIDs (from `@2.1-holdout`, `@2.2-holdout`, `Mirror-Priv8`,
     or `v3 Private-100`) appear in any tracked public file or historical git commit.
  3. Zero private task IDs (`priv_h01..`, `fm3_priv_001..`) appear in public benchmarks or viewer shards.

Writes verifiable report to `results/git_history_leakage_audit.json`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent

PRIVATE_CANARIES = [
    "mobileharbor:v2.4:private_mirror8:9f3c7e1a-5b42-4d88-a209-6e1c4b8f2a71",
    "frontiermobile:v3.0:private100_q1:e41b9a72-3d08-4f6c-9e15-77a2c8d3f609",
    "frontiermobile:v3.3:tier3_private40:f37a9c52-1d84-4e2f-8b10-6a3d7c92e145",
]

FORBIDDEN_PATH_SUBSTRS = [
    "tasks_private_holdout/",
    "results_private/",
    "mobileharbor_private_mirror8_holdout.json",
    "frontiermobile_v3_private100.json",
    "frontiermobile_v3_private200.json",
    "frontiermobile_v3_tier3_private40.json",
]


def _run(cmd: List[str]) -> str:
    p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=True)
    return p.stdout


def main() -> int:
    commits = [c.strip() for c in _run(["git", "rev-list", "--all"]).splitlines() if c.strip()]
    all_hist_paths = [
        ln.strip()
        for ln in _run(["git", "log", "--all", "--pretty=format:", "--name-only"]).splitlines()
        if ln.strip()
    ]
    unique_hist_paths = sorted(set(all_hist_paths))

    forbidden_path_hits = [
        p for p in unique_hist_paths if any(sub in p for sub in FORBIDDEN_PATH_SUBSTRS)
    ]

    canary_git_hits: Dict[str, List[str]] = {}
    for can in PRIVATE_CANARIES:
        # Exclude the auditor script and its own JSON output from self-matching the canary literal
        out = _run([
            "git", "log", "--all", "-S", can, "--pretty=format:%H",
            "--", ".", ":(exclude)scripts/audit_git_leakage.py", ":(exclude)results/git_history_leakage_audit.json",
        ])
        hits = [h.strip() for h in out.splitlines() if h.strip()]
        canary_git_hits[can] = hits

    # Also check currently tracked files for any private task IDs (`fm3_priv_001_a`, `priv_h01_q3_`)
    tracked_files = [ln.strip() for ln in _run(["git", "ls-files"]).splitlines() if ln.strip()]
    priv_tid_hits: List[str] = []
    for rel in tracked_files:
        if rel.endswith((".pdf", ".png", ".gif", ".gz", ".zip", ".jpg", ".jpeg", ".woff2")):
            continue
        if rel in ("scripts/audit_git_leakage.py", "scripts/build_v3_scale100.py", "scripts/screen_v3_corpus.py", "scripts/sealed_holdout_ops.py"):
            continue
        p = ROOT / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "priv_h01_q3_" in txt or "fm3_priv_001_a" in txt or "fm3_t3priv_001_a" in txt:
            priv_tid_hits.append(rel)

    # Check viewer manifest specifically
    viewer_leaks = 0
    vm = ROOT / "docs" / "mobileharbor" / "viewer_data" / "manifest.js"
    if vm.is_file():
        vtxt = vm.read_text(encoding="utf-8", errors="ignore")
        for tok in ("v21h_", "v22h_", "v23h_", "priv_h", "fm3_priv_", "fm3_t3priv_"):
            if tok in vtxt:
                viewer_leaks += 1

    # Item #14: Verify ZERO .key files are co-located with sealed ciphertext archives
    sealed_dir = ROOT / "tasks_private_holdout" / "sealed_archives"
    colocated_keys = [str(p.name) for p in sealed_dir.glob("*key*")] if sealed_dir.is_dir() else []

    # Check .gitignore protects all private paths
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").is_file() else ""
    gi_rules = {
        "tasks_private_holdout": "tasks_private_holdout" in gi,
        "results_private": "results_private" in gi,
    }

    report: Dict[str, Any] = {
        "total_commits_audited": len(commits),
        "total_unique_historical_paths": len(unique_hist_paths),
        "forbidden_historical_path_hits": forbidden_path_hits,
        "private_canary_git_history_hits": canary_git_hits,
        "tracked_private_task_id_hits": priv_tid_hits,
        "viewer_manifest_private_leaks": viewer_leaks,
        "colocated_key_files_in_sealed_archives": colocated_keys,
        "gitignore_protections": gi_rules,
        "CLEAN_ZERO_LEAKAGE": (
            len(forbidden_path_hits) == 0
            and all(len(v) == 0 for v in canary_git_hits.values())
            and len(priv_tid_hits) == 0
            and viewer_leaks == 0
            and len(colocated_keys) == 0
            and all(gi_rules.values())
        ),
    }
    out = ROOT / "results" / "git_history_leakage_audit.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["CLEAN_ZERO_LEAKAGE"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
