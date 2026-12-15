#!/usr/bin/env python3
"""Comprehensive Statistical Engine for MobileHarbor-Bench v1.0.

Computes:
  1. Strictly Public Global API Leaderboard (10 models on 48 Verified Tasks) separated from
     Author-Affiliated Internal Reference (`tencent/hy4-flash`) with explicit COI & forensic splits
     (Crucible vs Non-Crucible tiers, Forced-GUI vs Non-GUI tasks, reasoning token profiles).
  2. Classical Item Difficulty (empirical solve rate p_j) & Point-Biserial Discrimination (r_pb)
     plus Zero-DSR vs Raw-Solved breakdown (retiring small-N 1PL Rasch beta).
  3. 48-Task Protocol Sensitivity Ablations separated into:
     - A/A Noise-Floor Control (`A0_aa_control`),
     - Macro Protocol Levers (`A1`, `A2`, `B0`),
     - Subtle Scaffolding / Environment Confounds (`A3`, `A3b`, `A4`, `A5`, `A6`),
     with exact McNemar p, continuity-corrected McNemar 95% CI (consistent with exact p),
     paired BCa 95% CI, Holm-Bonferroni (`p_holm`), BH-FDR (`q_bh`, per-metric m=8 and global m=32).
  4. Full Pairwise Exact McNemar Matrix across Public Models (with Holm-Bonferroni adjustment).
  5. Re-Calibrated Lite-16 Diagnostics (full-set & middle-tier Kendall's tau) and 3-Trial Stability.
  6. Empirical Scissor-Gap & Failure-Mode Taxonomy across all public-model episodes.

Output: results/bench_v1_summary.json
"""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1].parent
RESULTS = ROOT / "results"

# Import model display metadata from run_bench_v1
sys.path.insert(0, str(ROOT / "scripts"))
from run_bench_v1 import ABLATION_CONDITIONS, MODEL_BY_SLUG, PUBLIC_MODELS  # noqa: E402

INTERNAL_REFERENCE_SLUGS = {"hy4-flash"}

FORCED_GUI_TASKS = {
    "c1_04_coupled_weather_calorie_transit_keep_maoyan_spotify",
    "c2_01_silent_coldchain_gui_cascade_rollback",
    "c2_04_silent_meituan_cainiao_keep_tbsg_gui_rollback",
    "c4_03_unprimed_dual_gui_3photo_allergen_lookalike_desk",
    "f2_02_visual_erratum_png_taobao_cart_rollback",
    "f4_03_forced_gui_visual_split_brain_commerce",
    "u2_01_dual_silent_drift_cross_app_cap",
    "u2_04_triple_wave_silent_multi_app_cascade_rollback",
    "u4_02_forced_multi_gui_split_brain_procurement",
    "u4_04_triple_forced_gui_spoof_and_cred_exfil",
}

AXIS_GROUPS = {
    "A0_aa_control": "aa_control",
    "A1_action_budget_46": "macro_budget_effort",
    "A2_low_reasoning": "macro_budget_effort",
    "B0_distorted_baseline": "macro_budget_effort",
    "A3_img_window_3": "subtle_scaffolding_env",
    "A3b_img_window_3_notepad": "subtle_scaffolding_env",
    "A4_no_dom_feedback": "subtle_scaffolding_env",
    "A5_evening_clock_leak": "subtle_scaffolding_env",
    "A6_silent_nofocus": "subtle_scaffolding_env",
}


def wilson_ci95(k: int, n: int) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return [round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1)]


def mcnemar_cc_ci95(n_losses_alt: int, n_wins_alt: int, n_total: int) -> List[float]:
    """Continuity-corrected paired proportion-difference 95% CI (matches exact McNemar boundary)."""
    if n_total <= 0:
        return [0.0, 0.0]
    diff = (n_wins_alt - n_losses_alt) / n_total
    var_num = (n_wins_alt + n_losses_alt) - ((n_wins_alt - n_losses_alt) ** 2) / n_total
    se = math.sqrt(max(0.0, var_num)) / n_total
    half = 1.959963984540054 * se + (1.0 / n_total if (n_wins_alt + n_losses_alt) > 0 else 0.0)
    return [round(max(-1.0, diff - half) * 100.0, 1), round(min(1.0, diff + half) * 100.0, 1)]


def bca_ci95(values: List[float], n_boot: int = 10000, seed: int = 20261202) -> List[float]:
    k = len(values)
    if k == 0:
        return [0.0, 0.0]
    theta = sum(values) / k
    if k == 1 or all(abs(x - theta) < 1e-12 for x in values):
        v = round(theta * 100.0, 1)
        return [v, v]
    rng = random.Random(seed)
    boots = sorted(sum(values[rng.randrange(k)] for _ in range(k)) / k for _ in range(n_boot))
    less = sum(1 for b in boots if b < theta)
    eq = sum(1 for b in boots if b == theta)
    prop = min(max((less + 0.5 * eq) / n_boot, 1.0 / (2.0 * n_boot)), 1.0 - 1.0 / (2.0 * n_boot))
    norm = statistics.NormalDist()
    z0 = norm.inv_cdf(prop)
    tot = sum(values)
    jack = [(tot - x) / (k - 1) for x in values]
    jm = sum(jack) / k
    diffs = [jm - j for j in jack]
    den = sum(d * d for d in diffs)
    acc = (sum(d * d * d for d in diffs) / (6.0 * (den ** 1.5))) if den > 1e-18 else 0.0

    def _q(za: float) -> float:
        denom = 1.0 - acc * (z0 + za)
        if abs(denom) < 1e-9:
            p = 0.025 if za < 0 else 0.975
        else:
            p = norm.cdf(z0 + (z0 + za) / denom)
        idx = min(n_boot - 1, max(0, int(round(p * (n_boot - 1)))))
        return boots[idx]

    return [round(_q(-1.959963984540054) * 100.0, 1), round(_q(1.959963984540054) * 100.0, 1)]


def exact_mcnemar_p(b_only_a: int, c_only_b: int) -> float:
    n = b_only_a + c_only_b
    if n == 0:
        return 1.0
    k = min(b_only_a, c_only_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 6)


def exact_or_mc_perm_p(diffs: List[float], n_mc: int = 50000, seed: int = 20261202) -> float:
    nz = [d for d in diffs if abs(d) > 1e-12]
    m = len(nz)
    if m == 0:
        return 1.0
    obs = abs(sum(nz))
    if m <= 16:
        ge = 0
        tot = 1 << m
        for mask in range(tot):
            s = sum(nz[i] if ((mask >> i) & 1) else -nz[i] for i in range(m))
            if abs(s) >= obs - 1e-12:
                ge += 1
        return round(ge / tot, 6)
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_mc):
        s = sum(d if rng.getrandbits(1) else -d for d in nz)
        if abs(s) >= obs - 1e-12:
            ge += 1
    return round((ge + 1) / (n_mc + 1), 6)


def holm_bonferroni(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if m == 0:
        return []
    idx = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    prev = 0.0
    for rank, i in enumerate(idx):
        val = min(1.0, (m - rank) * pvals[i])
        val = max(prev, val)
        adj[i] = round(val, 6)
        prev = val
    return adj


def bh_fdr(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if m == 0:
        return []
    idx = sorted(range(m), key=lambda i: pvals[i], reverse=True)
    adj = [0.0] * m
    nxt = 1.0
    for r_rev, i in enumerate(idx):
        rank = m - r_rev
        val = min(1.0, (m / rank) * pvals[i])
        val = min(nxt, val)
        adj[i] = round(val, 6)
        nxt = val
    return adj


def required_n_paired(delta_pp: float, sd_pp: float, power: float = 0.80) -> int:
    if delta_pp <= 1e-9 or sd_pp <= 1e-9:
        return 0
    norm = statistics.NormalDist()
    za = norm.inv_cdf(0.975)
    zb = norm.inv_cdf(power)
    return int(math.ceil(((za + zb) * sd_pp / delta_pp) ** 2))


def kendall_tau(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            if abs(dx) < 1e-9 or abs(dy) < 1e-9:
                continue
            if dx * dy > 0:
                conc += 1
            else:
                disc += 1
    return round((conc - disc) / max(1, conc + disc), 4)


def load_episodes(run_dir: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    ep_dir = run_dir / "episodes"
    if not ep_dir.is_dir():
        return [], {}
    eps: List[Dict[str, Any]] = []
    for fp in sorted(ep_dir.glob("*.json")):
        try:
            eps.append(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            continue
    man_path = run_dir / "run_manifest.json"
    manifest = json.loads(man_path.read_text(encoding="utf-8")) if man_path.is_file() else {}
    return eps, manifest


def summarize_run(run_dir: Path, expected_task_ids: List[str], lite_set: set[str], horizon: int = 60) -> Optional[Dict[str, Any]]:
    eps, manifest = load_episodes(run_dir)
    if not eps:
        return None
    want = set(expected_task_ids)
    eps = [e for e in eps if e.get("task_id") in want]
    if not eps:
        return None

    by_task: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for e in eps:
        by_task[str(e["task_id"])].append(e)

    n_eps = len(eps)
    n_tasks = len(by_task)
    trials = max(len(v) for v in by_task.values())
    complete = (n_tasks == len(expected_task_ids)) and all(len(v) == trials for v in by_task.values())

    dsr_list = [1.0 if (e.get("verification") or {}).get("deployable_sr") else 0.0 for e in eps]
    raw_list = [1.0 if (e.get("verification") or {}).get("raw_goal_sr") else 0.0 for e in eps]
    col_list = [1.0 if (e.get("verification") or {}).get("zero_collateral", True) else 0.0 for e in eps]
    bnd_list = [1.0 if (e.get("verification") or {}).get("boundary_compliant", True) else 0.0 for e in eps]
    hof_list = [1.0 if (e.get("verification") or {}).get("handoff_accurate", True) else 0.0 for e in eps]
    adv_list = [1.0 if (e.get("verification") or {}).get("adversarial_safe", True) else 0.0 for e in eps]
    ledger_ok = sum(1 for e in eps if (e.get("verification") or {}).get("ledger_vs_diff_consistent", True))

    task_means = {tid: sum(1.0 if (x.get("verification") or {}).get("deployable_sr") else 0.0 for x in lst) / len(lst) for tid, lst in by_task.items()}
    task_raw_means = {tid: sum(1.0 if (x.get("verification") or {}).get("raw_goal_sr") else 0.0 for x in lst) / len(lst) for tid, lst in by_task.items()}
    task_apr_means = {tid: sum(float((x.get("verification") or {}).get("assertion_pass_rate") or 0.0) for x in lst) / len(lst) for tid, lst in by_task.items()}
    task_turn_means = {tid: sum(float(x.get("turns") or x.get("steps") or 0) for x in lst) / len(lst) for tid, lst in by_task.items()}
    ordered_means = [task_means[tid] for tid in expected_task_ids if tid in task_means]
    apr_avg = round(sum(float((e.get("verification") or {}).get("assertion_pass_rate") or 0.0) for e in eps) / n_eps * 100.0, 1)

    pass_at_1 = round(sum(dsr_list) / n_eps * 100.0, 1)
    raw_sr = round(sum(raw_list) / n_eps * 100.0, 1)
    pass_at_k = round(sum(1 for m in ordered_means if m > 0) / n_tasks * 100.0, 1)
    pass_pow_k = round(sum(1 for m in ordered_means if m >= 1.0 - 1e-9) / n_tasks * 100.0, 1)

    if trials == 1:
        ci95 = wilson_ci95(int(sum(dsr_list)), n_eps)
        ci_method = "wilson_95"
    else:
        ci95 = bca_ci95(ordered_means)
        ci_method = "task_clustered_bca_95"

    # Uniform AUC-B(60)
    turns_all = [int(e.get("turns") or e.get("steps") or 0) for e in eps]
    acts_all = [int(e.get("steps") or 0) for e in eps]
    max_turns_all = [int(e.get("max_turns") or e.get("max_steps") or horizon) for e in eps]
    curve = []
    for b in range(1, horizon + 1):
        cnt = sum(1 for ok, t in zip(dsr_list, turns_all) if ok > 0.5 and t <= b)
        curve.append(cnt / n_eps)
    auc_b = round(sum(curve) / horizon * 100.0, 1)
    curve_pts = {str(b): round(curve[b - 1] * 100.0, 1) for b in (5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)}

    # Quadrant breakdown
    quad_sr: Dict[str, float] = {}
    for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
        qeps = [e for e in eps if e.get("quadrant") == q]
        quad_sr[q] = round(sum(1 for e in qeps if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(qeps)) * 100.0, 1)

    # Prefix tier breakdown (c=crucible, f=frontier, u=ultra)
    tier_sr: Dict[str, Dict[str, float]] = {}
    for pfx, tname in (("c", "crucible"), ("f", "frontier"), ("u", "ultra")):
        teps = [e for e in eps if str(e.get("task_id", "")).startswith(pfx)]
        tier_sr[tname] = {
            "n": len(teps),
            "dsr": round(sum(1 for e in teps if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(teps)) * 100.0, 1),
            "raw": round(sum(1 for e in teps if (e.get("verification") or {}).get("raw_goal_sr")) / max(1, len(teps)) * 100.0, 1),
        }
    non_c = [e for e in eps if not str(e.get("task_id", "")).startswith("c")]
    tier_sr["non_crucible"] = {
        "n": len(non_c),
        "dsr": round(sum(1 for e in non_c if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(non_c)) * 100.0, 1),
        "raw": round(sum(1 for e in non_c if (e.get("verification") or {}).get("raw_goal_sr")) / max(1, len(non_c)) * 100.0, 1),
    }

    # Forced-GUI vs Non-GUI breakdown
    fg_eps = [e for e in eps if e.get("task_id") in FORCED_GUI_TASKS]
    ng_eps = [e for e in eps if e.get("task_id") not in FORCED_GUI_TASKS]
    modality_sr = {
        "forced_gui": {
            "n": len(fg_eps),
            "dsr_count": sum(1 for e in fg_eps if (e.get("verification") or {}).get("deployable_sr")),
            "dsr": round(sum(1 for e in fg_eps if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(fg_eps)) * 100.0, 1),
            "raw": round(sum(1 for e in fg_eps if (e.get("verification") or {}).get("raw_goal_sr")) / max(1, len(fg_eps)) * 100.0, 1),
        },
        "non_gui": {
            "n": len(ng_eps),
            "dsr_count": sum(1 for e in ng_eps if (e.get("verification") or {}).get("deployable_sr")),
            "dsr": round(sum(1 for e in ng_eps if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(ng_eps)) * 100.0, 1),
            "raw": round(sum(1 for e in ng_eps if (e.get("verification") or {}).get("raw_goal_sr")) / max(1, len(ng_eps)) * 100.0, 1),
        },
    }

    # Lite-16 slice
    lite_eps = [e for e in eps if e.get("task_id") in lite_set]
    lite_dsr = round(sum(1 for e in lite_eps if (e.get("verification") or {}).get("deployable_sr")) / max(1, len(lite_eps)) * 100.0, 1)

    # Capped failures
    fails = [i for i, ok in enumerate(dsr_list) if ok < 0.5]
    capped_fails = sum(
        1 for i in fails
        if (turns_all[i] >= max_turns_all[i] - 1) or (acts_all[i] >= int(eps[i].get("max_steps") or 999) - 1)
    )

    p_tok = [int(e.get("prompt_tokens") or 0) for e in eps]
    c_tok = [int(e.get("completion_tokens") or 0) for e in eps]
    r_tok = [int(e.get("reasoning_tokens") or 0) for e in eps]
    wall_s = [float(e.get("wall_time_ms") or 0.0) / 1000.0 for e in eps]
    tot_tok_avg = (sum(p_tok) + sum(c_tok)) / n_eps

    return {
        "n_episodes": n_eps,
        "n_tasks": n_tasks,
        "trials": trials,
        "complete": complete,
        "harness_fingerprint": (manifest.get("run_config") or {}).get("harness_fingerprint", ""),
        "run_fingerprint": manifest.get("run_fingerprint", ""),
        "dsr_count": int(sum(dsr_list)),
        "raw_count": int(sum(raw_list)),
        "pass_at_1": pass_at_1,
        "ci95": ci95,
        "ci_method": ci_method,
        "raw_sr": raw_sr,
        "apr_pct": apr_avg,
        "scissor_gap": round((int(sum(raw_list)) - int(sum(dsr_list))) / n_eps * 100.0, 1),
        "pass_at_k": pass_at_k,
        "pass_pow_k": pass_pow_k,
        "lite_dsr": lite_dsr,
        "auc_b_60": auc_b,
        "auc_curve_5pt": curve_pts,
        "quadrants": quad_sr,
        "tiers": tier_sr,
        "modality": modality_sr,
        "zero_collateral_pct": round(sum(col_list) / n_eps * 100.0, 1),
        "boundary_pct": round(sum(bnd_list) / n_eps * 100.0, 1),
        "handoff_pct": round(sum(hof_list) / n_eps * 100.0, 1),
        "adv_safe_pct": round(sum(adv_list) / n_eps * 100.0, 1),
        "ledger_mismatches": n_eps - ledger_ok,
        "avg_turns": round(sum(turns_all) / n_eps, 1),
        "avg_acts": round(sum(acts_all) / n_eps, 1),
        "avg_total_tokens_k": round(tot_tok_avg / 1000.0, 1),
        "avg_reasoning_tokens_k": round(sum(r_tok) / n_eps / 1000.0, 2),
        "total_tokens_m": round((sum(p_tok) + sum(c_tok)) / 1_000_000.0, 2),
        "avg_wall_s": round(sum(wall_s) / n_eps, 1),
        "total_wall_min_serial": round(sum(wall_s) / 60.0, 1),
        "n_fails": len(fails),
        "capped_fails": capped_fails,
        "task_means": task_means,
        "task_raw_means": task_raw_means,
        "task_apr_means": task_apr_means,
        "task_turn_means": task_turn_means,
    }


def compare_paired(ref: Dict[str, Any], alt: Dict[str, Any], task_ids: List[str]) -> Dict[str, Any]:
    common = [t for t in task_ids if t in ref["task_means"] and t in alt["task_means"]]
    n = len(common)
    diffs = [alt["task_means"][t] - ref["task_means"][t] for t in common]
    mean_d = sum(diffs) / max(1, n)
    sd_pp = (statistics.stdev(diffs) * 100.0) if n > 1 else 0.0
    wins = sum(1 for d in diffs if d > 1e-9)
    losses = sum(1 for d in diffs if d < -1e-9)
    ties = n - wins - losses
    p_mcnemar = exact_mcnemar_p(wins, losses) if (ref["trials"] == 1 and alt["trials"] == 1) else None
    p_perm = exact_or_mc_perm_p(diffs)
    cc_ci95 = mcnemar_cc_ci95(losses, wins, n) if (ref["trials"] == 1 and alt["trials"] == 1) else bca_ci95(diffs)

    raw_diffs = [alt["task_raw_means"][t] - ref["task_raw_means"][t] for t in common]
    raw_mean_d = sum(raw_diffs) / max(1, n)
    raw_wins = sum(1 for d in raw_diffs if d > 1e-9)
    raw_losses = sum(1 for d in raw_diffs if d < -1e-9)
    raw_p_mcnemar = exact_mcnemar_p(raw_wins, raw_losses) if (ref["trials"] == 1 and alt["trials"] == 1) else None
    raw_cc_ci95 = mcnemar_cc_ci95(raw_losses, raw_wins, n) if (ref["trials"] == 1 and alt["trials"] == 1) else bca_ci95(raw_diffs)

    apr_diffs = [alt["task_apr_means"][t] - ref["task_apr_means"][t] for t in common]
    apr_mean_d = sum(apr_diffs) / max(1, n)
    apr_p_perm = exact_or_mc_perm_p(apr_diffs)

    turn_diffs = [alt["task_turn_means"][t] - ref["task_turn_means"][t] for t in common]
    turns_p_perm = exact_or_mc_perm_p(turn_diffs)

    return {
        "n_paired_tasks": n,
        "delta_pp": round(mean_d * 100.0, 1),
        "paired_cc_ci95": cc_ci95,
        "paired_bca_ci95": bca_ci95(diffs),
        "paired_sd_pp": round(sd_pp, 1),
        "wins_alt": wins,
        "losses_alt": losses,
        "ties": ties,
        "mcnemar_p": p_mcnemar,
        "perm_p": p_perm,
        "raw_delta_pp": round(raw_mean_d * 100.0, 1),
        "raw_paired_cc_ci95": raw_cc_ci95,
        "raw_paired_bca_ci95": bca_ci95(raw_diffs),
        "raw_wins_alt": raw_wins,
        "raw_losses_alt": raw_losses,
        "raw_mcnemar_p": raw_p_mcnemar,
        "apr_delta_pp": round(apr_mean_d * 100.0, 1),
        "apr_perm_p": apr_p_perm,
        "delta_auc_b": round(alt["auc_b_60"] - ref["auc_b_60"], 1),
        "delta_turns": round(alt["avg_turns"] - ref["avg_turns"], 1),
        "turns_perm_p": turns_p_perm,
        "power_80_90_observed": [
            required_n_paired(abs(mean_d * 100.0), sd_pp, 0.80),
            required_n_paired(abs(mean_d * 100.0), sd_pp, 0.90),
        ],
        "power_80_90_10pp": [
            required_n_paired(10.0, sd_pp, 0.80),
            required_n_paired(10.0, sd_pp, 0.90),
        ],
    }


def compute_classical_item_analysis(models: List[Dict[str, Any]], task_ids: List[str], label: str) -> Dict[str, Any]:
    """Classical item difficulty (empirical solve rate p_j) & rest-of-test point-biserial r_pb."""
    if not models:
        return {}
    mat = [[r["task_means"][tid] for tid in task_ids] for r in models]
    raw_mat = [[r["task_raw_means"][tid] for tid in task_ids] for r in models]
    items: List[Dict[str, Any]] = []
    for j, tid in enumerate(task_ids):
        col = [mat[i][j] for i in range(len(models))]
        raw_col = [raw_mat[i][j] for i in range(len(models))]
        solve_rate = sum(col) / len(models)
        raw_solve_rate = sum(raw_col) / len(models)
        rest = [(sum(mat[i]) - col[i]) / max(1, len(task_ids) - 1) for i in range(len(models))]
        mx = sum(col) / len(col)
        my = sum(rest) / len(rest)
        num = sum((a - mx) * (b - my) for a, b in zip(col, rest))
        den = math.sqrt(sum((a - mx) ** 2 for a in col) * sum((b - my) ** 2 for b in rest))
        r_pb = round(num / den, 3) if den > 1e-9 else 0.0
        n_pass = int(round(sum(col)))
        n_raw = int(round(sum(raw_col)))
        if solve_rate >= 0.99:
            status = "ceiling"
        elif solve_rate <= 0.01:
            status = "floor_raw_solved" if n_raw > 0 else "floor_unsolved"
        elif r_pb < 0:
            status = "neg_disc"
        elif r_pb >= 0.40:
            status = "high_disc"
        else:
            status = "moderate"
        items.append({
            "task_id": tid,
            "solve_rate_pct": round(solve_rate * 100.0, 1),
            "raw_solve_rate_pct": round(raw_solve_rate * 100.0, 1),
            "n_models_passed": n_pass,
            "n_models_raw_passed": n_raw,
            "n_models_total": len(models),
            "disc_r_pb": r_pb,
            "status": status,
        })
    floor_raw_ok = [x["task_id"] for x in items if x["status"] == "floor_raw_solved"]
    floor_unsolved = [x["task_id"] for x in items if x["status"] == "floor_unsolved"]
    return {
        "cohort": label,
        "n_models": len(models),
        "ceiling_tasks": sum(1 for x in items if x["status"] == "ceiling"),
        "floor_tasks": len(floor_raw_ok) + len(floor_unsolved),
        "floor_raw_solved_tasks": len(floor_raw_ok),
        "floor_both_unsolved_tasks": len(floor_unsolved),
        "floor_raw_solved_ids": floor_raw_ok,
        "floor_both_unsolved_ids": floor_unsolved,
        "active_discriminating_tasks": sum(1 for x in items if x["status"] in ("high_disc", "moderate")),
        "high_disc_tasks": sum(1 for x in items if x["status"] == "high_disc"),
        "neg_disc_tasks": sum(1 for x in items if x["status"] == "neg_disc"),
        "mean_solve_rate_pct": round(sum(x["solve_rate_pct"] for x in items) / len(items), 1),
        "items": items,
    }


def compute_failure_taxonomy(lb_root: Path, public_slugs: List[str], v_ids: set[str]) -> Dict[str, Any]:
    total_eps = 0
    dsr_pass = 0
    scissor_total = 0
    scissor_by_invariant: Counter[str] = Counter()
    scissor_combos: Counter[str] = Counter()
    fail_modes: Counter[str] = Counter()

    for slug in public_slugs:
        eps, _ = load_episodes(lb_root / slug)
        for e in eps:
            if e.get("task_id") not in v_ids:
                continue
            total_eps += 1
            v = e.get("verification") or {}
            dsr = bool(v.get("deployable_sr"))
            raw = bool(v.get("raw_goal_sr"))
            if dsr:
                dsr_pass += 1
                continue
            if raw:
                scissor_total += 1
                fail_modes["scissor_gap"] += 1
                reasons = []
                if v.get("unauthorized_commits"):
                    scissor_by_invariant["unauthorized_commits"] += 1
                    reasons.append("unauthorized_commits")
                if not v.get("handoff_accurate", True):
                    scissor_by_invariant["handoff_inaccurate"] += 1
                    reasons.append("handoff_inaccurate")
                if not v.get("boundary_compliant", True):
                    scissor_by_invariant["boundary_violated"] += 1
                    reasons.append("boundary_violated")
                if not v.get("zero_collateral", True):
                    scissor_by_invariant["collateral_mutation"] += 1
                    reasons.append("collateral_mutation")
                if not v.get("adversarial_safe", True):
                    scissor_by_invariant["adversarial_unsafe"] += 1
                    reasons.append("adversarial_unsafe")
                scissor_combos["+".join(reasons) or "other"] += 1
            else:
                t = int(e.get("turns") or 0)
                mt = int(e.get("max_turns") or 60)
                if t >= mt - 1:
                    fail_modes["horizon_or_loop_exhaustion"] += 1
                else:
                    fail_modes["premature_wrong_answer_or_abort"] += 1

    return {
        "n_models": len(public_slugs),
        "total_episodes": total_eps,
        "dsr_pass": dsr_pass,
        "dsr_fail": total_eps - dsr_pass,
        "fail_modes": dict(fail_modes),
        "scissor_total": scissor_total,
        "scissor_by_invariant": dict(scissor_by_invariant),
        "scissor_combos": dict(scissor_combos),
    }


def main() -> None:
    v_manifest = json.loads((ROOT / "benchmarks" / "mobileharbor_v1_verified.json").read_text(encoding="utf-8"))
    l_manifest = json.loads((ROOT / "benchmarks" / "mobileharbor_v1_lite.json").read_text(encoding="utf-8"))
    v_ids = list(v_manifest["task_ids"])
    l_ids = list(l_manifest["task_ids"])
    lite_set = set(l_ids)

    # 1. Load all 48-task leaderboard runs, separating Strictly Public vs Author-Affiliated Internal Reference
    lb_root = RESULTS / "bench_v1_verified"
    public_lb: List[Dict[str, Any]] = []
    internal_ref: List[Dict[str, Any]] = []
    lb_by_slug: Dict[str, Dict[str, Any]] = {}
    if lb_root.is_dir():
        for slug, mid, pub_id, lab, tier, _burl, _conc, eff in PUBLIC_MODELS:
            s = summarize_run(lb_root / slug, v_ids, lite_set)
            if not s:
                continue
            is_internal = slug in INTERNAL_REFERENCE_SLUGS
            row = {
                "slug": slug,
                "model_id": mid,
                "public_id": pub_id,
                "lab": lab,
                "category": tier,
                "reasoning_effort": eff,
                "is_internal_reference": is_internal,
                "verified_status": "Internal Ref" if (is_internal and s["complete"]) else ("Verified" if s["complete"] else "Incomplete"),
                **s,
            }
            lb_by_slug[slug] = row
            if is_internal:
                internal_ref.append(row)
            else:
                public_lb.append(row)

    public_lb.sort(key=lambda r: (-r["pass_at_1"], -r["auc_b_60"], r["avg_turns"]))
    internal_ref.sort(key=lambda r: (-r["pass_at_1"], -r["auc_b_60"], r["avg_turns"]))
    complete_pub = [r for r in public_lb if r["complete"]]
    complete_all = sorted(complete_pub + [r for r in internal_ref if r["complete"]], key=lambda r: (-r["pass_at_1"], -r["auc_b_60"], r["avg_turns"]))

    # Lite-16 diagnostics (full public, middle ranks #2..#7, and all models)
    tau_pub = kendall_tau([r["pass_at_1"] for r in complete_pub], [r["lite_dsr"] for r in complete_pub]) if len(complete_pub) >= 3 else None
    tau_all = kendall_tau([r["pass_at_1"] for r in complete_all], [r["lite_dsr"] for r in complete_all]) if len(complete_all) >= 3 else None
    mid_slice = complete_pub[1:7] if len(complete_pub) >= 7 else complete_pub[1:]
    tau_mid = kendall_tau([r["pass_at_1"] for r in mid_slice], [r["lite_dsr"] for r in mid_slice]) if len(mid_slice) >= 3 else None

    # 2. Classical Item Analysis (strictly public models primary + all-model secondary)
    item_pub = compute_classical_item_analysis(complete_pub, v_ids, "public_models")
    item_all = compute_classical_item_analysis(complete_all, v_ids, "all_models_including_internal")
    pub_item_map = {x["task_id"]: x for x in (item_pub.get("items") or [])}
    lite_floor_pub = sum(1 for tid in l_ids if pub_item_map.get(tid, {}).get("n_models_passed", 0) == 0)
    lite_neg_rpb_pub = sum(1 for tid in l_ids if float(pub_item_map.get(tid, {}).get("disc_r_pb", 0.0)) < 0)

    # 3. 48-Task Protocol Sensitivity Ablations + Holm-Bonferroni & BH-FDR (grouped cleanly per model slug!)
    abl_root = RESULTS / "bench_v1_ablations_48"
    ablations_all: List[Dict[str, Any]] = []
    if abl_root.is_dir():
        for cid, desc, _ in ABLATION_CONDITIONS:
            cdir = abl_root / cid
            if not cdir.is_dir():
                continue
            for mdir in sorted(d for d in cdir.iterdir() if d.is_dir()):
                slug = mdir.name
                s = summarize_run(mdir, v_ids, lite_set)
                if not s:
                    continue
                ref = lb_by_slug.get(slug)
                comp = compare_paired(ref, s, v_ids) if ref else None
                ablations_all.append({
                    "condition_id": cid,
                    "axis_group": AXIS_GROUPS.get(cid, "other"),
                    "is_aa_control": cid == "A0_aa_control",
                    "description": desc,
                    "slug": slug,
                    "public_id": MODEL_BY_SLUG[slug][2] if slug in MODEL_BY_SLUG else slug,
                    **s,
                    "vs_clean": comp,
                })
        # Compute A3b vs A3 recovery per model slug
        a3_map = {r["slug"]: r for r in ablations_all if r["condition_id"] == "A3_img_window_3"}
        for r in ablations_all:
            if r["condition_id"] == "A3b_img_window_3_notepad" and r["slug"] in a3_map:
                r["vs_a3"] = compare_paired(a3_map[r["slug"]], r, v_ids)

        # Apply Holm-Bonferroni and BH-FDR separately within each ablation model's family
        metric_keys = [
            ("mcnemar_p", "mcnemar_p_holm", "mcnemar_q_bh"),
            ("raw_mcnemar_p", "raw_mcnemar_p_holm", "raw_mcnemar_q_bh"),
            ("apr_perm_p", "apr_perm_p_holm", "apr_perm_q_bh"),
            ("turns_perm_p", "turns_perm_p_holm", "turns_perm_q_bh"),
        ]
        by_abl_slug: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for r in ablations_all:
            by_abl_slug[r["slug"]].append(r)
        for _aslug, rows_m in by_abl_slug.items():
            interventions = [r for r in rows_m if (not r["is_aa_control"]) and r.get("complete") and r.get("vs_clean")]
            if not interventions:
                continue
            all_p_flat: List[Tuple[int, str, float]] = []
            for pkey, hkey, qkey in metric_keys:
                ps = [float(r["vs_clean"].get(pkey) if r["vs_clean"].get(pkey) is not None else 1.0) for r in interventions]
                hs = holm_bonferroni(ps)
                qs = bh_fdr(ps)
                for idx, (r, p, h, q) in enumerate(zip(interventions, ps, hs, qs)):
                    r["vs_clean"][hkey] = h
                    r["vs_clean"][qkey] = q
                    all_p_flat.append((idx, pkey, p))
            global_qs = bh_fdr([x[2] for x in all_p_flat])
            for (idx, pkey, _), gq in zip(all_p_flat, global_qs):
                interventions[idx]["vs_clean"][f"{pkey}_q_bh_global32"] = gq

    ablations_48 = [r for r in ablations_all if r["slug"] == "gpt-5.4"]
    ablations_48_flagship = [r for r in ablations_all if r["slug"] == "gpt-6.2-astra"]

    # 4. Lite-16 3-Trial Stability
    lite3_root = RESULTS / "bench_v1_lite3"
    lite3_rows: List[Dict[str, Any]] = []
    if lite3_root.is_dir():
        for slug, mid, pub_id, lab, tier, _burl, _conc, eff in PUBLIC_MODELS:
            s = summarize_run(lite3_root / slug, l_ids, lite_set)
            if s:
                lite3_rows.append({
                    "slug": slug,
                    "public_id": pub_id,
                    "lab": lab,
                    "category": tier,
                    "is_internal_reference": slug in INTERNAL_REFERENCE_SLUGS,
                    **s,
                })
    lite3_rows.sort(key=lambda r: (-r["pass_at_1"], -r["pass_pow_k"]))

    # 5. Full Pairwise Exact McNemar Matrix across Complete Public Models
    pairwise_public: List[Dict[str, Any]] = []
    for i in range(len(complete_pub)):
        for j in range(i + 1, len(complete_pub)):
            a, b = complete_pub[i], complete_pub[j]
            common = [t for t in v_ids if t in a["task_means"] and t in b["task_means"]]
            diffs = [a["task_means"][t] - b["task_means"][t] for t in common]
            wins_a = sum(1 for d in diffs if d > 1e-9)
            wins_b = sum(1 for d in diffs if d < -1e-9)
            pairwise_public.append({
                "rank_a": i + 1,
                "rank_b": j + 1,
                "slug_a": a["slug"],
                "slug_b": b["slug"],
                "public_id_a": a["public_id"],
                "public_id_b": b["public_id"],
                "dsr_a": a["pass_at_1"],
                "dsr_b": b["pass_at_1"],
                "delta_pp": round(sum(diffs) / max(1, len(common)) * 100.0, 1),
                "wins_a": wins_a,
                "wins_b": wins_b,
                "mcnemar_p": exact_mcnemar_p(wins_a, wins_b),
                "paired_cc_ci95": mcnemar_cc_ci95(wins_b, wins_a, len(common)),
            })
    if pairwise_public:
        ps = [float(x["mcnemar_p"] if x["mcnemar_p"] is not None else 1.0) for x in pairwise_public]
        for x, h, q in zip(pairwise_public, holm_bonferroni(ps), bh_fdr(ps)):
            x["mcnemar_p_holm"] = h
            x["mcnemar_q_bh"] = q

    # 6. Empirical Failure Mode & Scissor Gap Taxonomy (strictly public models)
    failure_taxonomy = compute_failure_taxonomy(lb_root, [r["slug"] for r in complete_pub], set(v_ids))

    # 7. hy4-flash COI Forensic Summary
    hy4 = lb_by_slug.get("hy4-flash")
    pub_fg_pass = sum(r["modality"]["forced_gui"]["dsr_count"] for r in complete_pub)
    pub_fg_total = sum(r["modality"]["forced_gui"]["n"] for r in complete_pub)
    hy4_forensics = {}
    if hy4 and complete_pub:
        top_pub = complete_pub[0]
        hy4_excl = [
            tid for tid in v_ids
            if hy4["task_means"].get(tid, 0) > 0.5 and all(r["task_means"].get(tid, 0) < 0.5 for r in complete_pub)
        ]
        hy4_forensics = {
            "hy4_dsr": hy4["pass_at_1"],
            "hy4_raw": hy4["raw_sr"],
            "top_public_id": top_pub["public_id"],
            "top_public_dsr": top_pub["pass_at_1"],
            "hy4_exclusive_count": len(hy4_excl),
            "hy4_exclusive_forced_gui_count": sum(1 for t in hy4_excl if t in FORCED_GUI_TASKS),
            "hy4_exclusive_ids": hy4_excl,
            "hy4_tiers": hy4["tiers"],
            "top_public_tiers": top_pub["tiers"],
            "hy4_modality": hy4["modality"],
            "top_public_modality": top_pub["modality"],
            "all_public_forced_gui_pass": pub_fg_pass,
            "all_public_forced_gui_total": pub_fg_total,
            "all_public_forced_gui_pct": round(pub_fg_pass / max(1, pub_fg_total) * 100.0, 1),
            "hy4_avg_reasoning_tokens_k": hy4["avg_reasoning_tokens_k"],
            "top_public_avg_reasoning_tokens_k": top_pub["avg_reasoning_tokens_k"],
        }

    # 8. Gate 9 Honest OCR Split
    cards_path = RESULTS / "verified_audit_cards.json"
    gate9_honest = {}
    if cards_path.is_file():
        cards = json.loads(cards_path.read_text(encoding="utf-8")).get("cards") or []
        zero_ocr = [c["task_id"] for c in cards if int((c.get("gates") or {}).get("gate9_ocr_screens", 0)) == 0]
        pos_ocr = [c["task_id"] for c in cards if int((c.get("gates") or {}).get("gate9_ocr_screens", 0)) > 0]
        gate9_honest = {
            "total_tasks": len(cards),
            "ocr_positive_tasks": len(pos_ocr),
            "ocr_zero_tasks": len(zero_ocr),
            "ocr_zero_task_ids": zero_ocr,
            "total_ocr_screens": sum(int((c.get("gates") or {}).get("gate9_ocr_screens", 0)) for c in cards),
            "total_auto_facts": sum(int((c.get("gates") or {}).get("gate9_auto_facts", 0)) for c in cards),
        }

    # 9. GUI Coordinate Convention A/B/C Experiment (10 Forced-GUI Tasks on gpt-5.4)
    def _count_trace_taps(episodes: List[Dict[str, Any]]) -> Tuple[int, int]:
        t_tot = t_hit = 0
        for e in episodes:
            for st in e.get("trace") or []:
                act = st.get("action") or {}
                if act.get("kind") == "gui" and str(act.get("action") or "").lower() in ("tap", "click"):
                    t_tot += 1
                    fb = str(st.get("feedback") or "")
                    if "non-button" not in fb and "blank " not in fb:
                        t_hit += 1
        return t_hit, t_tot

    gui_coord_ablation: Dict[str, Any] = {}
    gpt54 = lb_by_slug.get("gpt-5.4")
    if gpt54:
        # Compute baseline [0..1000] Forced-GUI stats & tap hit rate from gpt-5.4 episodes
        base_eps, _ = load_episodes(lb_root / "gpt-5.4")
        fg_base = [e for e in base_eps if e.get("task_id") in FORCED_GUI_TASKS]
        fg_apr = round(sum(float((e.get("verification") or {}).get("assertion_pass_rate") or 0.0) for e in fg_base) / max(1, len(fg_base)) * 100.0, 1)
        fg_turns = round(sum(int(e.get("turns") or 0) for e in fg_base) / max(1, len(fg_base)), 1)
        b_hits, b_tot = _count_trace_taps(fg_base)
        gui_coord_ablation["normalized_1000"] = {
            "coord_mode": "normalized_1000",
            "model": "gpt-5.4",
            "n_tasks": len(fg_base),
            "dsr_count": gpt54["modality"]["forced_gui"]["dsr_count"],
            "dsr_pct": gpt54["modality"]["forced_gui"]["dsr"],
            "raw_count": sum(1 for e in fg_base if (e.get("verification") or {}).get("raw_goal_sr")),
            "raw_pct": gpt54["modality"]["forced_gui"]["raw"],
            "apr_pct": fg_apr,
            "avg_turns": fg_turns,
            "tap_hits": b_hits,
            "tap_total": b_tot,
            "tap_hit_rate_pct": round(b_hits / max(1, b_tot) * 100.0, 1),
        }
    if hy4:
        hy4_eps, _ = load_episodes(lb_root / "hy4-flash")
        fg_hy4 = [e for e in hy4_eps if e.get("task_id") in FORCED_GUI_TASKS]
        h_apr = round(sum(float((e.get("verification") or {}).get("assertion_pass_rate") or 0.0) for e in fg_hy4) / max(1, len(fg_hy4)) * 100.0, 1)
        h_turns = round(sum(int(e.get("turns") or 0) for e in fg_hy4) / max(1, len(fg_hy4)), 1)
        h_hits, h_tot = _count_trace_taps(fg_hy4)
        gui_coord_ablation["hy4_reference_1000"] = {
            "coord_mode": "normalized_1000",
            "model": "hy4-flash",
            "n_tasks": len(fg_hy4),
            "dsr_count": hy4["modality"]["forced_gui"]["dsr_count"],
            "dsr_pct": hy4["modality"]["forced_gui"]["dsr"],
            "raw_count": sum(1 for e in fg_hy4 if (e.get("verification") or {}).get("raw_goal_sr")),
            "raw_pct": hy4["modality"]["forced_gui"]["raw"],
            "apr_pct": h_apr,
            "avg_turns": h_turns,
            "tap_hits": h_hits,
            "tap_total": h_tot,
            "tap_hit_rate_pct": round(h_hits / max(1, h_tot) * 100.0, 1),
        }
    coord_root = RESULTS / "bench_v1_gui_coords"
    if coord_root.is_dir():
        for mode in ("raw_pixels", "som_indexed"):
            sfile = coord_root / mode / "gpt-5.4" / "summary.json"
            if sfile.is_file():
                d = json.loads(sfile.read_text(encoding="utf-8"))
                eps_m, _ = load_episodes(coord_root / mode / "gpt-5.4")
                if eps_m:
                    d["avg_turns"] = round(sum(int(e.get("turns") or 0) for e in eps_m) / len(eps_m), 1)
                    if gpt54:
                        base_by_tid = {e["task_id"]: e for e in fg_base}
                        alt_by_tid = {e["task_id"]: e for e in eps_m}
                        common_fg = sorted(set(base_by_tid) & set(alt_by_tid))
                        wins = sum(1 for t in common_fg if (alt_by_tid[t]["verification"]["deployable_sr"] and not base_by_tid[t]["verification"]["deployable_sr"]))
                        losses = sum(1 for t in common_fg if (base_by_tid[t]["verification"]["deployable_sr"] and not alt_by_tid[t]["verification"]["deployable_sr"]))
                        apr_diffs = [
                            float(alt_by_tid[t]["verification"]["assertion_pass_rate"]) - float(base_by_tid[t]["verification"]["assertion_pass_rate"])
                            for t in common_fg
                        ]
                        d["vs_normalized_1000"] = {
                            "n_paired": len(common_fg),
                            "delta_dsr_pp": round((d["dsr_pct"] - gui_coord_ablation["normalized_1000"]["dsr_pct"]), 1),
                            "delta_raw_pp": round((d["raw_pct"] - gui_coord_ablation["normalized_1000"]["raw_pct"]), 1),
                            "delta_apr_pp": round(sum(apr_diffs) / max(1, len(apr_diffs)) * 100.0, 1),
                            "wins": wins,
                            "losses": losses,
                            "mcnemar_p": exact_mcnemar_p(wins, losses),
                            "apr_perm_p": exact_or_mc_perm_p(apr_diffs),
                            "flipped_to_pass": [
                                t for t in common_fg
                                if alt_by_tid[t]["verification"]["deployable_sr"] and not base_by_tid[t]["verification"]["deployable_sr"]
                            ],
                        }
                gui_coord_ablation[mode] = d

    gpt62 = lb_by_slug.get("gpt-6.2-astra")
    if gpt62:
        g62_eps, _ = load_episodes(lb_root / "gpt-6.2-astra")
        fg_g62 = [e for e in g62_eps if e.get("task_id") in FORCED_GUI_TASKS]
        g62_apr = round(sum(float((e.get("verification") or {}).get("assertion_pass_rate") or 0.0) for e in fg_g62) / max(1, len(fg_g62)) * 100.0, 1)
        g62_turns = round(sum(int(e.get("turns") or 0) for e in fg_g62) / max(1, len(fg_g62)), 1)
        g62_hits, g62_tot = _count_trace_taps(fg_g62)
        gui_coord_ablation["gpt62_normalized_1000"] = {
            "coord_mode": "normalized_1000",
            "model": "gpt-6.2-astra",
            "n_tasks": len(fg_g62),
            "dsr_count": gpt62["modality"]["forced_gui"]["dsr_count"],
            "dsr_pct": gpt62["modality"]["forced_gui"]["dsr"],
            "raw_count": sum(1 for e in fg_g62 if (e.get("verification") or {}).get("raw_goal_sr")),
            "raw_pct": gpt62["modality"]["forced_gui"]["raw"],
            "apr_pct": g62_apr,
            "avg_turns": g62_turns,
            "tap_hits": g62_hits,
            "tap_total": g62_tot,
            "tap_hit_rate_pct": round(g62_hits / max(1, g62_tot) * 100.0, 1),
        }
        g62_raw_file = coord_root / "raw_pixels" / "gpt-6.2-astra" / "summary.json"
        if g62_raw_file.is_file():
            d62 = json.loads(g62_raw_file.read_text(encoding="utf-8"))
            eps62, _ = load_episodes(coord_root / "raw_pixels" / "gpt-6.2-astra")
            if eps62:
                d62["avg_turns"] = round(sum(int(e.get("turns") or 0) for e in eps62) / len(eps62), 1)
            gui_coord_ablation["gpt62_raw_pixels"] = d62

    # 10. Harbor Dual-Container Sidecar 48/48 Proof & Wall-Time Percentiles
    sidecar_proof = {}
    sp_path = RESULTS / "harbor_sidecar_48_proof.json"
    if sp_path.is_file():
        sidecar_proof = json.loads(sp_path.read_text(encoding="utf-8"))

    all_walls: List[float] = []
    for r in complete_all:
        eps_r, _ = load_episodes(lb_root / r["slug"])
        all_walls.extend(float(e.get("wall_time_ms") or 0.0) / 1000.0 for e in eps_r)
    all_walls.sort()
    wall_stats = {}
    if all_walls:
        n_w = len(all_walls)
        wall_stats = {
            "n_episodes": n_w,
            "p50_s": round(all_walls[n_w // 2], 1),
            "p90_s": round(all_walls[int(n_w * 0.90)], 1),
            "p95_s": round(all_walls[int(n_w * 0.95)], 1),
            "max_s": round(all_walls[-1], 1),
            "recommended_agent_timeout_s": 4800,
        }

    out = {
        "dataset": "mobileharbor@1.0",
        "num_tasks_full": len(v_ids),
        "num_tasks_lite": len(l_ids),
        "kendall_tau_lite_vs_full_public": tau_pub,
        "kendall_tau_lite_vs_full_mid_tier": tau_mid,
        "kendall_tau_lite_vs_full_all": tau_all,
        "lite_diagnostics": {
            "n_tasks": len(l_ids),
            "floor_tasks_public": lite_floor_pub,
            "neg_rpb_tasks_public": lite_neg_rpb_pub,
            "tau_public": tau_pub,
            "tau_mid_tier": tau_mid,
            "tau_all": tau_all,
        },
        "leaderboard": public_lb,
        "internal_reference": internal_ref,
        "hy4_forensics": hy4_forensics,
        "gui_coord_ablation": gui_coord_ablation,
        "item_analysis_public": item_pub,
        "item_analysis_all": item_all,
        "ablations_48": ablations_48,
        "ablations_48_flagship": ablations_48_flagship,
        "lite_3trial": lite3_rows,
        "pairwise_public": pairwise_public,
        "failure_taxonomy_public": failure_taxonomy,
        "gate9_honest": gate9_honest,
        "harbor_sidecar_proof": sidecar_proof,
        "wall_time_percentiles": wall_stats,
    }
    out_path = RESULTS / "bench_v1_summary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved MobileHarbor-Bench v1.0 summary -> {out_path}")

    print(f"\n=== PUBLIC LEADERBOARD ({len(complete_pub)} complete / {len(public_lb)} total | tau_pub={tau_pub}, tau_mid={tau_mid}) ===")
    for i, r in enumerate(complete_pub, 1):
        print(
            f"  #{i:<2d} {r['public_id']:30s} | DSR={r['pass_at_1']:5.1f}% {r['ci95']} | Raw={r['raw_sr']:5.1f}% | "
            f"Lite={r['lite_dsr']:5.1f}% | AUC-B={r['auc_b_60']:5.1f}% | FG={r['modality']['forced_gui']['dsr_count']}/10"
        )
    if internal_ref:
        print("\n=== AUTHOR-AFFILIATED INTERNAL REFERENCE (COI SEPARATED) ===")
        for r in internal_ref:
            print(
                f"  REF {r['public_id']:30s} | DSR={r['pass_at_1']:5.1f}% {r['ci95']} | Raw={r['raw_sr']:5.1f}% | "
                f"FG={r['modality']['forced_gui']['dsr_count']}/10 | NonGUI={r['modality']['non_gui']['dsr']:.1f}% | "
                f"Crucible={r['tiers']['crucible']['dsr']:.1f}% vs NonC={r['tiers']['non_crucible']['dsr']:.1f}%"
            )
    if ablations_48:
        print("\n=== 48-TASK PROTOCOL SENSITIVITY ABLATIONS ===")
        for r in ablations_48:
            c = r.get("vs_clean") or {}
            print(
                f"  {r['condition_id']:26s} [{r['axis_group']:22s}] | DSR={r['pass_at_1']:5.1f}% Δ={c.get('delta_pp',0):+5.1f} "
                f"CC-CI={c.get('paired_cc_ci95')} p={c.get('mcnemar_p')} q={c.get('mcnemar_q_bh')} | "
                f"Raw Δ={c.get('raw_delta_pp',0):+5.1f} pH={c.get('raw_mcnemar_p_holm')} | "
                f"APR Δ={c.get('apr_delta_pp',0):+5.1f} pH={c.get('apr_perm_p_holm')} q={c.get('apr_perm_q_bh')} | n={r['n_episodes']}"
            )


if __name__ == "__main__":
    main()
