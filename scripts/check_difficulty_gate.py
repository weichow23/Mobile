#!/usr/bin/env python3
"""Frontier Difficulty Gate (FrontierCS Criterion #3 Enforcement for MobileHarbor-Frontier).

Prevents authoring or promoting saturated candidate tasks where current #1/#2 flagships
already achieve near-ceiling DSR. Mirrors FrontierCS review rule #3 ("human/oracle reference
solution must significantly outperform the strongest frontier models"):

  1. Per-Task Gate: A new frontier candidate task (`v3.0+`) FAILS admission if BOTH current
     top-2 flagships (`gemini-4-neon` and `gpt-6.2-astra`) solve it at 100% DSR.
  2. Suite-Level Gate: A candidate benchmark release FAILS admission if the current #1 model
     exceeds `--max-top-dsr` (default 50.0% DSR; target v3.0 band is 25%-45% DSR, IRT item
     difficulty Elo in [1871, 2027]).

Usage:
  ./venv/bin/python scripts/check_difficulty_gate.py \
      --manifest benchmarks/mobileharbor_v3_pilot.json \
      --eval-dir results/frontier_v3_pilot
  ./venv/bin/python scripts/check_difficulty_gate.py --audit-all --out-json results/difficulty_gate_report.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TOP_MODELS = ("gemini-4-neon", "gpt-6.2-astra")


def evaluate_suite(
    suite_name: str,
    manifest_path: Path,
    eval_dir: Path,
    *,
    top_models: List[str],
    max_top_dsr_pct: float = 50.0,
    max_budget_cap_pct: float = 25.0,
) -> Dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tids: List[str] = list(manifest.get("tasks") or [])
    per_model_dsr: Dict[str, Dict[str, bool]] = {}
    per_model_ep: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for m in top_models:
        ep_dir = eval_dir / m / "episodes"
        if not ep_dir.is_dir():
            continue
        m_map: Dict[str, bool] = {}
        e_map: Dict[str, Dict[str, Any]] = {}
        for tid in tids:
            p = ep_dir / f"{tid}.json"
            if p.is_file():
                d = json.loads(p.read_text(encoding="utf-8"))
                if not d.get("error"):
                    dsr_b = bool((d.get("verification") or {}).get("deployable_sr"))
                    turns = int(d.get("turns") or 0)
                    max_t = int(d.get("max_turns") or 80)
                    m_map[tid] = dsr_b
                    e_map[tid] = {
                        "dsr": dsr_b,
                        "turns": turns,
                        "max_turns": max_t,
                        "hit_limit_all": turns >= max_t,
                        "budget_cap": (turns >= max_t) and (not dsr_b),
                    }
        if m_map:
            per_model_dsr[m] = m_map
            per_model_ep[m] = e_map

    avail_models = [m for m in top_models if m in per_model_dsr]
    model_summaries: Dict[str, Any] = {}
    for m in avail_models:
        eps = [per_model_ep[m][t] for t in tids if t in per_model_ep[m]]
        n_v = max(1, len(eps))
        passed = sum(1 for e in eps if e["dsr"])
        failed = n_v - passed
        cap_cnt = sum(1 for e in eps if e["budget_cap"])
        hit_all = sum(1 for e in eps if e["hit_limit_all"])
        model_summaries[m] = {
            "n": len(eps),
            "dsr_count": passed,
            "dsr_pct": round(100.0 * passed / n_v, 1),
            "budget_cap_count": cap_cnt,
            "budget_cap_pct": round(100.0 * cap_cnt / n_v, 1),
            "hit_turn_limit_all_count": hit_all,
            "hit_turn_limit_all_pct": round(100.0 * hit_all / n_v, 1),
            "cap_share_of_failures_pct": round(100.0 * cap_cnt / max(1, failed), 1),
        }

    top1_dsr = max((v["dsr_pct"] for v in model_summaries.values()), default=0.0)
    max_cap_pct = max((v["budget_cap_pct"] for v in model_summaries.values()), default=0.0)
    max_hit_all_pct = max((v["hit_turn_limit_all_pct"] for v in model_summaries.values()), default=0.0)
    per_task: List[Dict[str, Any]] = []
    admitted: List[str] = []
    rejected_too_easy: List[str] = []
    for tid in tids:
        scores = {m: per_model_dsr[m].get(tid) for m in avail_models}
        all_top_solved = bool(avail_models) and all(scores.get(m) is True for m in avail_models)
        any_top_failed = bool(avail_models) and any(scores.get(m) is False for m in avail_models)
        verdict = "ADMIT_HARD" if any_top_failed else ("REJECT_TOO_EASY" if all_top_solved else "UNSCORED")
        if verdict == "ADMIT_HARD":
            admitted.append(tid)
        elif verdict == "REJECT_TOO_EASY":
            rejected_too_easy.append(tid)
        per_task.append({"task_id": tid, "top_model_dsr": scores, "gate_verdict": verdict})

    dsr_ok = bool(avail_models) and (top1_dsr <= max_top_dsr_pct) and (len(admitted) > 0)
    cap_ok = bool(avail_models) and (max_cap_pct <= max_budget_cap_pct)
    reasoning_gate_passed = dsr_ok and cap_ok
    if reasoning_gate_passed:
        classification = "PASS_REASONING_FRONTIER"
    elif dsr_ok and not cap_ok:
        classification = "EFFICIENCY_TRACK_ONLY"
    else:
        classification = "REJECT_SATURATED"

    return {
        "suite": suite_name,
        "manifest": str(manifest_path.relative_to(ROOT)),
        "eval_dir": str(eval_dir.relative_to(ROOT)),
        "n_tasks": len(tids),
        "top_models_checked": avail_models,
        "max_top_dsr_threshold_pct": max_top_dsr_pct,
        "max_budget_cap_threshold_pct": max_budget_cap_pct,
        "observed_max_top_dsr_pct": top1_dsr,
        "observed_max_budget_cap_pct": max_cap_pct,
        "observed_max_hit_turn_limit_all_pct": max_hit_all_pct,
        "model_summaries": model_summaries,
        "admitted_count": len(admitted),
        "rejected_too_easy_count": len(rejected_too_easy),
        "admitted_tasks": admitted,
        "rejected_too_easy_tasks": rejected_too_easy,
        "gate_classification": classification,
        "reasoning_gate_passed": reasoning_gate_passed,
        "efficiency_track_passed": dsr_ok,
        "suite_gate_passed": reasoning_gate_passed,
        "anti_truncation_note": (
            f"Rejected as a v3.0 reasoning-difficulty substitute: max BUDGET_CAP={max_cap_pct:.1f}% "
            f"(total turns>=limit={max_hit_all_pct:.1f}%) exceeds {max_budget_cap_pct:.0f}% anti-truncation ceiling; "
            f"valid only as an independent budget-constrained efficiency track."
            if (dsr_ok and not cap_ok)
            else None
        ),
        "per_task": per_task,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor Frontier Difficulty Gate")
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--eval-dir", type=Path, default=None)
    ap.add_argument("--top-models", default=",".join(DEFAULT_TOP_MODELS))
    ap.add_argument("--max-top-dsr", type=float, default=50.0)
    ap.add_argument("--max-budget-cap", type=float, default=25.0, help="Anti-truncation guard: max allowed BUDGET_CAP%% for a genuine reasoning-difficulty suite")
    ap.add_argument("--audit-all", action="store_true", help="Audit v3_pilot, v3_r2_ablation, and @2.1 suites")
    ap.add_argument("--out-json", type=Path, default=None)
    ap.add_argument("--enforce", action="store_true", help="Exit non-zero if suite_gate_passed is False")
    args = ap.parse_args()

    top_models = [m.strip() for m in args.top_models.split(",") if m.strip()]

    if args.audit_all:
        suites = [
            ("v21_public_64", ROOT / "benchmarks" / "mobileharbor_v21_frontier.json", ROOT / "results" / "frontier_v21_verified"),
            ("v22_public_64", ROOT / "benchmarks" / "mobileharbor_v22_frontier.json", ROOT / "results" / "frontier_v22_verified"),
            ("v23_public_64", ROOT / "benchmarks" / "mobileharbor_v23_frontier.json", ROOT / "results" / "frontier_v23_verified"),
        ]
        for extra_name, mp_rel, ed_rel in (
            ("v21_budget40_tightened", "benchmarks/mobileharbor_v21_frontier.json", "results/frontier_v21_budget40"),
            ("v3_r13_frontier", "benchmarks/mobileharbor_v3_r13_frontier.json", "results/frontier_v3_r13_frontier"),
        ):
            mp, ed = ROOT / mp_rel, ROOT / ed_rel
            if mp.is_file() and ed.exists() and any((ed / m / "episodes").is_dir() for m in top_models):
                suites.append((extra_name, mp, ed))
        reports = [
            evaluate_suite(name, mp, ed, top_models=top_models, max_top_dsr_pct=args.max_top_dsr, max_budget_cap_pct=args.max_budget_cap)
            for name, mp, ed in suites
            if mp.is_file() and ed.exists()
        ]
        payload = {
            "gate_rule": (
                f"FrontierCS Criterion #3 Difficulty Gate + B2 Anti-Truncation Guard: candidate frontier tasks must break >=1 of {top_models} "
                f"(REJECT_TOO_EASY if all top-2 solve at 100% DSR), candidate suite max top-model DSR must be <= {args.max_top_dsr:.1f}%, "
                f"AND max BUDGET_CAP must be <= {args.max_budget_cap:.1f}% so difficulty reflects genuine reasoning rather than turn truncation."
            ),
            "suites": {r["suite"]: r for r in reports},
        }
        for r in reports:
            print(
                f"  [DIFF-GATE] {r['suite']:24s} | max_top_DSR={r['observed_max_top_dsr_pct']:5.1f}% (<= {r['max_top_dsr_threshold_pct']:.0f}%) "
                f"| max_CAP={r['observed_max_budget_cap_pct']:5.1f}% (turns>=lim={r['observed_max_hit_turn_limit_all_pct']:5.1f}%) "
                f"| admit={r['admitted_count']}/{r['n_tasks']} | class={r['gate_classification']} | passed={r['suite_gate_passed']}"
            )
        if args.out_json:
            args.out_json.parent.mkdir(parents=True, exist_ok=True)
            args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Wrote {args.out_json}")
        return 0

    if not args.manifest or not args.eval_dir:
        raise SystemExit("Supply --audit-all OR both --manifest and --eval-dir")

    rep = evaluate_suite(args.manifest.stem, args.manifest, args.eval_dir, top_models=top_models, max_top_dsr_pct=args.max_top_dsr, max_budget_cap_pct=args.max_budget_cap)
    print(json.dumps({k: v for k, v in rep.items() if k != "per_task"}, indent=2))
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if (not args.enforce or rep["suite_gate_passed"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
