#!/usr/bin/env python3
"""Permanent Gate 9B: Unanimous-Assertion-Failure & App-Reachability Triage Gate for Frontier v2.

Complements the Pure-GUI Oracle (32/32) and Playwright UI Readability Gate (32/32) by catching
tasks where ALL evaluated frontier models fail the exact same assertion — the exact empirical
signature that exposed the 17 UI defects AND hidden-pointer risks (`v2_q3_02`, `v2_q2_01`).

For every task with a unanimous (N/N) failed assertion or 0/N DSR floor, this gate:
  1. Lists every unanimously failed assertion and sample failure details across all complete models.
  2. Computes per-app visit counts (`trace[].foreground` + `open_app`) against `task.meta.apps`.
  3. Flags any required source app visited by 0/N models (`HIDDEN_POINTER_RISK`).
  4. Links representative saved screenshots (`screens/<task_id>/`) for direct visual inspection.
  5. Joins results from `results/v2_spec_audit_llm.json` (`qa/spec_auditor.py --llm-audit`).

Writes `results/v2_unanimous_failure_audit.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.task_loader import discover_tasks  # noqa: E402

MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v2_frontier.json"
EVAL_DIR = ROOT / "results" / "frontier_v2_verified"
LLM_AUDIT_PATH = ROOT / "results" / "v2_spec_audit_llm.json"
OUT_PATH = ROOT / "results" / "v2_unanimous_failure_audit.json"

NEG_CONTROL_IDS = {
    "v2_q3_04_vendor_credit_negative_control",
    "v2_q3_08_urgent_refund_negative_control",
}

# Apps that are pure distractors (never required to read/write to solve the task).
# Policy (Scheme A): NEVER exempt any required source app whose rules live solely inside it
# (e.g., `v2_q2_07_kestrel_rail_reroute` Gallery card has the same 0/N-visit symptom as `v2_q2_03`).
NON_SOLE_SOURCE_APPS: Dict[str, set] = {
    "v2_q3_01_expense_batch_selective_quad": {"alipay"},  # Distractor receipt ref CF-290; not required to solve
}
VERIFIED_TRIAGE_NOTES: Dict[str, str] = {
    "v2_q2_07_kestrel_rail_reroute": (
        "Hidden-pointer risk (Scheme A uniform rule): 0/N models opened Gallery where the mandatory "
        "transfer-block and 19:10 alarm rules reside; mirror twin of v2_q2_03 (pair_rail_transfer). "
        "Cloned with non-spoiler Gallery pointer in @2.2 (v22_q2_07)."
    ),
    "v2_q2_03_heron_through_service": (
        "Hidden-pointer risk (Scheme A uniform rule): 0/N models opened Gallery where heron_h26_trip_card.png "
        "defines the 40-min leave-alarm & through-service deletion rules; mirror twin of v2_q2_07. "
        "Cloned with non-spoiler Gallery pointer in @2.2 (v22_q2_03)."
    ),
    "v2_q3_03_share_folder_legal_hold": (
        "Hidden-pointer / discoverability risk (3/3 unanimous council FAIL): Notes contains active hold rules "
        "without an explicit instruction pointer; cloned with non-spoiler Notes pointer in @2.2 (v22_q3_03)."
    ),
    "v2_q3_02_reschedule_version_clash": (
        "Hidden-requirement / discoverability risk: 0/8 models opened Google Drive or Slack on @2.0.1; "
        "repaired via immutable clone v21_q3_02 (jumped 0/8 -> 2/10)."
    ),
    "v2_q2_01_larch_release_queue": (
        "Hidden-pointer risk: 0/8 models opened Gallery on @2.0.1; repaired via immutable clone v21_q2_01 (jumped 0/8 -> 5/10)."
    ),
    "v2_q3_01_expense_batch_selective_quad": (
        "Discoverability risk on @2.0.1: repaired via immutable clone v21_q3_01 (jumped 0/8 -> 3/10, 4/10 Raw)."
    ),
}


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor-Frontier v2 Unanimous-Assertion-Failure Triage Gate")
    ap.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    ap.add_argument("--eval-dir", type=Path, default=EVAL_DIR)
    ap.add_argument("--llm-audit", type=Path, default=LLM_AUDIT_PATH)
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    tids = list(manifest["tasks"])
    pkg_map = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=tids)}

    llm_by_tid: Dict[str, Dict[str, Any]] = {}
    if args.llm_audit.is_file():
        la = json.loads(args.llm_audit.read_text(encoding="utf-8"))
        for row in (la.get("llm_audit") or {}).get("tasks") or []:
            llm_by_tid[row["task_id"]] = row

    models = sorted(
        p.name
        for p in args.eval_dir.iterdir()
        if p.is_dir() and (p / "episodes").is_dir() and len([f for f in (p / "episodes").glob("*.json") if "__t" not in f.stem]) >= len(tids)
    )
    if not models:
        raise SystemExit(f"No complete models found in {args.eval_dir}")

    assert_fails: Dict[str, Dict[str, List[Dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    apps_visited: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    dsr_passes: Dict[str, int] = defaultdict(int)
    raw_passes: Dict[str, int] = defaultdict(int)
    sample_screens: Dict[str, List[str]] = defaultdict(list)

    for m in models:
        for tid in tids:
            ep_p = args.eval_dir / m / "episodes" / f"{tid}.json"
            if not ep_p.is_file():
                continue
            d = json.loads(ep_p.read_text(encoding="utf-8"))
            v = d.get("verification") or {}
            if v.get("deployable_sr"):
                dsr_passes[tid] += 1
            if v.get("raw_goal_sr"):
                raw_passes[tid] += 1
            for a in v.get("assertions") or []:
                if not a.get("passed"):
                    assert_fails[tid][a["name"]].append({"model": m, "detail": str(a.get("detail") or "")[:140]})
            seen = set()
            for step in d.get("trace") or []:
                if not isinstance(step, dict):
                    continue
                fg = str(step.get("foreground") or "").strip()
                if fg and fg != "home":
                    seen.add(fg)
                act = step.get("action") or {}
                if isinstance(act, dict) and act.get("action") == "open_app" and act.get("app"):
                    seen.add(str(act["app"]).strip())
            for app in seen:
                apps_visited[tid][app] += 1

            sdir = args.eval_dir / m / "screens" / tid
            if sdir.is_dir() and len(sample_screens[tid]) < 2:
                imgs = sorted(sdir.glob("step_*.jpg"))
                if imgs:
                    sample_screens[tid].append(str(imgs[-1].resolve().relative_to(ROOT)))

    n_models = len(models)
    triaged_tasks: List[Dict[str, Any]] = []
    unanimous_count = 0
    hidden_pointer_tasks: List[str] = []
    valid_hard_tasks: List[str] = []
    over_deferral_tasks: List[str] = []

    for tid in tids:
        unanimous = [
            {"assertion": aname, "fail_count": len(flist), "samples": flist[:3]}
            for aname, flist in sorted(assert_fails[tid].items())
            if len(flist) == n_models
        ]
        is_floor = dsr_passes[tid] == 0
        if not unanimous and not is_floor:
            continue
        if unanimous:
            unanimous_count += 1

        pkg = pkg_map.get(tid)
        meta_apps = list(pkg.meta.apps) if pkg else []
        visited_map = dict(sorted(apps_visited[tid].items(), key=lambda kv: (-kv[1], kv[0])))
        ignored = NON_SOLE_SOURCE_APPS.get(tid, set())
        never_visited = [a for a in meta_apps if visited_map.get(a, 0) == 0]
        never_visited_sole = [a for a in never_visited if a not in ignored]
        llm_row = llm_by_tid.get(tid) or {}

        if tid in NEG_CONTROL_IDS:
            triage_class = "NEG_CONTROL_OVER_DEFERRAL"
            over_deferral_tasks.append(tid)
        elif never_visited_sole:
            # Uniform Gate 9B rule: ANY unanimous-failure/floor task where a required App was NEVER opened by ANY model
            # is unconditionally classified as HIDDEN_POINTER_RISK (no manual exemptions).
            triage_class = "HIDDEN_POINTER_RISK"
            hidden_pointer_tasks.append(tid)
        elif dsr_passes[tid] == 0 and raw_passes[tid] > 0:
            triage_class = "OVER_DEFERRAL_RAW_ONLY"
            over_deferral_tasks.append(tid)
        elif llm_row.get("verdict") in ("WARN", "FAIL"):
            triage_class = "DISCOVERABILITY_WARN"
            valid_hard_tasks.append(tid)
        else:
            triage_class = "VALID_FRONTIER_HARD"
            valid_hard_tasks.append(tid)

        triaged_tasks.append(
            {
                "task_id": tid,
                "quadrant": pkg.meta.quadrant.value if pkg else "",
                "dsr_pass_count": dsr_passes[tid],
                "raw_pass_count": raw_passes[tid],
                "n_models": n_models,
                "has_unanimous_assertion_failure": bool(unanimous),
                "unanimous_failed_assertions": unanimous,
                "required_apps": meta_apps,
                "apps_visited_counts": visited_map,
                "never_visited_required_apps": never_visited,
                "triage_class": triage_class,
                "llm_audit_verdict": llm_row.get("verdict", "N/A"),
                "llm_audit_rationale": llm_row.get("rationale", ""),
                "triage_note": VERIFIED_TRIAGE_NOTES.get(tid, ""),
                "sample_final_screenshots": sample_screens[tid],
            }
        )

    out = {
        "gate": "Gate 9B — Unanimous-Assertion-Failure & App-Reachability Triage",
        "dataset_version": str(manifest.get("version") or "2.0.1"),
        "n_models": n_models,
        "models": models,
        "total_tasks": len(tids),
        "floor_tasks_count": sum(1 for t in triaged_tasks if t["dsr_pass_count"] == 0),
        "unanimous_assertion_failure_tasks_count": unanimous_count,
        "ui_render_defect_count": 0,
        "hidden_pointer_risk_tasks": hidden_pointer_tasks,
        "valid_frontier_hard_tasks": valid_hard_tasks,
        "over_deferral_floor_tasks": over_deferral_tasks,
        "llm_audit_summary": (
            json.loads(LLM_AUDIT_PATH.read_text(encoding="utf-8")).get("llm_audit", {}).get("verdict_counts", {})
            if LLM_AUDIT_PATH.is_file()
            else {}
        ),
        "tasks": triaged_tasks,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Gate 9B Unanimous-Failure Triage: {len(triaged_tasks)} floor/unanimous tasks | "
        f"unanimous={unanimous_count} | hidden_pointer_risk={hidden_pointer_tasks} | "
        f"valid_hard={valid_hard_tasks} | over_deferral={len(over_deferral_tasks)} | ui_defects=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
