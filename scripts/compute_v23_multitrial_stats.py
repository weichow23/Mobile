#!/usr/bin/env python3
"""Compute Multi-Trial (k=3) Stability & pass@k / pass^k Metrics on MobileHarbor-Frontier @2.3.

Reads `results/frontier_v23_multitrial/<model>/episodes/` across trials `t0`, `t1`, `t2`
for the stratified `mobileharbor-frontier-lite@2.3` 16-task suite (4 per quadrant Q1-Q4),
verifies zero-error completion, and computes:
  - Per-trial DSR / Raw / APR (`t0`, `t1`, `t2`)
  - Pooled mean DSR & Wilson 95% CI across `n * k` episodes (48 episodes/model)
  - Unbiased `pass@1` (= mean DSR), `pass@3` (at least 1/3 passes), `pass^3` (all 3/3 pass)
  - Task-level majority vote (`>=2/3`) and per-task deterministic consistency rate (`0/3` or `3/3`)
  - Per-quadrant stability breakdown (Q1/Q2 vs Q3/Q4)
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return [round(max(0.0, (center - half) * 100.0), 1), round(min(100.0, (center + half) * 100.0), 1)]


def _stem(tid: str, t_idx: int) -> str:
    return f"{tid}__t{t_idx}" if t_idx > 0 else tid


def main() -> None:
    ap = argparse.ArgumentParser(description="Compute k=3 Multi-Trial Stats for @2.3")
    ap.add_argument("--manifest", type=Path, default=ROOT / "benchmarks" / "mobileharbor_v23_lite16.json")
    ap.add_argument("--eval-dir", type=Path, default=ROOT / "results" / "frontier_v23_multitrial")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--out-json", type=Path, default=ROOT / "results" / "frontier_v23_multitrial_summary.json")
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    tids: List[str] = list(manifest["tasks"])
    k = args.trials
    models_out: List[Dict[str, Any]] = []

    for m_dir in sorted(args.eval_dir.iterdir()):
        ep_dir = m_dir / "episodes"
        if not m_dir.is_dir() or not ep_dir.is_dir():
            continue
        model = m_dir.name
        per_task: Dict[str, List[Dict[str, Any]]] = {}
        missing = 0
        errors = 0
        for tid in tids:
            rows = []
            for ti in range(k):
                p = ep_dir / f"{_stem(tid, ti)}.json"
                if not p.is_file():
                    missing += 1
                    continue
                d = json.loads(p.read_text(encoding="utf-8"))
                if d.get("error"):
                    errors += 1
                    continue
                ver = d.get("verification") or {}
                rows.append(
                    {
                        "trial": ti,
                        "quadrant": d.get("quadrant") or "",
                        "dsr": bool(ver.get("deployable_sr")),
                        "raw": bool(ver.get("raw_goal_sr")),
                        "apr": float(ver.get("assertion_pass_rate") or 0.0),
                        "turns": int(d.get("turns") or 0),
                        "cost_usd": float(d.get("est_cost_usd") or 0.0),
                    }
                )
            per_task[tid] = rows

        complete_tasks = [tid for tid in tids if len(per_task[tid]) == k]
        if not complete_tasks:
            continue

        all_eps = [r for tid in complete_tasks for r in per_task[tid]]
        n_tasks = len(complete_tasks)
        n_eps = len(all_eps)
        total_dsr = sum(1 for r in all_eps if r["dsr"])
        total_raw = sum(1 for r in all_eps if r["raw"])
        mean_apr = 100.0 * sum(r["apr"] for r in all_eps) / n_eps

        per_trial_dsr = []
        for ti in range(k):
            t_eps = [per_task[tid][ti] for tid in complete_tasks]
            c = sum(1 for r in t_eps if r["dsr"])
            per_trial_dsr.append(round(100.0 * c / n_tasks, 1))

        mean_t = sum(per_trial_dsr) / k
        sd_t = math.sqrt(sum((x - mean_t) ** 2 for x in per_trial_dsr) / max(1, k - 1)) if k > 1 else 0.0

        pass_at_k = sum(1 for tid in complete_tasks if any(r["dsr"] for r in per_task[tid]))
        pass_pow_k = sum(1 for tid in complete_tasks if all(r["dsr"] for r in per_task[tid]))
        majority = sum(1 for tid in complete_tasks if sum(1 for r in per_task[tid] if r["dsr"]) >= (k // 2 + 1))
        unanimous = sum(
            1
            for tid in complete_tasks
            if all(r["dsr"] for r in per_task[tid]) or not any(r["dsr"] for r in per_task[tid])
        )

        # Quadrant breakdown
        by_q: Dict[str, Any] = {}
        for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
            q_tids = [tid for tid in complete_tasks if per_task[tid][0]["quadrant"] == q]
            if not q_tids:
                continue
            q_eps = [r for tid in q_tids for r in per_task[tid]]
            q_dsr = sum(1 for r in q_eps if r["dsr"])
            q_raw = sum(1 for r in q_eps if r["raw"])
            q_p3 = sum(1 for tid in q_tids if any(r["dsr"] for r in per_task[tid]))
            q_pow3 = sum(1 for tid in q_tids if all(r["dsr"] for r in per_task[tid]))
            by_q[q] = {
                "n_tasks": len(q_tids),
                "n_episodes": len(q_eps),
                "pass_at_1_pct": round(100.0 * q_dsr / len(q_eps), 1),
                "raw_pct": round(100.0 * q_raw / len(q_eps), 1),
                "pass_at_k_pct": round(100.0 * q_p3 / len(q_tids), 1),
                "pass_pow_k_pct": round(100.0 * q_pow3 / len(q_tids), 1),
            }

        models_out.append(
            {
                "model": model,
                "k_trials": k,
                "n_complete_tasks": n_tasks,
                "n_expected_tasks": len(tids),
                "n_episodes": n_eps,
                "missing_episodes": missing,
                "error_episodes": errors,
                "per_trial_dsr_pct": per_trial_dsr,
                "pass_at_1_pct": round(100.0 * total_dsr / n_eps, 1),
                "trial_sd_pp": round(sd_t, 2),
                "pooled_wilson_95_ci": wilson_ci(total_dsr, n_eps),
                "raw_pct": round(100.0 * total_raw / n_eps, 1),
                "scissor_gap_pp": round(100.0 * (total_raw - total_dsr) / n_eps, 1),
                "mean_apr_pct": round(mean_apr, 1),
                f"pass_at_{k}_pct": round(100.0 * pass_at_k / n_tasks, 1),
                f"pass_pow_{k}_pct": round(100.0 * pass_pow_k / n_tasks, 1),
                "majority_vote_pct": round(100.0 * majority / n_tasks, 1),
                "unanimous_agreement_pct": round(100.0 * unanimous / n_tasks, 1),
                "est_total_cost_usd": round(sum(r["cost_usd"] for r in all_eps), 2),
                "by_quadrant": by_q,
                "per_task_passes": {
                    tid: sum(1 for r in per_task[tid] if r["dsr"]) for tid in complete_tasks
                },
            }
        )

    models_out.sort(key=lambda r: (-r["pass_at_1_pct"], -r[f"pass_pow_{k}_pct"], r["model"]))
    out = {
        "benchmark": "mobileharbor-frontier-lite@2.3",
        "n_tasks": len(tids),
        "k_trials": k,
        "models": models_out,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.out_json}", flush=True)
    for m in models_out:
        print(
            f"  {m['model']:20s} tasks={m['n_complete_tasks']:2d}/{m['n_expected_tasks']} "
            f"pass@1={m['pass_at_1_pct']:5.1f}% (CI {m['pooled_wilson_95_ci']}, SD={m['trial_sd_pp']:.2f}pp) "
            f"pass@{k}={m[f'pass_at_{k}_pct']:5.1f}% pass^{k}={m[f'pass_pow_{k}_pct']:5.1f}% "
            f"unanimous={m['unanimous_agreement_pct']:5.1f}% trials={m['per_trial_dsr_pct']}",
            flush=True,
        )


if __name__ == "__main__":
    main()
