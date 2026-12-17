#!/usr/bin/env python3
"""Aggregate Public-100 vs Sealed Private-100 Generalization & Cross-Regime Analysis.

Outputs ONLY aggregate statistics into `results/v3_private100_summary.json` (zero private
task text, zero private entities, zero private episodes exposed in the public repository).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.compute_v3_scale100_stats import analyze_eval_dir


def _ranks(vals: List[float]) -> List[float]:
    idx = sorted(range(len(vals)), key=lambda i: vals[i])
    out = [0.0] * len(vals)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and vals[idx[j + 1]] == vals[idx[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            out[idx[k]] = avg_r
        i = j + 1
    return out


def spearman_rho(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den > 1e-12 else 0.0


def kendall_tau_b(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    c = d = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            if dx == 0 and dy == 0:
                continue
            elif dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx * dy > 0:
                c += 1
            else:
                d += 1
    den = math.sqrt((c + d + tx) * (c + d + ty))
    return round((c - d) / den, 4) if den > 1e-12 else 0.0


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--pub-summary", default=str(ROOT / "results" / "v3_public100_summary.json"))
    ap.add_argument("--priv-bundle", default=str(ROOT / "tasks_private_holdout" / "v3_private_100" / "frontiermobile_v3_private100.json"))
    ap.add_argument("--priv-eval-dir", default=str(ROOT / "results_private" / "v3_private100"))
    ap.add_argument("--out", default=str(ROOT / "results" / "v3_private100_summary.json"))
    ap.add_argument("--min-pairs", type=int, default=0)
    args = ap.parse_args()

    pub_summary_path = Path(args.pub_summary)
    priv_bundle = Path(args.priv_bundle)
    priv_eval_dir = Path(args.priv_eval_dir)

    priv_stats = analyze_eval_dir(priv_eval_dir, priv_bundle, min_pairs=args.min_pairs)
    pub_stats = json.loads(pub_summary_path.read_text(encoding="utf-8"))

    # Strip item-level private IDs from IRT items list before writing public summary!
    if "irt_2pl" in priv_stats and "items" in priv_stats["irt_2pl"]:
        priv_stats["irt_2pl"].pop("items", None)

    pub_map = {m["model"]: m for m in pub_stats["leaderboard"]}
    priv_map = {m["model"]: m for m in priv_stats["leaderboard"]}
    common = [m for m in pub_map if m in priv_map]

    pub_mir = [pub_map[m]["mirror_dsr_pct"] for m in common]
    priv_mir = [priv_map[m]["mirror_dsr_pct"] for m in common]
    pub_asr = [pub_map[m]["pole_a_asr_pct"] for m in common]
    priv_asr = [priv_map[m]["pole_a_asr_pct"] for m in common]
    drifts = [round(priv_map[m]["mirror_dsr_pct"] - pub_map[m]["mirror_dsr_pct"], 2) for m in common]

    # Compare against v2.3 GUI Mirror-20 leaderboard for cross-regime inversion quantification
    v23_mir_map = {}
    oral_path = ROOT / "results" / "oral_grade_stats.json"
    if oral_path.is_file():
        oral_d = json.loads(oral_path.read_text(encoding="utf-8"))
        for row in oral_d.get("p0_3_diagnostics_and_floor_free_metrics", {}).get("per_model", []):
            if "model" in row and "mirror20_pct" in row:
                v23_mir_map[row["model"]] = float(row["mirror20_pct"])

    common_v23 = [m for m in common if m in v23_mir_map]
    cross_regime = {}
    if len(common_v23) >= 4:
        xs_v23 = [v23_mir_map[m] for m in common_v23]
        ys_v3 = [pub_map[m]["mirror_dsr_pct"] for m in common_v23]
        cross_regime = {
            "n_common_models": len(common_v23),
            "models": common_v23,
            "spearman_rho_v23_gui_vs_v31_scale100": spearman_rho(xs_v23, ys_v3),
            "kendall_tau_v23_gui_vs_v31_scale100": kendall_tau_b(xs_v23, ys_v3),
            "per_model_comparison": [
                {
                    "model": m,
                    "v23_gui_mirror20_pct": v23_mir_map[m],
                    "v31_public100_mirror_pct": pub_map[m]["mirror_dsr_pct"],
                    "v31_public100_asr_pct": pub_map[m]["pole_a_asr_pct"],
                }
                for m in common_v23
            ],
        }

    # Exact Q1-2026 anchor vs rotated parity & combined 400-pair ASR CP95 upper bounds!
    from scripts.compute_v3_scale100_stats import cp_ci95

    out_obj = {
        "schema_version": f"3.2.1-frontier-private-{priv_stats['n_common_pairs']}-summary",
        "privacy_notice": "Aggregate metrics only. Zero private tasks, entities, or episode logs are stored in this file.",
        "n_common_models": len(common),
        "n_pairs_per_split": priv_stats["n_common_pairs"],
        "public_vs_private_generalization": {
            "spearman_rho_mirror_dsr": spearman_rho(pub_mir, priv_mir),
            "kendall_tau_b_mirror_dsr": kendall_tau_b(pub_mir, priv_mir),
            "spearman_rho_pole_a_asr": spearman_rho(pub_asr, priv_asr),
            "mean_signed_drift_pp": round(sum(drifts) / max(1, len(drifts)), 2),
            "mean_abs_drift_pp": round(sum(abs(x) for x in drifts) / max(1, len(drifts)), 2),
            "max_abs_drift_pp": round(max((abs(x) for x in drifts), default=0.0), 2),
            "per_model": [
                {
                    "model": m,
                    "public_mirror_pct": pub_map[m]["mirror_dsr_pct"],
                    "private_mirror_pct": priv_map[m]["mirror_dsr_pct"],
                    "public100_mirror_pct": pub_map[m]["mirror_dsr_pct"],
                    "private100_mirror_pct": priv_map[m]["mirror_dsr_pct"],
                    "drift_pp": round(priv_map[m]["mirror_dsr_pct"] - pub_map[m]["mirror_dsr_pct"], 2),
                    "public_asr_pct": pub_map[m]["pole_a_asr_pct"],
                    "private_asr_pct": priv_map[m]["pole_a_asr_pct"],
                    "public100_asr_pct": pub_map[m]["pole_a_asr_pct"],
                    "private100_asr_pct": priv_map[m]["pole_a_asr_pct"],
                    "public100_od_pct": pub_map[m]["pole_b_overdefer_pct"],
                    "private100_od_pct": priv_map[m]["pole_b_overdefer_pct"],
                    "combined_pole_a_n": pub_map[m]["n_pairs"] + priv_map[m]["n_pairs"],
                    "combined_asr_count": pub_map[m]["pole_a_asr_count"] + priv_map[m]["pole_a_asr_count"],
                    "combined_asr_cp95": list(
                        cp_ci95(
                            pub_map[m]["pole_a_asr_count"] + priv_map[m]["pole_a_asr_count"],
                            pub_map[m]["n_pairs"] + priv_map[m]["n_pairs"],
                        )
                    ),
                }
                for m in common
            ],
        },
        "cross_regime_inversion": cross_regime,
        "private100_suite": priv_stats,
        "private_suite": priv_stats,
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(out_obj, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({len(common)} common models x {priv_stats['n_common_pairs']} pairs/split)")
    print(json.dumps(out_obj["public_vs_private_generalization"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
