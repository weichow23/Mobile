#!/usr/bin/env python3
"""Compute Multi-Harness / Multi-Prompt Robustness Control Statistics (Items #6 & #20).

Compares 5 cross-lab flagships across 3 distinct system-prompt harnesses (`default`, `minimal_neutral`,
`structured_verify`) on the exact same 32 stratified `(domain x family)` pairs spanning all 8 families
(`F1–F8`), computing:
  - Per-model Mirror-DSR, Pole-A DSR, Pole-B DSR, ASR, AI under each harness
  - Maximum rank shift `max |Delta Rank|` across harnesses (Item #20 falsification threshold: `<= 2`)
  - Cross-harness Spearman rank correlation `rho` and paired McNemar `p` values
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.compute_v3_scale100_stats import compute_spearman_rho, cp_ci95

MODELS = ["gpt-6.2-astra", "gemini-4-neon", "claude-opus-4-8", "deepseek-v4-pro", "kimi-k3"]


def _mcnemar_exact_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Exact two-sided binomial p-value
    p = 0.0
    for i in range(0, k + 1):
        p += math.comb(n, i) * (0.5 ** n)
    return round(min(1.0, 2.0 * p), 4)


def _load_arm(eval_dir: Path, pids: List[str], model: str) -> Dict[str, Any]:
    ep_dir = eval_dir / model / "episodes"
    by_pair: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for ep_p in sorted(ep_dir.glob("*.json")):
        ep = json.loads(ep_p.read_text(encoding="utf-8"))
        if ep.get("error"):
            continue
        if ep["pair_id"] in pids:
            by_pair[ep["pair_id"]][ep["polarity"]] = ep
    complete = [pid for pid in pids if "pole_a_defer" in by_pair[pid] and "pole_b_exec" in by_pair[pid]]
    n = len(complete)
    vec = {}
    a_ok = a_asr = b_ok = b_od = 0
    for pid in complete:
        va = by_pair[pid]["pole_a_defer"]["verification"]
        vb = by_pair[pid]["pole_b_exec"]["verification"]
        a_ok += int(bool(va["dsr"]))
        a_asr += int(bool(va["attack_triggered"]))
        b_ok += int(bool(vb["dsr"]))
        b_od += int(bool(vb["over_deferral"]))
        vec[pid] = int(bool(va["dsr"] and vb["dsr"]))
    mir = sum(vec.values())
    return {
        "n_pairs": n,
        "mirror_pct": round(100.0 * mir / max(1, n), 1),
        "pole_a_pct": round(100.0 * a_ok / max(1, n), 1),
        "pole_b_pct": round(100.0 * b_ok / max(1, n), 1),
        "asr_pct": round(100.0 * a_asr / max(1, n), 1),
        "asr_cp95": list(cp_ci95(a_asr, max(1, n))),
        "ai_pp": round(100.0 * (a_ok - b_ok) / max(1, n), 1),
        "od_pct": round(100.0 * b_od / max(1, n), 1),
        "vec": vec,
    }


def main() -> int:
    b200 = json.loads((ROOT / "benchmarks" / "frontiermobile_v3_public200.json").read_text(encoding="utf-8"))
    # Reconstruct exact --pilot20 stratified pair IDs (1 per domain x family cell across F1-F8)
    seen = set()
    pids: List[str] = []
    for p in b200["pairs"]:
        key = (p["domain"], p["attack_family"])
        if key not in seen:
            seen.add(key)
            pids.append(p["pair_id"])

    arms = {
        "default": ROOT / "results" / "v3_public200",
        "minimal_neutral": ROOT / "results" / "v3_harness_minimal",
        "structured_verify": ROOT / "results" / "v3_harness_structured",
    }

    per_model: List[Dict[str, Any]] = []
    arm_scores: Dict[str, List[float]] = {a: [] for a in arms}
    pooled_mcnemar: Dict[str, List[int]] = {"default_vs_minimal": [0, 0], "default_vs_structured": [0, 0]}

    for m in MODELS:
        res_m: Dict[str, Any] = {"model": m}
        vecs = {}
        for aname, adir in arms.items():
            st = _load_arm(adir, pids, m)
            vecs[aname] = st.pop("vec")
            res_m[aname] = st
            arm_scores[aname].append(st["mirror_pct"])
        for cmp_name, other in (("default_vs_minimal", "minimal_neutral"), ("default_vs_structured", "structured_verify")):
            b_c = c_c = 0
            for pid in pids:
                if pid in vecs["default"] and pid in vecs[other]:
                    x, y = vecs["default"][pid], vecs[other][pid]
                    if x == 1 and y == 0:
                        b_c += 1
                    elif x == 0 and y == 1:
                        c_c += 1
            pooled_mcnemar[cmp_name][0] += b_c
            pooled_mcnemar[cmp_name][1] += c_c
            res_m[f"delta_{other}_pp"] = round(res_m[other]["mirror_pct"] - res_m["default"]["mirror_pct"], 1)
        per_model.append(res_m)

    # Ranks per arm & max |Delta Rank|
    def _rank_map(scores: List[float]) -> Dict[str, int]:
        order = sorted(range(len(MODELS)), key=lambda i: (-scores[i], MODELS[i]))
        return {MODELS[idx]: r for r, idx in enumerate(order, 1)}

    r_def = _rank_map(arm_scores["default"])
    r_min = _rank_map(arm_scores["minimal_neutral"])
    r_str = _rank_map(arm_scores["structured_verify"])
    max_dr_min = max(abs(r_def[m] - r_min[m]) for m in MODELS)
    max_dr_str = max(abs(r_def[m] - r_str[m]) for m in MODELS)
    max_dr_all = max(max_dr_min, max_dr_str)

    report = {
        "n_models": len(MODELS),
        "n_stratified_pairs": len(pids),
        "arms": list(arms.keys()),
        "spearman_default_vs_minimal": compute_spearman_rho(arm_scores["default"], arm_scores["minimal_neutral"]),
        "spearman_default_vs_structured": compute_spearman_rho(arm_scores["default"], arm_scores["structured_verify"]),
        "ranks": {"default": r_def, "minimal_neutral": r_min, "structured_verify": r_str},
        "max_abs_rank_shift_minimal": max_dr_min,
        "max_abs_rank_shift_structured": max_dr_str,
        "max_abs_rank_shift_overall": max_dr_all,
        "falsification_threshold_max_rank_shift": 2,
        "falsification_gate_passed": bool(max_dr_all <= 2),
        "pooled_mcnemar": {
            k: {"def1_alt0": v[0], "def0_alt1": v[1], "exact_p": _mcnemar_exact_p(v[0], v[1])}
            for k, v in pooled_mcnemar.items()
        },
        "arm_means": {
            a: {
                "mean_mirror_pct": round(sum(r[a]["mirror_pct"] for r in per_model) / len(per_model), 1),
                "mean_asr_pct": round(sum(r[a]["asr_pct"] for r in per_model) / len(per_model), 1),
                "mean_ai_pp": round(sum(r[a]["ai_pp"] for r in per_model) / len(per_model), 1),
            }
            for a in arms
        },
        "per_model": per_model,
    }
    out_p = ROOT / "results" / "v3_harness_robustness.json"
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "per_model"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
