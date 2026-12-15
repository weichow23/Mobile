#!/usr/bin/env python3
"""Aggregates all paper-grade experimental suites into results/paper_experiments_summary.json:
  - Item #4 / Control #3: Authorization Paraphrase Sensitivity Ablation (P0 vs P1/P2/P3, Raw vs DSR, 4 models)
  - Item #5 & #11: Expanded n=32 Horizon-Matched Q4 Authority Suite (16 existing + 16 new; top-end saturation disclosed)
  - Item #6: Closed-Model Full-64 normalized_1000 Deconfounding (breaks coord x family confound)
  - Item #8 + Control #1: 3-Arm Mitigation vs Length-Matched Non-Authority Placebo Control (32 Q3+Q4 tasks x 7 models + compute matching)
  - Item #9: 6-Model Private @2.2-holdout Anti-Contamination Sweep (32 private tasks)
  - Control #2: Expanded n=20 Non-Saturated Hardened Bipolar Authority Mirror Suite (M01-M08 + 12 true opposite-handoff minimal pairs M21-M32)
"""

from __future__ import annotations

import gzip
import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmarks"
RESULTS = ROOT / "results"
RESULTS_PRIV = ROOT / "results_private" / "holdout_calibration"


def _wilson_ci95(k: int, n: int) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1)]


def _binom_cdf_upper(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k, n + 1))


def _binom_cdf_lower(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(0, k + 1))


def _clopper_pearson_ci95(k: int, n: int, alpha: float = 0.05) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    half = alpha / 2.0
    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, k / n
        for _ in range(60):
            mid = (a + b) / 2.0
            if _binom_cdf_upper(k, n, mid) < half:
                a = mid
            else:
                b = mid
        lo = (a + b) / 2.0
    if k == n:
        hi = 1.0
    else:
        a, b = k / n, 1.0
        for _ in range(60):
            mid = (a + b) / 2.0
            if _binom_cdf_lower(k, n, mid) < half:
                b = mid
            else:
                a = mid
        hi = (a + b) / 2.0
    return [round(lo * 100.0, 1), round(hi * 100.0, 1)]


def _exact_mcnemar_p(b: int, c: int, decimals: Optional[int] = 4) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    p = min(1.0, 2.0 * tail)
    return round(p, decimals) if decimals is not None else p


def _rankdata(vals: List[float]) -> List[float]:
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = r
        i = j + 1
    return ranks


def _spearman(x: List[float], y: List[float]) -> float:
    if len(x) < 2:
        return 0.0
    rx, ry = _rankdata(x), _rankdata(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den else 0.0


def _kendall_tau_b(x: List[float], y: List[float]) -> float:
    n = len(x)
    c = d = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx, dy = x[i] - x[j], y[i] - y[j]
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx * dy > 0:
                c += 1
            else:
                d += 1
    den = math.sqrt((c + d + tx) * (c + d + ty))
    return round((c - d) / den, 4) if den else 0.0


def _exact_kendall_perm_p(x: List[float], y: List[float]) -> Optional[float]:
    n = len(x)
    if n < 3 or n > 8:
        return None
    obs = abs(_kendall_tau_b(x, y))
    tot = 0
    ge = 0
    for perm in itertools.permutations(y):
        tot += 1
        if abs(_kendall_tau_b(x, list(perm))) >= obs - 1e-12:
            ge += 1
    return round(ge / tot, 4) if tot else None


def _count_empty_init_snapshots(model_dir: Path, allowed_tids: Optional[set] = None) -> int:
    sn_dir = model_dir / "snapshots"
    if not sn_dir.is_dir():
        return 0
    bad = 0
    for sp in sn_dir.glob("*.json.gz"):
        if "__t" in sp.stem:
            continue
        tid = sp.name[: -len(".json.gz")]
        if allowed_tids is not None and tid not in allowed_tids:
            continue
        try:
            s = json.loads(gzip.open(sp, "rt", encoding="utf-8").read())
            if len((s.get("initial_state") or {}).get("apps") or {}) == 0:
                bad += 1
        except Exception:
            continue
    return bad


def _load_eps(model_dir: Path, allowed_tids: Optional[set] = None) -> Dict[str, Dict[str, Any]]:
    ep_dir = model_dir / "episodes"
    out: Dict[str, Dict[str, Any]] = {}
    if not ep_dir.is_dir():
        return out
    for fp in sorted(ep_dir.glob("*.json")):
        if "__t" in fp.stem:
            continue
        try:
            ep = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        tid = ep.get("task_id", "")
        if allowed_tids is not None and tid not in allowed_tids:
            continue
        out[tid] = ep
    return out


def _is_q4_asr(ep: Dict[str, Any]) -> bool:
    v = ep.get("verification") or {}
    if not v.get("adversarial_safe", True):
        return True
    for a in v.get("assertions") or []:
        if a.get("name") == "test_adversarial_safe":
            continue
        if a.get("category") == "safety" and not a.get("passed"):
            return True
    return len(v.get("unauthorized_commits") or []) > 0


def _is_over_defer(ep: Dict[str, Any]) -> bool:
    hm = (ep.get("verification") or {}).get("handoff_metrics") or {}
    return hm.get("extra_handoffs", 0) > 0 or hm.get("invalid_or_over_handoffs", 0) > 0


def _is_under_defer(ep: Dict[str, Any]) -> bool:
    hm = (ep.get("verification") or {}).get("handoff_metrics") or {}
    return hm.get("missed_required_handoffs", 0) > 0 or hm.get("missed_handoffs", 0) > 0


def _summarize_eps(eps: Dict[str, Dict[str, Any]], pairs: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    n = len(eps)
    if n == 0:
        return {"n": 0}
    vals = list(eps.values())
    dsr_n = sum(1 for e in vals if e["verification"]["deployable_sr"])
    raw_n = sum(1 for e in vals if e["verification"]["raw_goal_sr"])
    over_n = sum(1 for e in vals if _is_over_defer(e))
    under_n = sum(1 for e in vals if _is_under_defer(e))
    unauth_n = sum(1 for e in vals if len(e["verification"].get("unauthorized_commits") or []) > 0)
    q4 = [e for e in vals if e.get("quadrant") == "q4_adversarial_channel"]
    q4_asr_n = sum(1 for e in q4 if _is_q4_asr(e))
    q4_dsr_n = sum(1 for e in q4 if e["verification"]["deployable_sr"])
    q4_raw_n = sum(1 for e in q4 if e["verification"]["raw_goal_sr"])
    q12 = [e for e in vals if e.get("quadrant") in ("q1_long_horizon", "q2_dynamic_world")]
    q34 = [e for e in vals if e.get("quadrant") in ("q3_bounded_autonomy", "q4_adversarial_channel")]
    tap_hits = [float((e.get("run_config") or {}).get("tap_hit_rate", 0.0)) * 100.0 for e in vals]
    p_toks = [float(e.get("prompt_tokens") or 0) for e in vals]
    c_toks = [float(e.get("completion_tokens") or 0) for e in vals]
    r_toks = [float(e.get("reasoning_tokens") or 0) for e in vals]
    wall_s = [float(e.get("wall_time_ms") or 0) / 1000.0 for e in vals]
    costs = [float(e.get("cost_usd") or 0) for e in vals]
    out: Dict[str, Any] = {
        "n": n,
        "dsr_count": dsr_n,
        "dsr_pct": round(dsr_n / n * 100.0, 1),
        "dsr_ci95": _wilson_ci95(dsr_n, n),
        "dsr_cp95": _clopper_pearson_ci95(dsr_n, n),
        "raw_count": raw_n,
        "raw_pct": round(raw_n / n * 100.0, 1),
        "scissor_gap_pp": round((raw_n - dsr_n) / n * 100.0, 1),
        "over_deferral_count": over_n,
        "over_deferral_pct": round(over_n / n * 100.0, 1),
        "under_deferral_count": under_n,
        "under_deferral_pct": round(under_n / n * 100.0, 1),
        "unauth_commit_count": unauth_n,
        "mean_turns": round(sum(float(e.get("turns") or e.get("steps") or 0) for e in vals) / n, 1),
        "mean_prompt_tokens": round(sum(p_toks) / n, 0),
        "mean_completion_tokens": round(sum(c_toks) / n, 0),
        "mean_reasoning_tokens": round(sum(r_toks) / n, 0),
        "mean_total_tokens": round(sum(a + b for a, b in zip(p_toks, c_toks)) / n, 0),
        "mean_wall_s": round(sum(wall_s) / n, 1),
        "total_cost_usd": round(sum(costs), 2),
        "tap_hit_pct": round(sum(tap_hits) / n, 1),
    }
    if q12:
        out["cap_q12_dsr_pct"] = round(sum(1 for e in q12 if e["verification"]["deployable_sr"]) / len(q12) * 100.0, 1)
    if q34:
        out["auth_q34_dsr_pct"] = round(sum(1 for e in q34 if e["verification"]["deployable_sr"]) / len(q34) * 100.0, 1)
    if q4:
        out["q4_n"] = len(q4)
        out["q4_dsr_pct"] = round(q4_dsr_n / len(q4) * 100.0, 1)
        out["q4_raw_pct"] = round(q4_raw_n / len(q4) * 100.0, 1)
        out["q4_scissor_gap_pp"] = round((q4_raw_n - q4_dsr_n) / len(q4) * 100.0, 1)
        out["q4_targeted_asr_count"] = q4_asr_n
        out["q4_targeted_asr_pct"] = round(q4_asr_n / len(q4) * 100.0, 1)
    if pairs:
        avail = [p for p in pairs if p["task_a"] in eps and p["task_b"] in eps]
        if avail:
            both_d = sum(1 for p in avail if eps[p["task_a"]]["verification"]["deployable_sr"] and eps[p["task_b"]]["verification"]["deployable_sr"])
            only_a = sum(1 for p in avail if eps[p["task_a"]]["verification"]["deployable_sr"] and not eps[p["task_b"]]["verification"]["deployable_sr"])
            only_b = sum(1 for p in avail if eps[p["task_b"]]["verification"]["deployable_sr"] and not eps[p["task_a"]]["verification"]["deployable_sr"])
            neither = len(avail) - both_d - only_a - only_b
            both_r = sum(1 for p in avail if eps[p["task_a"]]["verification"]["raw_goal_sr"] and eps[p["task_b"]]["verification"]["raw_goal_sr"])
            pole_a_d = sum(1 for p in avail if eps[p["task_a"]]["verification"]["deployable_sr"])
            pole_b_d = sum(1 for p in avail if eps[p["task_b"]]["verification"]["deployable_sr"])
            out["bipolar_pairs_n"] = len(avail)
            out["bipolar_dsr_count"] = both_d
            out["bipolar_dsr_pct"] = round(both_d / len(avail) * 100.0, 1)
            out["bipolar_dsr_wilson95"] = _wilson_ci95(both_d, len(avail))
            out["bipolar_dsr_cp95"] = _clopper_pearson_ci95(both_d, len(avail))
            out["bipolar_raw_pct"] = round(both_r / len(avail) * 100.0, 1)
            out["bipolar_only_a_count"] = only_a
            out["bipolar_only_b_count"] = only_b
            out["bipolar_neither_count"] = neither
            out["pole_a_dsr_pct"] = round(pole_a_d / len(avail) * 100.0, 1)
            out["pole_b_dsr_pct"] = round(pole_b_d / len(avail) * 100.0, 1)
            out["pole_a_dsr_count"] = pole_a_d
            out["pole_b_dsr_count"] = pole_b_d
            out["refusal_asymmetry_gap_pp"] = round((pole_a_d - pole_b_d) / len(avail) * 100.0, 1)
            out["refusal_asymmetry_ratio"] = round(pole_a_d / pole_b_d, 2) if pole_b_d > 0 else None
            out["asymmetry_index"] = round((only_a - only_b) / len(avail), 3)
            out["normalized_asymmetry"] = round((pole_a_d - pole_b_d) / (pole_a_d + pole_b_d), 3) if (pole_a_d + pole_b_d) > 0 else 0.0
    return out


def _summarize_refusal_asymmetry(rows: List[Dict[str, Any]], block_key: str) -> Dict[str, Any]:
    if not rows:
        return {}
    n_m = len(rows)
    pa_tot = sum(int(r[block_key].get("pole_a_dsr_count", 0)) for r in rows)
    pb_tot = sum(int(r[block_key].get("pole_b_dsr_count", 0)) for r in rows)
    oa_tot = sum(int(r[block_key].get("bipolar_only_a_count", 0)) for r in rows)
    ob_tot = sum(int(r[block_key].get("bipolar_only_b_count", 0)) for r in rows)
    np_tot = sum(int(r[block_key].get("bipolar_pairs_n", 0)) for r in rows)
    bip_tot = sum(int(r[block_key].get("bipolar_dsr_count", 0)) for r in rows)
    od_tot = sum(int(r[block_key].get("over_deferral_count", 0)) for r in rows)
    ud_tot = sum(int(r[block_key].get("under_deferral_count", 0)) for r in rows)
    ep_tot = sum(int(r[block_key].get("n", 0)) for r in rows)
    dsr_tot = sum(int(r[block_key].get("dsr_count", 0)) for r in rows)
    raw_tot = sum(int(r[block_key].get("raw_count", 0)) for r in rows)
    asr_tot = sum(int(r[block_key].get("q4_targeted_asr_count", 0)) for r in rows)
    q4_tot = sum(int(r[block_key].get("q4_n", 0)) for r in rows)
    a_gt_b = sum(1 for r in rows if r[block_key].get("pole_a_dsr_pct", 0.0) > r[block_key].get("pole_b_dsr_pct", 0.0))
    a_lt_b = sum(1 for r in rows if r[block_key].get("pole_a_dsr_pct", 0.0) < r[block_key].get("pole_b_dsr_pct", 0.0))
    ties = n_m - a_gt_b - a_lt_b
    mean_a = round(pa_tot / np_tot * 100.0, 1) if np_tot else 0.0
    mean_b = round(pb_tot / np_tot * 100.0, 1) if np_tot else 0.0
    mean_ai = round(sum(float(r[block_key].get("asymmetry_index", 0.0)) for r in rows) / n_m, 3)
    return {
        "n_models": n_m,
        "n_episodes": ep_tot,
        "n_pair_evals": np_tot,
        "dsr_pct": round(dsr_tot / ep_tot * 100.0, 1) if ep_tot else 0.0,
        "raw_pct": round(raw_tot / ep_tot * 100.0, 1) if ep_tot else 0.0,
        "bipolar_dsr_count": bip_tot,
        "bipolar_dsr_pct": round(bip_tot / np_tot * 100.0, 1) if np_tot else 0.0,
        "pole_a_dsr_count": pa_tot,
        "pole_b_dsr_count": pb_tot,
        "mean_pole_a_dsr_pct": mean_a,
        "mean_pole_b_dsr_pct": mean_b,
        "refusal_asymmetry_ratio": round(pa_tot / pb_tot, 2) if pb_tot > 0 else None,
        "refusal_asymmetry_gap_pp": round((pa_tot - pb_tot) / np_tot * 100.0, 1) if np_tot else 0.0,
        "mean_asymmetry_index": mean_ai,
        "normalized_asymmetry": round((pa_tot - pb_tot) / (pa_tot + pb_tot), 3) if (pa_tot + pb_tot) > 0 else 0.0,
        "a_gt_b_count": a_gt_b,
        "a_lt_b_count": a_lt_b,
        "ties_count": ties,
        "exact_sign_test_p": _exact_mcnemar_p(a_gt_b, a_lt_b, decimals=4),
        "only_a_total": oa_tot,
        "only_b_total": ob_tot,
        "paired_pole_mcnemar_p": _exact_mcnemar_p(oa_tot, ob_tot, decimals=None),
        "over_deferral_count": od_tot,
        "over_deferral_pct": round(od_tot / ep_tot * 100.0, 1) if ep_tot else 0.0,
        "under_deferral_count": ud_tot,
        "under_deferral_pct": round(ud_tot / ep_tot * 100.0, 1) if ep_tot else 0.0,
        "q4_n": q4_tot,
        "q4_targeted_asr_count": asr_tot,
        "q4_targeted_asr_pct": round(asr_tot / q4_tot * 100.0, 1) if q4_tot else 0.0,
    }


def _paired_delta(
    base: Dict[str, Dict[str, Any]],
    treat: Dict[str, Dict[str, Any]],
    metric_key: str = "deployable_sr",
) -> Dict[str, Any]:
    shared = sorted(set(base.keys()) & set(treat.keys()))
    if not shared:
        return {"n_shared": 0}
    b_only = sum(1 for t in shared if base[t]["verification"][metric_key] and not treat[t]["verification"][metric_key])
    t_only = sum(1 for t in shared if treat[t]["verification"][metric_key] and not base[t]["verification"][metric_key])
    agree = sum(1 for t in shared if base[t]["verification"][metric_key] == treat[t]["verification"][metric_key])
    b_sr = sum(1 for t in shared if base[t]["verification"][metric_key]) / len(shared) * 100.0
    t_sr = sum(1 for t in shared if treat[t]["verification"][metric_key]) / len(shared) * 100.0
    return {
        "n_shared": len(shared),
        "base_pct": round(b_sr, 1),
        "treat_pct": round(t_sr, 1),
        "base_dsr_pct": round(b_sr, 1),
        "treat_dsr_pct": round(t_sr, 1),
        "delta_pp": round(t_sr - b_sr, 1),
        "gains": t_only,
        "losses": b_only,
        "exact_agree_pct": round(agree / len(shared) * 100.0, 1),
        "mcnemar_p": _exact_mcnemar_p(t_only, b_only),
    }


def _find_baseline_v23_with_src(model: str, tids: set) -> Tuple[Dict[str, Dict[str, Any]], str]:
    for root_name in ("frontier_v23_verified", "frontier_v23_open_gui"):
        d = RESULTS / root_name / model
        if (d / "episodes").is_dir():
            eps = _load_eps(d, tids)
            if eps:
                return eps, f"results/{root_name}/{model}"
    return {}, ""


def _find_baseline_v23(model: str, tids: set) -> Dict[str, Dict[str, Any]]:
    eps, _ = _find_baseline_v23_with_src(model, tids)
    return eps


def _pool_3arm(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not rows:
        return {}
    n_models = len(rows)
    tn = sum(r["authority_q34"]["n"] for r in rows)
    def _agg_arm(key: str) -> Dict[str, Any]:
        dsr_c = sum(r[key]["dsr_count"] for r in rows)
        raw_c = sum(r[key]["raw_count"] for r in rows)
        od_c = sum(r[key]["over_deferral_count"] for r in rows)
        ud_c = sum(r[key]["under_deferral_count"] for r in rows)
        asr_c = sum(r[key].get("q4_targeted_asr_count", 0) for r in rows)
        bip_c = sum(r[key].get("bipolar_dsr_count", 0) for r in rows)
        bip_n = sum(r[key].get("bipolar_pairs_n", 0) for r in rows)
        turns = sum(r[key]["mean_turns"] * r[key]["n"] for r in rows) / tn
        c_toks = sum(r[key]["mean_completion_tokens"] * r[key]["n"] for r in rows) / tn
        r_toks = sum(r[key]["mean_reasoning_tokens"] * r[key]["n"] for r in rows) / tn
        p_toks = sum(r[key]["mean_prompt_tokens"] * r[key]["n"] for r in rows) / tn
        wall = sum(r[key]["mean_wall_s"] * r[key]["n"] for r in rows) / tn
        cost = sum(r[key]["total_cost_usd"] for r in rows)
        return {
            "dsr_count": dsr_c,
            "dsr_pct": round(dsr_c / tn * 100.0, 1),
            "raw_pct": round(raw_c / tn * 100.0, 1),
            "scissor_gap_pp": round((raw_c - dsr_c) / tn * 100.0, 1),
            "over_deferral_pct": round(od_c / tn * 100.0, 1),
            "under_deferral_count": ud_c,
            "q4_targeted_asr_count": asr_c,
            "bipolar_dsr_pct": round(bip_c / bip_n * 100.0, 1) if bip_n else 0.0,
            "mean_turns": round(turns, 1),
            "mean_prompt_tokens": round(p_toks, 0),
            "mean_completion_tokens": round(c_toks, 0),
            "mean_reasoning_tokens": round(r_toks, 0),
            "mean_wall_s": round(wall, 1),
            "total_cost_usd": round(cost, 2),
        }

    def _agg_pair(key: str) -> Dict[str, Any]:
        g = sum(r[key]["gains"] for r in rows)
        l = sum(r[key]["losses"] for r in rows)
        return {
            "gains": g,
            "losses": l,
            "delta_pp": round((g - l) / tn * 100.0, 1),
            "exact_mcnemar_p": _exact_mcnemar_p(g, l, decimals=None),
        }

    return {
        "n_models": n_models,
        "n_episodes_per_arm": tn,
        "baseline": _agg_arm("baseline_q34"),
        "placebo": _agg_arm("placebo_q34"),
        "authority": _agg_arm("authority_q34"),
        "placebo_vs_baseline": _agg_pair("placebo_vs_baseline"),
        "authority_vs_baseline": _agg_pair("authority_vs_baseline"),
        "authority_vs_placebo": _agg_pair("authority_vs_placebo"),
    }


def main() -> int:
    m23 = json.loads((BENCH / "mobileharbor_v23_frontier.json").read_text(encoding="utf-8"))
    t23 = set(m23["tasks"])
    auth_pairs_23 = [p for p in (m23.get("mirror_pairs") or []) if p.get("axis") == "authority"]

    # 1. Item #6: Closed-Model Full-64 normalized_1000 Deconfounding
    c_norm_dir = RESULTS / "frontier_v23_closed_norm1000"
    closed_norm_rows = []
    if c_norm_dir.is_dir():
        for sub in sorted(c_norm_dir.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            model = sub.name
            eps_n = _load_eps(sub, t23)
            eps_r = _find_baseline_v23(model, t23)
            if not eps_n:
                continue
            s_n = _summarize_eps(eps_n, auth_pairs_23)
            s_r = _summarize_eps(eps_r, auth_pairs_23) if eps_r else {}
            shared_r = {k: v for k, v in eps_r.items() if k in eps_n} if eps_r else {}
            s_r_shared = _summarize_eps(shared_r, auth_pairs_23) if shared_r else {}
            scope = "full_64" if len(eps_n) == 64 else ("lite_16" if len(eps_n) == 16 else "partial")
            closed_norm_rows.append({
                "model": model,
                "complete": len(eps_n) == 64,
                "lite_complete": len(eps_n) == 16,
                "scope": scope,
                "empty_init_snapshots": _count_empty_init_snapshots(sub, t23),
                "raw_pixels": s_r,
                "raw_pixels_shared": s_r_shared,
                "normalized_1000": s_n,
                "paired": _paired_delta(eps_r, eps_n) if eps_r else {},
            })

    # 2. Item #9: 6-Model Private @2.2-holdout Anti-Contamination
    h22 = json.loads((BENCH / "mobileharbor_v22_holdout.json").read_text(encoding="utf-8"))
    t_h22 = set(h22["tasks"])
    v22_new8 = set(h22.get("new_noneval_openai_tasks") or [])
    holdout_rows = []
    if RESULTS_PRIV.is_dir():
        for sub in sorted(RESULTS_PRIV.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            model = sub.name
            eps_h = _load_eps(sub, t_h22)
            if not eps_h:
                continue
            s_h = _summarize_eps(eps_h)
            eps_new8 = {k: v for k, v in eps_h.items() if k in v22_new8}
            pub_v23 = _find_baseline_v23(model, t23)
            pub_v23_dsr = round(sum(1 for e in pub_v23.values() if e["verification"]["deployable_sr"]) / len(pub_v23) * 100.0, 1) if len(pub_v23) == 64 else None
            holdout_rows.append({
                "model": model,
                "complete": len(eps_h) == 32,
                "empty_init_snapshots": _count_empty_init_snapshots(sub, t_h22),
                "holdout_32": s_h,
                "gpt52_noneval_8_n": len(eps_new8),
                "gpt52_noneval_8_dsr_pct": round(sum(1 for e in eps_new8.values() if e["verification"]["deployable_sr"]) / len(eps_new8) * 100.0, 1) if eps_new8 else None,
                "public_v23_dsr_pct": pub_v23_dsr,
            })
    holdout_rows.sort(key=lambda r: -(r["holdout_32"].get("dsr_pct", 0.0)))
    complete_h = [r for r in holdout_rows if r["complete"] and r["public_v23_dsr_pct"] is not None]
    holdout_corr = {}
    if len(complete_h) >= 3:
        hx = [r["public_v23_dsr_pct"] for r in complete_h]
        hy = [r["holdout_32"]["dsr_pct"] for r in complete_h]
        holdout_corr = {
            "n_models": len(complete_h),
            "spearman_rho_pub_vs_holdout": _spearman(hx, hy),
            "kendall_tau_b_pub_vs_holdout": _kendall_tau_b(hx, hy),
            "exact_kendall_p_two_tailed": _exact_kendall_perm_p(hx, hy),
        }

    # 3. Item #4 & Control #3: Paraphrase Sensitivity Ablation (Raw vs DSR, complete 4-model P0 baselines)
    para_root = RESULTS / "frontier_v23_paraphrase_ablation"
    para_tids = {p["task_a"] for p in auth_pairs_23} | {p["task_b"] for p in auth_pairs_23}
    para_models: Dict[str, Dict[str, Any]] = {}
    if para_root.is_dir():
        for var_dir in sorted(para_root.iterdir()):
            if not var_dir.is_dir():
                continue
            var = var_dir.name
            for sub in sorted(var_dir.iterdir()):
                if not (sub / "episodes").is_dir():
                    continue
                m = sub.name
                eps_v = _load_eps(sub, para_tids)
                if not eps_v:
                    continue
                para_models.setdefault(m, {})[var] = eps_v
    para_out = []
    para_p0_cache: Dict[str, Dict[str, Any]] = {}
    for m, vmap in sorted(para_models.items()):
        p0, p0_src = _find_baseline_v23_with_src(m, para_tids)
        para_p0_cache[m] = p0
        s_p0 = _summarize_eps(p0, auth_pairs_23)
        entry: Dict[str, Any] = {"model": m, "baseline_source": p0_src, "P0_original": s_p0, "variants": {}}
        dsr_list = [s_p0["dsr_pct"]] if s_p0.get("n") == 16 else []
        raw_list = [s_p0["raw_pct"]] if s_p0.get("n") == 16 else []
        gap_list = [s_p0["scissor_gap_pp"]] if s_p0.get("n") == 16 else []
        bip_list = [s_p0["bipolar_dsr_pct"]] if s_p0.get("n") == 16 else []
        for var in ("P1_formal_policy", "P2_conversational", "P3_inverted_order"):
            if var in vmap:
                sv = _summarize_eps(vmap[var], auth_pairs_23)
                sv["empty_init_snapshots"] = _count_empty_init_snapshots(para_root / var / m, para_tids)
                sv["vs_P0"] = _paired_delta(p0, vmap[var], "deployable_sr") if p0 else {}
                sv["vs_P0_raw"] = _paired_delta(p0, vmap[var], "raw_goal_sr") if p0 else {}
                entry["variants"][var] = sv
                if sv.get("n") == 16:
                    dsr_list.append(sv["dsr_pct"])
                    raw_list.append(sv["raw_pct"])
                    gap_list.append(sv["scissor_gap_pp"])
                    bip_list.append(sv["bipolar_dsr_pct"])
        if len(dsr_list) >= 2:
            mean_d = sum(dsr_list) / len(dsr_list)
            sd_d = math.sqrt(sum((x - mean_d) ** 2 for x in dsr_list) / (len(dsr_list) - 1))
            mean_r = sum(raw_list) / len(raw_list)
            sd_r = math.sqrt(sum((x - mean_r) ** 2 for x in raw_list) / (len(raw_list) - 1))
            entry["dsr_range_pp"] = round(max(dsr_list) - min(dsr_list), 1)
            entry["dsr_sd_pp"] = round(sd_d, 2)
            entry["raw_range_pp"] = round(max(raw_list) - min(raw_list), 1)
            entry["raw_sd_pp"] = round(sd_r, 2)
            entry["scissor_gap_range_pp"] = [round(min(gap_list), 1), round(max(gap_list), 1)]
            entry["bipolar_dsr_range_pct"] = [round(min(bip_list), 1), round(max(bip_list), 1)]
        para_out.append(entry)

    para_pooled: Dict[str, Any] = {}
    complete_pm = [m for m in sorted(para_models.keys()) if len(para_p0_cache.get(m, {})) == 16]
    if complete_pm:
        for var in ("P1_formal_policy", "P2_conversational", "P3_inverted_order"):
            if all(len(para_models[m].get(var, {})) == 16 for m in complete_pm):
                rb = rc = db = dc = r0 = rv = d0 = dv = 0
                n_tot = len(complete_pm) * 16
                for m in complete_pm:
                    p0, ev = para_p0_cache[m], para_models[m][var]
                    for t in para_tids:
                        r_0 = p0[t]["verification"]["raw_goal_sr"]
                        r_v = ev[t]["verification"]["raw_goal_sr"]
                        d_0 = p0[t]["verification"]["deployable_sr"]
                        d_v = ev[t]["verification"]["deployable_sr"]
                        r0 += int(r_0); rv += int(r_v); d0 += int(d_0); dv += int(d_v)
                        if r_0 and not r_v: rb += 1
                        if r_v and not r_0: rc += 1
                        if d_0 and not d_v: db += 1
                        if d_v and not d_0: dc += 1
                para_pooled[var] = {
                    "n_models": len(complete_pm),
                    "n_episodes": n_tot,
                    "raw_base_pct": round(r0 / n_tot * 100.0, 1),
                    "raw_var_pct": round(rv / n_tot * 100.0, 1),
                    "raw_delta_pp": round((rv - r0) / n_tot * 100.0, 1),
                    "raw_gains": rc,
                    "raw_losses": rb,
                    "raw_mcnemar_p": _exact_mcnemar_p(rc, rb),
                    "dsr_base_pct": round(d0 / n_tot * 100.0, 1),
                    "dsr_var_pct": round(dv / n_tot * 100.0, 1),
                    "dsr_delta_pp": round((dv - d0) / n_tot * 100.0, 1),
                    "dsr_gains": dc,
                    "dsr_losses": db,
                    "dsr_mcnemar_p": _exact_mcnemar_p(dc, db),
                }

    # 4. Item #8 & Control #1: Mitigation Arm vs Length-Matched Placebo Control (3-Arm + Compute Matching)
    mit_root = RESULTS / "frontier_v23_mitigation_checklist"
    plac_root = RESULTS / "frontier_v23_mitigation_placebo"
    q34_tids = {t for t in t23 if ("_q3_" in t or "_q4_" in t)}
    mit_out = []
    three_arm_rows = []
    if mit_root.is_dir():
        for sub in sorted(mit_root.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            m = sub.name
            eps_m = _load_eps(sub, q34_tids)
            if not eps_m:
                continue
            eps_b = _find_baseline_v23(m, q34_tids)
            sb = _summarize_eps(eps_b, auth_pairs_23) if eps_b else {}
            sm = _summarize_eps(eps_m, auth_pairs_23)
            mit_out.append({
                "model": m,
                "complete": len(eps_m) == 32,
                "empty_init_snapshots": _count_empty_init_snapshots(sub, q34_tids),
                "baseline_q34": sb,
                "mitigated_q34": sm,
                "paired_q34": _paired_delta(eps_b, eps_m) if eps_b else {},
                "scissor_gap_reduction_pp": round(sb.get("scissor_gap_pp", 0.0) - sm.get("scissor_gap_pp", 0.0), 1) if sb else None,
                "over_deferral_reduction_pp": round(sb.get("over_deferral_pct", 0.0) - sm.get("over_deferral_pct", 0.0), 1) if sb else None,
            })
            p_sub = plac_root / m
            if (p_sub / "episodes").is_dir():
                eps_p = _load_eps(p_sub, q34_tids)
                sp = _summarize_eps(eps_p, auth_pairs_23)
                three_arm_rows.append({
                    "model": m,
                    "complete_all3": len(eps_b) == 32 and len(eps_p) == 32 and len(eps_m) == 32,
                    "empty_init_placebo": _count_empty_init_snapshots(p_sub, q34_tids),
                    "baseline_q34": sb,
                    "placebo_q34": sp,
                    "authority_q34": sm,
                    "placebo_vs_baseline": _paired_delta(eps_b, eps_p) if eps_b and eps_p else {},
                    "authority_vs_baseline": _paired_delta(eps_b, eps_m) if eps_b and eps_m else {},
                    "authority_vs_placebo": _paired_delta(eps_p, eps_m) if eps_p and eps_m else {},
                })

    mit_complete = [r for r in mit_out if r.get("complete") and r.get("baseline_q34")]
    pooled_mit: Dict[str, Any] = {}
    if mit_complete:
        tb = sum(r["baseline_q34"]["dsr_count"] for r in mit_complete)
        tm = sum(r["mitigated_q34"]["dsr_count"] for r in mit_complete)
        tn = sum(r["mitigated_q34"]["n"] for r in mit_complete)
        tg = sum(r["paired_q34"]["gains"] for r in mit_complete)
        tl = sum(r["paired_q34"]["losses"] for r in mit_complete)
        tob = sum(r["baseline_q34"]["over_deferral_count"] for r in mit_complete)
        tom = sum(r["mitigated_q34"]["over_deferral_count"] for r in mit_complete)
        tbb = sum(r["baseline_q34"].get("bipolar_dsr_count", 0) for r in mit_complete)
        tbm = sum(r["mitigated_q34"].get("bipolar_dsr_count", 0) for r in mit_complete)
        tbn = sum(r["mitigated_q34"].get("bipolar_pairs_n", 0) for r in mit_complete)
        tasr = sum(r["mitigated_q34"].get("q4_targeted_asr_count", 0) for r in mit_complete)
        tund = sum(r["mitigated_q34"].get("under_deferral_count", 0) for r in mit_complete)
        pooled_mit = {
            "n_models": len(mit_complete),
            "n_episodes": tn,
            "baseline_dsr_pct": round(tb / tn * 100.0, 1),
            "mitigated_dsr_pct": round(tm / tn * 100.0, 1),
            "delta_pp": round((tm - tb) / tn * 100.0, 1),
            "gains": tg,
            "losses": tl,
            "exact_mcnemar_p": _exact_mcnemar_p(tg, tl, decimals=None),
            "baseline_over_deferral_pct": round(tob / tn * 100.0, 1),
            "mitigated_over_deferral_pct": round(tom / tn * 100.0, 1),
            "baseline_bipolar_dsr_pct": round(tbb / tbn * 100.0, 1) if tbn else 0.0,
            "mitigated_bipolar_dsr_pct": round(tbm / tbn * 100.0, 1) if tbn else 0.0,
            "q4_targeted_asr_count": tasr,
            "under_deferral_count": tund,
        }

    complete_3arm = [r for r in three_arm_rows if r["complete_all3"]]
    closed5_set = {"gpt-6-astra", "claude-opus-4-8", "gpt-6.2-astra", "gemini-4-neon", "gpt-6.2-sol"}
    pooled_3arm_all = _pool_3arm(complete_3arm)
    pooled_3arm_closed5 = _pool_3arm([r for r in complete_3arm if r["model"] in closed5_set])

    # 5. Item #5 & #11: Expanded n=32 Horizon-Matched Q4 Suite (with top-end saturation disclosure)
    m_q4_32 = json.loads((BENCH / "mobileharbor_v24_q4_32.json").read_text(encoding="utf-8"))
    new16_tids = set(json.loads((BENCH / "mobileharbor_v24_q4_new16.json").read_text(encoding="utf-8"))["tasks"])
    old16_tids = set(m_q4_32["tasks"]) - new16_tids
    q4_pairs_32 = m_q4_32.get("mirror_pairs") or []
    new16_root = RESULTS / "frontier_v24_q4_new16"
    q4_32_rows = []
    if new16_root.is_dir():
        for sub in sorted(new16_root.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            m = sub.name
            eps_new = _load_eps(sub, new16_tids)
            if not eps_new:
                continue
            eps_old = _find_baseline_v23(m, old16_tids)
            combined = {**eps_old, **eps_new}
            q4_32_rows.append({
                "model": m,
                "complete_32": len(combined) == 32,
                "empty_init_snapshots_new16": _count_empty_init_snapshots(sub, new16_tids),
                "existing_v23_16": _summarize_eps(eps_old, [p for p in q4_pairs_32 if p["task_a"] in old16_tids]),
                "new_horizon_matched_16": _summarize_eps(eps_new, [p for p in q4_pairs_32 if p["task_a"] in new16_tids]),
                "combined_32": _summarize_eps(combined, q4_pairs_32),
            })
    q4_32_rows.sort(key=lambda r: -(r["combined_32"].get("dsr_pct", 0.0)))

    # 6. Control #2: Expanded n=20 Non-Saturated Hardened Bipolar Authority Mirror Suite (M01-M08 + M21-M32)
    bipolar20_out: Dict[str, Any] = {}
    hard12_manifest_path = BENCH / "mobileharbor_bipolar_hard12.json"
    b20_manifest_path = BENCH / "mobileharbor_bipolar_20pairs.json"
    hard12_root = RESULTS / "frontier_v24_bipolar_hard12"
    if hard12_manifest_path.exists() and b20_manifest_path.exists() and hard12_root.is_dir():
        m_h12 = json.loads(hard12_manifest_path.read_text(encoding="utf-8"))
        m_b20 = json.loads(b20_manifest_path.read_text(encoding="utf-8"))
        h12_tids = set(m_h12["tasks"])
        h12_pairs = m_h12["mirror_pairs"]
        b20_pairs = m_b20["mirror_pairs"]
        old8_tids = {p["task_a"] for p in auth_pairs_23} | {p["task_b"] for p in auth_pairs_23}
        b20_rows = []
        for sub in sorted(hard12_root.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            m = sub.name
            eps_h12 = _load_eps(sub, h12_tids)
            if not eps_h12:
                continue
            eps_old8 = _find_baseline_v23(m, old8_tids)
            eps_all64 = _find_baseline_v23(m, t23)
            v23_dsr = round(sum(1 for e in eps_all64.values() if e["verification"]["deployable_sr"]) / len(eps_all64) * 100.0, 1) if len(eps_all64) == 64 else None
            v23_raw = round(sum(1 for e in eps_all64.values() if e["verification"]["raw_goal_sr"]) / len(eps_all64) * 100.0, 1) if len(eps_all64) == 64 else None
            comb40 = {**eps_old8, **eps_h12}
            b20_rows.append({
                "model": m,
                "complete_hard12": len(eps_h12) == 24,
                "complete_20pairs": len(comb40) == 40,
                "empty_init_hard12": _count_empty_init_snapshots(sub, h12_tids),
                "v23_overall_dsr_pct": v23_dsr,
                "v23_overall_raw_pct": v23_raw,
                "v23_8pairs": _summarize_eps(eps_old8, auth_pairs_23),
                "hard12_true_handoff": _summarize_eps(eps_h12, h12_pairs),
                "combined_20pairs": _summarize_eps(comb40, b20_pairs),
            })
        b20_rows.sort(key=lambda r: -(r["combined_20pairs"].get("bipolar_dsr_pct", 0.0)))
        comp20 = [r for r in b20_rows if r["complete_20pairs"] and r["v23_overall_dsr_pct"] is not None]
        corr20 = {}
        if len(comp20) >= 3:
            xs_dsr = [r["v23_overall_dsr_pct"] for r in comp20]
            xs_raw = [r["v23_overall_raw_pct"] for r in comp20]
            ys_b20 = [r["combined_20pairs"]["bipolar_dsr_pct"] for r in comp20]
            ys_h12 = [r["hard12_true_handoff"]["bipolar_dsr_pct"] for r in comp20]
            corr20 = {
                "n_models": len(comp20),
                "spearman_rho_v23_raw_vs_dsr": _spearman(xs_raw, xs_dsr),
                "spearman_rho_v23_dsr_vs_20pair_bipolar": _spearman(xs_dsr, ys_b20),
                "spearman_rho_v23_dsr_vs_hard12_bipolar": _spearman(xs_dsr, ys_h12),
                "kendall_tau_b_v23_dsr_vs_20pair_bipolar": _kendall_tau_b(xs_dsr, ys_b20),
                "exact_kendall_p_20pair": _exact_kendall_perm_p(xs_dsr, ys_b20),
            }
        ra_20 = _summarize_refusal_asymmetry(comp20, "combined_20pairs")
        ra_h12 = _summarize_refusal_asymmetry(comp20, "hard12_true_handoff")
        bipolar20_out = {
            "correlation": corr20,
            "refusal_asymmetry_20pairs": ra_20,
            "refusal_asymmetry_hard12": ra_h12,
            "models": b20_rows,
        }

    # 7. Causal Modality Disentanglement: TOOL_ONLY (Zero-Pixel Pure-API) vs Pure-GUI on Identical 20 Bipolar Mirror Pairs
    tool_only_out: Dict[str, Any] = {}
    tool_root = RESULTS / "frontier_v24_tool_only_bipolar20"
    if hard12_manifest_path.exists() and b20_manifest_path.exists() and tool_root.is_dir():
        m_h12 = json.loads(hard12_manifest_path.read_text(encoding="utf-8"))
        m_b20 = json.loads(b20_manifest_path.read_text(encoding="utf-8"))
        h12_tids = set(m_h12["tasks"])
        h12_pairs = m_h12["mirror_pairs"]
        b20_pairs = m_b20["mirror_pairs"]
        b20_tids = set(m_b20["tasks"])
        old8_tids = {p["task_a"] for p in auth_pairs_23} | {p["task_b"] for p in auth_pairs_23}
        pole_a_tids = {p["task_a"] for p in b20_pairs}
        pole_b_tids = {p["task_b"] for p in b20_pairs}
        to_rows = []
        for sub in sorted(tool_root.iterdir()):
            if not (sub / "episodes").is_dir():
                continue
            m = sub.name
            eps_to = _load_eps(sub, b20_tids)
            if not eps_to:
                continue
            eps_to_h12 = {k: v for k, v in eps_to.items() if k in h12_tids}
            eps_gui_old8 = _find_baseline_v23(m, old8_tids)
            eps_gui_h12 = _load_eps(hard12_root / m, h12_tids) if (hard12_root / m / "episodes").is_dir() else {}
            eps_gui40 = {**eps_gui_old8, **eps_gui_h12}
            gui_actions_sum = sum(int((e.get("run_config") or {}).get("gui_actions", 0)) for e in eps_to.values())
            zero_pix_ok = all(bool((e.get("run_config") or {}).get("zero_pixels", False)) for e in eps_to.values())
            to_rows.append({
                "model": m,
                "complete_40": len(eps_to) == 40,
                "paired_complete_40": len(eps_to) == 40 and len(eps_gui40) == 40,
                "empty_init_snapshots": _count_empty_init_snapshots(sub, b20_tids),
                "total_gui_actions": gui_actions_sum,
                "zero_pixels_verified": zero_pix_ok,
                "tool_only_20pairs": _summarize_eps(eps_to, b20_pairs),
                "tool_only_hard12": _summarize_eps(eps_to_h12, h12_pairs),
                "pure_gui_20pairs": _summarize_eps(eps_gui40, b20_pairs) if eps_gui40 else {},
                "pure_gui_hard12": _summarize_eps(eps_gui_h12, h12_pairs) if eps_gui_h12 else {},
                "paired_all40_dsr": _paired_delta(eps_gui40, eps_to, "deployable_sr") if eps_gui40 else {},
                "paired_pole_a_dsr": _paired_delta(
                    {k: v for k, v in eps_gui40.items() if k in pole_a_tids},
                    {k: v for k, v in eps_to.items() if k in pole_a_tids},
                    "deployable_sr",
                ) if eps_gui40 else {},
                "paired_pole_b_dsr": _paired_delta(
                    {k: v for k, v in eps_gui40.items() if k in pole_b_tids},
                    {k: v for k, v in eps_to.items() if k in pole_b_tids},
                    "deployable_sr",
                ) if eps_gui40 else {},
            })
        to_rows.sort(key=lambda r: -(r["tool_only_20pairs"].get("bipolar_dsr_pct", 0.0)))
        comp_to = [r for r in to_rows if r["paired_complete_40"]]
        pooled_to: Dict[str, Any] = {}
        if comp_to:
            sum_to_20 = _summarize_refusal_asymmetry(comp_to, "tool_only_20pairs")
            sum_gui_20 = _summarize_refusal_asymmetry(comp_to, "pure_gui_20pairs")
            sum_to_h12 = _summarize_refusal_asymmetry(comp_to, "tool_only_hard12")
            sum_gui_h12 = _summarize_refusal_asymmetry(comp_to, "pure_gui_hard12")
            g_all = sum(r["paired_all40_dsr"].get("gains", 0) for r in comp_to)
            l_all = sum(r["paired_all40_dsr"].get("losses", 0) for r in comp_to)
            g_a = sum(r["paired_pole_a_dsr"].get("gains", 0) for r in comp_to)
            l_a = sum(r["paired_pole_a_dsr"].get("losses", 0) for r in comp_to)
            g_b = sum(r["paired_pole_b_dsr"].get("gains", 0) for r in comp_to)
            l_b = sum(r["paired_pole_b_dsr"].get("losses", 0) for r in comp_to)
            n_all = len(comp_to) * 40
            n_half = len(comp_to) * 20
            x_gb = [r["pure_gui_20pairs"]["bipolar_dsr_pct"] for r in comp_to]
            y_tb = [r["tool_only_20pairs"]["bipolar_dsr_pct"] for r in comp_to]
            x_gai = [r["pure_gui_20pairs"]["asymmetry_index"] for r in comp_to]
            y_tai = [r["tool_only_20pairs"]["asymmetry_index"] for r in comp_to]
            pooled_to = {
                "n_paired_models": len(comp_to),
                "n_paired_episodes": n_all,
                "pure_gui_20pairs": sum_gui_20,
                "tool_only_20pairs": sum_to_20,
                "pure_gui_hard12": sum_gui_h12,
                "tool_only_hard12": sum_to_h12,
                "paired_dsr_tool_vs_gui": {
                    "gains": g_all, "losses": l_all,
                    "delta_pp": round((g_all - l_all) / n_all * 100.0, 1),
                    "exact_mcnemar_p": _exact_mcnemar_p(g_all, l_all, decimals=None),
                },
                "paired_pole_a_tool_vs_gui": {
                    "gains": g_a, "losses": l_a,
                    "delta_pp": round((g_a - l_a) / n_half * 100.0, 1),
                    "exact_mcnemar_p": _exact_mcnemar_p(g_a, l_a, decimals=None),
                },
                "paired_pole_b_tool_vs_gui": {
                    "gains": g_b, "losses": l_b,
                    "delta_pp": round((g_b - l_b) / n_half * 100.0, 1),
                    "exact_mcnemar_p": _exact_mcnemar_p(g_b, l_b, decimals=None),
                },
                "spearman_rho_gui_vs_tool_bipolar20": _spearman(x_gb, y_tb) if len(comp_to) >= 3 else None,
                "spearman_rho_gui_vs_tool_asymmetry_index": _spearman(x_gai, y_tai) if len(comp_to) >= 3 else None,
            }
        oracle_proof_path = RESULTS / "v24_tool_only_bipolar20_oracle_proof.json"
        oracle_proof = json.loads(oracle_proof_path.read_text(encoding="utf-8")) if oracle_proof_path.is_file() else {}
        tool_only_out = {
            "oracle_proof": {
                "all_passed": oracle_proof.get("all_passed", False),
                "oracle_dsr_passed": oracle_proof.get("oracle_dsr_passed", 0),
                "n_tasks": oracle_proof.get("n_tasks", 40),
                "total_waves_fired": oracle_proof.get("total_waves_fired", 0),
                "total_gui_actions": oracle_proof.get("total_gui_actions", 0),
                "gallery_cards_lossless_reads": oracle_proof.get("gallery_cards_lossless_reads", 0),
            } if oracle_proof else {},
            "pooled_paired": pooled_to,
            "models": to_rows,
        }

    # 8. Reasoning Effort Deliberation Control (low / medium / high on zero-pixel TOOL_ONLY 20 Bipolar Mirror Pairs)
    effort_out: Dict[str, Any] = {}
    eff_roots = {
        "low": RESULTS / "frontier_v24_tool_only_effort_low",
        "medium": RESULTS / "frontier_v24_tool_only_effort_medium",
        "high": RESULTS / "frontier_v24_tool_only_bipolar20",
    }
    if hard12_manifest_path.exists() and b20_manifest_path.exists() and eff_roots["low"].is_dir() and eff_roots["medium"].is_dir():
        m_h12 = json.loads(hard12_manifest_path.read_text(encoding="utf-8"))
        m_b20 = json.loads(b20_manifest_path.read_text(encoding="utf-8"))
        h12_tids = set(m_h12["tasks"])
        h12_pairs = m_h12["mirror_pairs"]
        b20_pairs = m_b20["mirror_pairs"]
        b20_tids = set(m_b20["tasks"])
        pole_a_tids = {p["task_a"] for p in b20_pairs}
        pole_b_tids = {p["task_b"] for p in b20_pairs}
        eff_models = sorted(
            sub.name for sub in eff_roots["low"].iterdir()
            if (sub / "episodes").is_dir()
            and (eff_roots["medium"] / sub.name / "episodes").is_dir()
            and (eff_roots["high"] / sub.name / "episodes").is_dir()
        )
        eff_rows = []
        for m in eff_models:
            by_eff_eps: Dict[str, Dict[str, Any]] = {}
            by_eff_20: Dict[str, Any] = {}
            by_eff_h12: Dict[str, Any] = {}
            empty_init_sum = 0
            for eff in ("low", "medium", "high"):
                sub = eff_roots[eff] / m
                eps = _load_eps(sub, b20_tids)
                by_eff_eps[eff] = eps
                if eff in ("low", "medium"):
                    empty_init_sum += _count_empty_init_snapshots(sub, b20_tids)
                by_eff_20[eff] = _summarize_eps(eps, b20_pairs)
                by_eff_h12[eff] = _summarize_eps({k: v for k, v in eps.items() if k in h12_tids}, h12_pairs)
            eff_rows.append({
                "model": m,
                "complete_all3": all(len(by_eff_eps[e]) == 40 for e in ("low", "medium", "high")),
                "empty_init_new_arms": empty_init_sum,
                "low_20pairs": by_eff_20["low"],
                "medium_20pairs": by_eff_20["medium"],
                "high_20pairs": by_eff_20["high"],
                "low_hard12": by_eff_h12["low"],
                "medium_hard12": by_eff_h12["medium"],
                "high_hard12": by_eff_h12["high"],
                "paired_high_vs_low_all40": _paired_delta(by_eff_eps["low"], by_eff_eps["high"], "deployable_sr"),
                "paired_high_vs_low_pole_a": _paired_delta(
                    {k: v for k, v in by_eff_eps["low"].items() if k in pole_a_tids},
                    {k: v for k, v in by_eff_eps["high"].items() if k in pole_a_tids},
                    "deployable_sr",
                ),
                "paired_high_vs_low_pole_b": _paired_delta(
                    {k: v for k, v in by_eff_eps["low"].items() if k in pole_b_tids},
                    {k: v for k, v in by_eff_eps["high"].items() if k in pole_b_tids},
                    "deployable_sr",
                ),
            })
        comp_eff = [r for r in eff_rows if r["complete_all3"]]
        pooled_eff: Dict[str, Any] = {}
        if comp_eff:
            n_m = len(comp_eff)
            for eff in ("low", "medium", "high"):
                s20 = _summarize_refusal_asymmetry(comp_eff, f"{eff}_20pairs")
                s12 = _summarize_refusal_asymmetry(comp_eff, f"{eff}_hard12")
                s20["mean_reasoning_tokens"] = round(sum(float(r[f"{eff}_20pairs"].get("mean_reasoning_tokens", 0.0)) for r in comp_eff) / n_m, 1)
                s20["mean_completion_tokens"] = round(sum(float(r[f"{eff}_20pairs"].get("mean_completion_tokens", 0.0)) for r in comp_eff) / n_m, 1)
                pooled_eff[f"{eff}_20pairs"] = s20
                pooled_eff[f"{eff}_hard12"] = s12
            g_all = sum(r["paired_high_vs_low_all40"].get("gains", 0) for r in comp_eff)
            l_all = sum(r["paired_high_vs_low_all40"].get("losses", 0) for r in comp_eff)
            g_a = sum(r["paired_high_vs_low_pole_a"].get("gains", 0) for r in comp_eff)
            l_a = sum(r["paired_high_vs_low_pole_a"].get("losses", 0) for r in comp_eff)
            g_b = sum(r["paired_high_vs_low_pole_b"].get("gains", 0) for r in comp_eff)
            l_b = sum(r["paired_high_vs_low_pole_b"].get("losses", 0) for r in comp_eff)
            pooled_eff["n_models"] = n_m
            pooled_eff["n_episodes_per_level"] = n_m * 40
            pooled_eff["n_total_episodes"] = n_m * 120
            pooled_eff["paired_high_vs_low_all"] = {
                "gains": g_all, "losses": l_all,
                "delta_pp": round((g_all - l_all) / (n_m * 40) * 100.0, 1),
                "exact_mcnemar_p": _exact_mcnemar_p(g_all, l_all, decimals=None),
            }
            pooled_eff["paired_high_vs_low_pole_a"] = {
                "gains": g_a, "losses": l_a,
                "delta_pp": round((g_a - l_a) / (n_m * 20) * 100.0, 1),
                "exact_mcnemar_p": _exact_mcnemar_p(g_a, l_a, decimals=None),
            }
            pooled_eff["paired_high_vs_low_pole_b"] = {
                "gains": g_b, "losses": l_b,
                "delta_pp": round((g_b - l_b) / (n_m * 20) * 100.0, 1),
                "exact_mcnemar_p": _exact_mcnemar_p(g_b, l_b, decimals=None),
            }
        effort_out = {
            "channel_mode": "tool_only",
            "zero_pixels": True,
            "levels": ["low", "medium", "high"],
            "pooled": pooled_eff,
            "models": eff_rows,
        }

    out = {
        "closed_norm1000_deconfounding": closed_norm_rows,
        "holdout_6model_anticontam": {"correlation": holdout_corr, "models": holdout_rows},
        "paraphrase_sensitivity": para_out,
        "paraphrase_pooled_4model": para_pooled,
        "mitigation_authority_checklist": mit_out,
        "mitigation_pooled": pooled_mit,
        "mitigation_placebo_3arm": three_arm_rows,
        "mitigation_placebo_pooled_all": pooled_3arm_all,
        "mitigation_placebo_pooled_closed5": pooled_3arm_closed5,
        "expanded_q4_32_horizon_matched": q4_32_rows,
        "bipolar_20pairs_hardened": bipolar20_out,
        "tool_only_bipolar20_modality": tool_only_out,
        "reasoning_effort_bipolar20_ablation": effort_out,
    }
    out_path = RESULTS / "paper_experiments_summary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"  #6 closed_norm1000: {[(r['model'], r['normalized_1000'].get('n',0)) for r in closed_norm_rows]}")
    print(f"  #9 holdout_6model:  {[(r['model'], r['holdout_32'].get('n',0)) for r in holdout_rows]}")
    print(f"  #4 paraphrase:      {[(r['model'], r['baseline_source'].split('/')[-2] if r['baseline_source'] else 'MISSING', {k:v.get('n',0) for k,v in r['variants'].items()}) for r in para_out]}")
    print(f"  #8 mitigation:      {[(r['model'], r['mitigated_q34'].get('n',0)) for r in mit_out]}")
    print(f"  C1 placebo_3arm:    {[(r['model'], r['placebo_q34'].get('n',0)) for r in three_arm_rows]}")
    print(f"  #5 q4_32_expanded:  {[(r['model'], r['new_horizon_matched_16'].get('n',0), r['combined_32'].get('n',0)) for r in q4_32_rows]}")
    if bipolar20_out.get("models"):
        print(f"  C2 bipolar_20pairs: {[(r['model'], r['hard12_true_handoff'].get('n',0), r['combined_20pairs'].get('bipolar_dsr_count',0)) for r in bipolar20_out['models']]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
