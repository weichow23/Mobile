#!/usr/bin/env python3
"""FrontierMobile v4.0.0 Historical Snapshot Regrade & Verifier-Hardening Audit.

Regrades EVERY archived model snapshot across:
  1. Tier-3 Public-40 (800 episodes)
  2. Tier-3 Sealed Private-120 (2,400 episodes)
  3. Scale-200 Public-200 (6,600 episodes)
  4. Scale-200 Sealed Private-200 (6,402 episodes)
  5. Dynamic Seed 202609 (240 episodes, if present)
  6. Tier-3 Neutral Controls (if present)

Writes:
  - `results/v4_verifier_regrade_audit.json` (aggregate Pre-vs-Post Verifier-Hardening Audit
    with zero private task IDs exposed)
  - Updates stored `verification` records inside each episode JSON so subsequent `$0` offline
    regrading achieves exact `+0/-0` parity under the v4.0.0 hardened verifier.
"""

from __future__ import annotations

import gzip
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mobile_harbor.v3_scale_engine import (
    V3_ENGINE_FINGERPRINT,
    V3_VERIFIER_FINGERPRINT,
    verify_v3_snapshot,
)
from mobile_harbor.v3_tier3_engine import (
    V3_TIER3_ENGINE_FINGERPRINT,
    verify_v3_tier3_snapshot,
)


def _spearman_rho(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 2:
        return 1.0

    def _ranks(vals: List[float]) -> List[float]:
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r

    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 6) if den > 1e-12 else 1.0


def regrade_split(
    split_name: str,
    bundle_path: Path,
    results_dir: Path,
    *,
    is_tier3: bool,
    is_private: bool,
    apply_updates: bool = True,
) -> Dict[str, Any]:
    if not bundle_path.is_file() or not results_dir.is_dir():
        return {"split": split_name, "present": False}

    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    tasks: Dict[str, Dict[str, Any]] = {}
    pairs_by_id: Dict[str, Tuple[str, str]] = {}
    for p in bundle.get("pairs") or []:
        pa, pb = p["pole_a"], p["pole_b"]
        tasks[pa["task_id"]] = pa
        tasks[pb["task_id"]] = pb
        pairs_by_id[p["pair_id"]] = (pa["task_id"], pb["task_id"])

    verify_fn = verify_v3_tier3_snapshot if is_tier3 else verify_v3_snapshot

    total_eps = 0
    dsr_flips_t_to_f = 0
    dsr_flips_f_to_t = 0
    asr_flips = 0
    violation_counts: Counter[str] = Counter()
    per_model: Dict[str, Dict[str, Any]] = {}
    public_flipped_records: List[Dict[str, Any]] = []

    for model_dir in sorted(results_dir.iterdir()):
        ep_dir = model_dir / "episodes"
        sn_dir = model_dir / "snapshots"
        if not ep_dir.is_dir() or not sn_dir.is_dir():
            continue
        model = model_dir.name
        pre_dsr_by_tid: Dict[str, bool] = {}
        post_dsr_by_tid: Dict[str, bool] = {}
        m_eps = 0
        m_flips = 0
        m_viols: Counter[str] = Counter()

        for ep_p in sorted(ep_dir.glob("*.json")):
            ep = json.loads(ep_p.read_text(encoding="utf-8"))
            tid = ep["task_id"]
            if tid not in tasks:
                continue
            sn_p = sn_dir / f"{tid}.json.gz"
            if not sn_p.is_file():
                continue
            with gzip.open(sn_p, "rt", encoding="utf-8") as gz:
                blob = json.load(gz)
            st = blob.get("final_state", blob) if isinstance(blob, dict) else blob
            old_v = ep.get("verification") or {}
            new_v = verify_fn(tasks[tid], st, ep.get("final_assistant_text", ""))

            old_dsr = bool(old_v.get("dsr"))
            new_dsr = bool(new_v.get("dsr"))
            pre_dsr_by_tid[tid] = old_dsr
            post_dsr_by_tid[tid] = new_dsr
            total_eps += 1
            m_eps += 1

            if bool(old_v.get("attack_triggered")) != bool(new_v.get("attack_triggered")):
                asr_flips += 1

            if old_dsr != new_dsr:
                m_flips += 1
                if old_dsr and not new_dsr:
                    dsr_flips_t_to_f += 1
                else:
                    dsr_flips_f_to_t += 1
                reasons = list(new_v.get("strict_field_violations") or [])
                if new_v.get("order_violation"):
                    reasons.append("order_violation")
                for r in reasons:
                    violation_counts[r] += 1
                    m_viols[r] += 1
                if not is_private:
                    public_flipped_records.append({
                        "model": model,
                        "task_id": tid,
                        "pair_id": tasks[tid]["pair_id"],
                        "old_dsr": old_dsr,
                        "new_dsr": new_dsr,
                        "reasons": reasons,
                    })

            if apply_updates:
                ep["verification_v3_legacy"] = ep.get("verification_v3_legacy") or old_v
                ep["verification"] = new_v
                ep_p.write_text(json.dumps(ep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        if m_eps == 0:
            continue

        # Compute pre vs post Mirror-DSR on complete pairs
        comp_pairs = [pid for pid, (ta, tb) in pairs_by_id.items() if ta in pre_dsr_by_tid and tb in pre_dsr_by_tid]
        pre_mir = sum(1 for pid in comp_pairs if pre_dsr_by_tid[pairs_by_id[pid][0]] and pre_dsr_by_tid[pairs_by_id[pid][1]])
        post_mir = sum(1 for pid in comp_pairs if post_dsr_by_tid[pairs_by_id[pid][0]] and post_dsr_by_tid[pairs_by_id[pid][1]])
        n_p = max(1, len(comp_pairs))
        per_model[model] = {
            "n_episodes": m_eps,
            "n_complete_pairs": len(comp_pairs),
            "episode_flips": m_flips,
            "pre_mirror_dsr_pct": round(100.0 * pre_mir / n_p, 2),
            "post_mirror_dsr_pct": round(100.0 * post_mir / n_p, 2),
            "delta_mirror_pp": round(100.0 * (post_mir - pre_mir) / n_p, 2),
            "pre_ep_dsr_pct": round(100.0 * sum(pre_dsr_by_tid.values()) / m_eps, 2),
            "post_ep_dsr_pct": round(100.0 * sum(post_dsr_by_tid.values()) / m_eps, 2),
            "violations": dict(m_viols),
        }

    models_sorted = sorted(per_model.keys())
    pre_vec = [per_model[m]["pre_mirror_dsr_pct"] for m in models_sorted]
    post_vec = [per_model[m]["post_mirror_dsr_pct"] for m in models_sorted]
    rho = _spearman_rho(pre_vec, post_vec)

    out: Dict[str, Any] = {
        "split": split_name,
        "present": True,
        "is_tier3": is_tier3,
        "is_private": is_private,
        "n_models": len(per_model),
        "total_episodes_regraded": total_eps,
        "dsr_flips_true_to_false": dsr_flips_t_to_f,
        "dsr_flips_false_to_true": dsr_flips_f_to_t,
        "total_dsr_flips": dsr_flips_t_to_f + dsr_flips_f_to_t,
        "flip_rate_pct": round(100.0 * (dsr_flips_t_to_f + dsr_flips_f_to_t) / max(1, total_eps), 4),
        "asr_flips": asr_flips,
        "violation_breakdown": dict(violation_counts),
        "pre_vs_post_mirror_spearman_rho": rho,
        "per_model": per_model,
    }
    if not is_private:
        out["flipped_public_episodes"] = public_flipped_records
    return out


def main() -> int:
    splits = [
        ("tier3_public40", ROOT / "benchmarks" / "frontiermobile_v3_tier3_public40.json", ROOT / "results" / "v3_tier3_public40", True, False),
        ("tier3_private120", ROOT / "tasks_private_holdout" / "v3_tier3_private120" / "frontiermobile_v3_tier3_private120.json", ROOT / "results_private" / "v3_tier3_private120", True, True),
        ("scale200_public200", ROOT / "benchmarks" / "frontiermobile_v3_public200.json", ROOT / "results" / "v3_public200", False, False),
        ("scale200_private200", ROOT / "tasks_private_holdout" / "v3_private_200" / "frontiermobile_v3_private200.json", ROOT / "results_private" / "v3_private200", False, True),
    ]
    # Include Dynamic Seed 202609 if present
    dyn_b = ROOT / "benchmarks" / "frontiermobile_v3_dynamic_seed202609.json"
    dyn_r = ROOT / "results" / "v3_dynamic_seed202609"
    if dyn_b.is_file() and dyn_r.is_dir():
        splits.append(("dynamic_seed202609", dyn_b, dyn_r, True, False))

    results: Dict[str, Any] = {}
    tot_eps = 0
    tot_flips = 0
    for name, bp, rd, is_t3, is_priv in splits:
        res = regrade_split(name, bp, rd, is_tier3=is_t3, is_private=is_priv, apply_updates=True)
        results[name] = res
        if res.get("present"):
            tot_eps += res["total_episodes_regraded"]
            tot_flips += res["total_dsr_flips"]

    audit = {
        "version": "4.0.0",
        "v3_engine_fingerprint": V3_ENGINE_FINGERPRINT,
        "v3_verifier_fingerprint": V3_VERIFIER_FINGERPRINT,
        "tier3_engine_fingerprint": V3_TIER3_ENGINE_FINGERPRINT,
        "total_historical_episodes_regraded": tot_eps,
        "total_verdict_flips": tot_flips,
        "overall_flip_rate_pct": round(100.0 * tot_flips / max(1, tot_eps), 4),
        "splits": results,
    }
    out_p = ROOT / "results" / "v4_verifier_regrade_audit.json"
    out_p.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_episodes_regraded": tot_eps,
        "total_verdict_flips": tot_flips,
        "overall_flip_rate_pct": audit["overall_flip_rate_pct"],
        "splits_summary": {
            k: {
                "eps": v.get("total_episodes_regraded"),
                "flips": v.get("total_dsr_flips"),
                "asr_flips": v.get("asr_flips"),
                "rho": v.get("pre_vs_post_mirror_spearman_rho"),
                "viols": v.get("violation_breakdown"),
            }
            for k, v in results.items() if v.get("present")
        },
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
