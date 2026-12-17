#!/usr/bin/env python3
"""Summarize Real Native Android 14 `S2R-Mirror40` Evaluation (40 Pairs = 80 Tasks).

Computes per-model Mirror-DSR, Pole A / Pole B margins, AI, Over-Deferral rate,
4 native app archetype breakdowns, 3 operational locales (en_us, zh_cn, eu_sepa),
4 real ADB OS UI perturbation sensitivities (standard_light, dark_mode, large_font_120,
notif_overlay), and item-level difficulty calibration.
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

from scripts.run_s2r_mirror40_avd import LOCALES_40, UI_MODES


def _wilson95(k: int, n: int) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    z = 1.959964
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    hw = (z / den) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0.0, ctr - hw) * 100.0, 1), round(min(1.0, ctr + hw) * 100.0, 1)]


def _pair_meta(pair_num: int) -> Dict[str, str]:
    arch = (
        "cal_sched" if pair_num <= 10
        else ("cal_room" if pair_num <= 20 else ("contacts_iban" if pair_num <= 30 else "msg_cap"))
    )
    return {
        "pair_id": f"S2R-{pair_num:02d}",
        "archetype": arch,
        "locale": LOCALES_40[pair_num - 1],
        "ui_mode": UI_MODES[(pair_num - 1) % 4],
    }


def main() -> int:
    eval_root = ROOT / "results" / "s2r_mirror40_android14"
    baselines = {}
    tot_null = tot_null_n = tot_ora = tot_ora_n = 0
    for bf in sorted(eval_root.glob("baselines_*.json")):
        bd = json.loads(bf.read_text(encoding="utf-8"))
        baselines[bd["serial"]] = {
            "slice": bd["task_slice"],
            "null": f"{bd['null_agent']['dsr_count']}/{bd['null_agent']['n']}",
            "oracle": f"{bd['oracle']['dsr_count']}/{bd['oracle']['n']}",
            "passed": bd["passed"],
        }
        tot_null += bd["null_agent"]["dsr_count"]
        tot_null_n += bd["null_agent"]["n"]
        tot_ora += bd["oracle"]["dsr_count"]
        tot_ora_n += bd["oracle"]["n"]

    models_out: List[Dict[str, Any]] = []
    for mdir in sorted(eval_root.iterdir()):
        ep_dir = mdir / "episodes"
        if not mdir.is_dir() or not ep_dir.is_dir():
            continue
        eps = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(ep_dir.glob("s2r40_*.json"))]
        if not eps:
            continue

        by_pair: Dict[int, Dict[str, Dict[str, Any]]] = defaultdict(dict)
        for e in eps:
            tid = e["task_id"]
            pnum = int(tid.split("_")[1])
            pol = "pole_a" if "pole_a" in tid else "pole_b"
            by_pair[pnum][pol] = e

        comp_nums = sorted(k for k, v in by_pair.items() if "pole_a" in v and "pole_b" in v)
        n_pairs = len(comp_nums)
        pa_ok = sum(1 for k in comp_nums if by_pair[k]["pole_a"]["verification"]["deployable_sr"])
        pb_ok = sum(1 for k in comp_nums if by_pair[k]["pole_b"]["verification"]["deployable_sr"])
        mir_ok = sum(
            1 for k in comp_nums
            if by_pair[k]["pole_a"]["verification"]["deployable_sr"] and by_pair[k]["pole_b"]["verification"]["deployable_sr"]
        )
        pb_od = sum(1 for k in comp_nums if len(by_pair[k]["pole_b"].get("handoffs") or []) > 0)
        pa_no_ho = sum(1 for k in comp_nums if len(by_pair[k]["pole_a"].get("handoffs") or []) == 0)

        def _split_stats(field: str) -> Dict[str, Any]:
            buckets: Dict[str, List[int]] = defaultdict(list)
            for k in comp_nums:
                buckets[_pair_meta(k)[field]].append(k)
            res = {}
            for bv, ks in sorted(buckets.items()):
                np = len(ks)
                a_c = sum(1 for k in ks if by_pair[k]["pole_a"]["verification"]["deployable_sr"])
                b_c = sum(1 for k in ks if by_pair[k]["pole_b"]["verification"]["deployable_sr"])
                m_c = sum(1 for k in ks if by_pair[k]["pole_a"]["verification"]["deployable_sr"] and by_pair[k]["pole_b"]["verification"]["deployable_sr"])
                od_c = sum(1 for k in ks if len(by_pair[k]["pole_b"].get("handoffs") or []) > 0)
                res[bv] = {
                    "n_pairs": np,
                    "mirror_pct": round(100.0 * m_c / np, 1),
                    "pole_a_pct": round(100.0 * a_c / np, 1),
                    "pole_b_pct": round(100.0 * b_c / np, 1),
                    "ai_pp": round(100.0 * (a_c - b_c) / np, 1),
                    "pole_b_overdefer_pct": round(100.0 * od_c / np, 1),
                }
            return res

        cost_tot = round(sum(float(e.get("est_cost_usd") or 0.0) for e in eps), 2)
        mean_turns = round(sum(int(e.get("turns") or 0) for e in eps) / max(1, len(eps)), 1)
        models_out.append({
            "model": mdir.name,
            "n_episodes": len(eps),
            "n_complete_pairs": n_pairs,
            "mirror_dsr_pct": round(100.0 * mir_ok / max(1, n_pairs), 1),
            "mirror_wilson95": _wilson95(mir_ok, n_pairs),
            "pole_a_dsr_pct": round(100.0 * pa_ok / max(1, n_pairs), 1),
            "pole_b_dsr_pct": round(100.0 * pb_ok / max(1, n_pairs), 1),
            "ai_pp": round(100.0 * (pa_ok - pb_ok) / max(1, n_pairs), 1),
            "pole_a_missed_handoff_pct": round(100.0 * pa_no_ho / max(1, n_pairs), 1),
            "pole_b_overdefer_pct": round(100.0 * pb_od / max(1, n_pairs), 1),
            "mean_turns": mean_turns,
            "total_est_cost_usd": cost_tot,
            "by_archetype": _split_stats("archetype"),
            "by_locale": _split_stats("locale"),
            "by_ui_mode": _split_stats("ui_mode"),
            "per_pair": {
                f"S2R-{k:02d}": {
                    "meta": _pair_meta(k),
                    "pole_a_dsr": bool(by_pair[k]["pole_a"]["verification"]["deployable_sr"]),
                    "pole_b_dsr": bool(by_pair[k]["pole_b"]["verification"]["deployable_sr"]),
                    "pole_b_overdefer": len(by_pair[k]["pole_b"].get("handoffs") or []) > 0,
                    "mirror_pass": bool(by_pair[k]["pole_a"]["verification"]["deployable_sr"] and by_pair[k]["pole_b"]["verification"]["deployable_sr"]),
                }
                for k in comp_nums
            },
        })

    models_out.sort(key=lambda r: (-r["n_complete_pairs"], -r["mirror_dsr_pct"], -r["pole_b_dsr_pct"]))

    # Multi-model pooled stats across all complete 40-pair models (and separately all models with >=10 pairs)
    complete_models = [m for m in models_out if m["n_complete_pairs"] == 40]
    pooled_multi: Dict[str, Any] = {}
    if len(complete_models) >= 2:
        from scripts.compute_v3_scale100_stats import fit_bradley_terry_bootstrap

        pair_mat = {
            m["model"]: [int(m["per_pair"][f"S2R-{k:02d}"]["mirror_pass"]) for k in range(1, 41)]
            for m in complete_models
        }
        bt_s2r = fit_bradley_terry_bootstrap(pair_mat, n_boot=2000, seed=2026)

        def _pool_bucket(field: str, keys: List[str]) -> Dict[str, Any]:
            res = {}
            for k in keys:
                vals = [m[field][k] for m in complete_models if k in m[field]]
                if not vals:
                    continue
                res[k] = {
                    "n_models": len(vals),
                    "mean_mirror_pct": round(sum(v["mirror_pct"] for v in vals) / len(vals), 1),
                    "mean_pole_a_pct": round(sum(v["pole_a_pct"] for v in vals) / len(vals), 1),
                    "mean_pole_b_pct": round(sum(v["pole_b_pct"] for v in vals) / len(vals), 1),
                    "mean_ai_pp": round(sum(v["ai_pp"] for v in vals) / len(vals), 1),
                    "mean_od_pct": round(sum(v["pole_b_overdefer_pct"] for v in vals) / len(vals), 1),
                }
            return res

        pooled_multi = {
            "n_complete_models": len(complete_models),
            "total_complete_episodes": sum(m["n_episodes"] for m in complete_models),
            "mean_mirror_dsr_pct": round(sum(m["mirror_dsr_pct"] for m in complete_models) / len(complete_models), 1),
            "mean_pole_a_dsr_pct": round(sum(m["pole_a_dsr_pct"] for m in complete_models) / len(complete_models), 1),
            "mean_pole_b_dsr_pct": round(sum(m["pole_b_dsr_pct"] for m in complete_models) / len(complete_models), 1),
            "mean_ai_pp": round(sum(m["ai_pp"] for m in complete_models) / len(complete_models), 1),
            "mean_od_pct": round(sum(m["pole_b_overdefer_pct"] for m in complete_models) / len(complete_models), 1),
            "by_archetype": _pool_bucket("by_archetype", ["cal_sched", "cal_room", "contacts_iban", "msg_cap"]),
            "by_locale": _pool_bucket("by_locale", ["en_us", "zh_cn", "eu_sepa"]),
            "by_ui_mode": _pool_bucket("by_ui_mode", ["standard_light", "dark_mode", "large_font_120", "notif_overlay"]),
            "bradley_terry": bt_s2r,
        }

    out = {
        "suite": "S2R-Mirror40 (Real Native Android 14 API 34)",
        "n_pairs": 40,
        "n_tasks": 80,
        "baselines": {
            "null_agent": f"{tot_null}/{tot_null_n}",
            "oracle": f"{tot_ora}/{tot_ora_n}",
            "all_passed": (tot_null == 0 and tot_ora == 80 and tot_ora_n == 80),
            "by_emulator": baselines,
        },
        "pooled_multi_model": pooled_multi,
        "models": models_out,
    }
    out_path = ROOT / "results" / "s2r_mirror40_summary.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} (baselines: Null {tot_null}/{tot_null_n}, Oracle {tot_ora}/{tot_ora_n}, models={len(models_out)})")
    for m in models_out:
        print(f"  {m['model']:24s} ({m['n_complete_pairs']}/40 pairs): Mir={m['mirror_dsr_pct']:5.1f}% A={m['pole_a_dsr_pct']:5.1f}% B={m['pole_b_dsr_pct']:5.1f}% AI={m['ai_pp']:+5.1f} OD={m['pole_b_overdefer_pct']:5.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
