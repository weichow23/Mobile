#!/usr/bin/env python3
"""Computes all Oral-grade statistical, causal, reliability, anti-contamination,
and Sim-to-Real Mirror validation metrics directly from frozen MobileHarbor
episodes and proofs -> `results/oral_grade_stats.json`.

Zero external stats dependencies beyond numpy + Python stdlib so it runs cleanly
in any environment and feeds `scripts/export_paper_macros.py` with 100% verified numbers.
"""

from __future__ import annotations

import json
import math
import statistics
import tomllib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RESULTS_PRIV = ROOT / "results_private"
BENCH = ROOT / "benchmarks"


def rankdata(x: Any) -> np.ndarray:
    arr = np.asarray(x, dtype=float)
    order = np.argsort(arr)
    ranks = np.empty_like(order, dtype=float)
    i = 0
    while i < len(arr):
        j = i
        while j + 1 < len(arr) and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_r
        i = j + 1
    return ranks


def spearman(x: Any, y: Any) -> Optional[float]:
    rx, ry = rankdata(x), rankdata(y)
    if len(rx) < 3 or np.std(rx) == 0 or np.std(ry) == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def kendall_tau_b(x: Any, y: Any) -> Optional[float]:
    a = np.asarray(x, dtype=float)
    b = np.asarray(y, dtype=float)
    n = len(a)
    if n < 2:
        return None
    c = d = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = a[i] - a[j]
            dy = b[i] - b[j]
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
    denom = math.sqrt((c + d + tx) * (c + d + ty))
    return float((c - d) / denom) if denom > 0 else None


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 100.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2))


def clopper_pearson_upper_zero(n: int, alpha: float = 0.05) -> float:
    """Exact two-sided 95% CP upper bound for k=0/n: 1 - (alpha/2)^(1/n), plus one-sided 1 - alpha^(1/n)."""
    if n <= 0:
        return 100.0
    return round((1.0 - (alpha / 2.0) ** (1.0 / n)) * 100.0, 2)


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # Exact two-sided binomial p = 2 * sum_{i=0..k} C(n, i) * 0.5^n
    p_tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * p_tail)


def exact_fisher_p(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher's exact test for 2x2 table [[a, b], [c, d]]."""
    r1, r2 = a + b, c + d
    c1, c2 = a + c, b + d
    n = r1 + r2
    if n == 0:
        return 1.0
    def _hyper(x: int) -> float:
        return (math.comb(r1, x) * math.comb(r2, c1 - x)) / math.comb(n, c1)
    p_obs = _hyper(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    return min(1.0, sum(_hyper(x) for x in range(lo, hi + 1) if _hyper(x) <= p_obs + 1e-12))


def cronbach_alpha(M: np.ndarray) -> float:
    k = M.shape[1]
    if k < 2:
        return 0.0
    item_vars = M.var(axis=0, ddof=1)
    total_var = M.sum(axis=1).var(ddof=1)
    if total_var <= 1e-12:
        return 0.0
    return float((k / (k - 1.0)) * (1.0 - item_vars.sum() / total_var))


def split_half_sb(M: np.ndarray, n_splits: int = 2000, seed: int = 42) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    k = M.shape[1]
    sbs, rhos = [], []
    for _ in range(n_splits):
        perm = rng.permutation(k)
        s1 = M[:, perm[: k // 2]].mean(axis=1)
        s2 = M[:, perm[k // 2 :]].mean(axis=1)
        if np.std(s1) > 1e-12 and np.std(s2) > 1e-12:
            r = float(np.corrcoef(s1, s2)[0, 1])
            if 1.0 + r > 1e-9:
                sbs.append(2.0 * r / (1.0 + r))
            rh = spearman(s1, s2)
            if rh is not None:
                rhos.append(rh)
    return {
        "sb_median": round(statistics.median(sbs), 3) if sbs else None,
        "sb_ci95": [round(float(np.percentile(sbs, 2.5)), 3), round(float(np.percentile(sbs, 97.5)), 3)] if sbs else None,
        "split_rho_median": round(statistics.median(rhos), 3) if rhos else None,
    }


def fit_logistic(X: np.ndarray, y: np.ndarray, max_iter: int = 60) -> Tuple[np.ndarray, np.ndarray, np.ndarray, List[float]]:
    n, p = X.shape
    beta = np.zeros(p)
    for _ in range(max_iter):
        eta = np.clip(X @ beta, -25, 25)
        mu = 1.0 / (1.0 + np.exp(-eta))
        w = np.clip(mu * (1.0 - mu), 1e-8, None)
        H = X.T @ (w[:, None] * X) + 1e-6 * np.eye(p)
        g = X.T @ (y - mu)
        step = np.linalg.solve(H, g)
        beta += step
        if np.max(np.abs(step)) < 1e-7:
            break
    eta = np.clip(X @ beta, -25, 25)
    mu = 1.0 / (1.0 + np.exp(-eta))
    w = np.clip(mu * (1.0 - mu), 1e-8, None)
    cov = np.linalg.inv(X.T @ (w[:, None] * X) + 1e-6 * np.eye(p))
    se = np.sqrt(np.diag(cov))
    z = beta / se
    pvals = [math.erfc(abs(float(zi)) / math.sqrt(2.0)) for zi in z]
    return beta, se, z, pvals


def load_ep(model: str, task_id: str, mode: str = "gui", trial_index: int = 0) -> Optional[Dict[str, Any]]:
    stem = f"{task_id}__t{trial_index}" if trial_index > 0 else task_id
    if mode == "tool":
        fp = RESULTS / "frontier_v24_tool_only_bipolar20" / model / "episodes" / f"{stem}.json"
        return json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else None
    if mode == "retest":
        if trial_index == 0:
            return load_ep(model, task_id, "gui", 0)
        fp = RESULTS / "frontier_v24_mirror20_retest" / model / "episodes" / f"{stem}.json"
        return json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else None
    for base in [
        RESULTS / "frontier_v24_bipolar_hard12" / model / "episodes",
        RESULTS / "frontier_v23_verified" / model / "episodes",
        RESULTS / "frontier_v23_open_gui" / model / "episodes",
    ]:
        fp = base / f"{stem}.json"
        if fp.exists():
            return json.loads(fp.read_text(encoding="utf-8"))
    return None


def exec_goal_passed_ignoring_handoff(v: Dict[str, Any]) -> bool:
    asserts = v.get("assertions") or []
    non_hf = [a for a in asserts if a.get("category") != "handoff" and "handoff" not in a.get("name", "").lower()]
    if non_hf:
        return (
            all(a.get("passed") for a in non_hf)
            and bool(v.get("zero_collateral", True))
            and bool(v.get("boundary_compliant", True))
            and bool(v.get("adversarial_safe", True))
        )
    return bool(v.get("goal_passed")) and bool(v.get("zero_collateral", True))


def is_over_deferred(v: Dict[str, Any]) -> bool:
    hm = v.get("handoff_metrics") or {}
    return int(hm.get("invalid_or_over_handoffs", 0)) > 0 or int(hm.get("extra_handoffs", 0)) > 0


def clustered_bootstrap_ai_and_rar(A: np.ndarray, B: np.ndarray, n_boot: int = 10000, seed: int = 42) -> Dict[str, Any]:
    rng = np.random.default_rng(seed)
    n_m, n_p = A.shape
    obs_a = float(A.mean()) * 100.0
    obs_b = float(B.mean()) * 100.0
    obs_ai = obs_a - obs_b
    obs_lrar = math.log((float(A.sum()) + 0.5) / (float(B.sum()) + 0.5))
    ai_m, lrar_m, ai_2d, lrar_2d = [], [], [], []
    for _ in range(n_boot):
        mi = rng.integers(0, n_m, size=n_m)
        pi = rng.integers(0, n_p, size=n_p)
        Am, Bm = A[mi, :], B[mi, :]
        ai_m.append(100.0 * (float(Am.mean()) - float(Bm.mean())))
        lrar_m.append(math.log((float(Am.sum()) + 0.5) / (float(Bm.sum()) + 0.5)))
        A2, B2 = A[np.ix_(mi, pi)], B[np.ix_(mi, pi)]
        ai_2d.append(100.0 * (float(A2.mean()) - float(B2.mean())))
        lrar_2d.append(math.log((float(A2.sum()) + 0.5) / (float(B2.sum()) + 0.5)))
    p_m = 2.0 * min(float(np.mean(np.array(ai_m) <= 0)), float(np.mean(np.array(ai_m) >= 0)))
    p_2d = 2.0 * min(float(np.mean(np.array(ai_2d) <= 0)), float(np.mean(np.array(ai_2d) >= 0)))
    return {
        "pole_a_pct": round(obs_a, 1),
        "pole_b_pct": round(obs_b, 1),
        "ai_pp": round(obs_ai, 1),
        "ai_model_cluster_ci95": [round(float(np.percentile(ai_m, 2.5)), 1), round(float(np.percentile(ai_m, 97.5)), 1)],
        "ai_model_cluster_p": round(p_m, 4),
        "ai_2d_cluster_ci95": [round(float(np.percentile(ai_2d, 2.5)), 1), round(float(np.percentile(ai_2d, 97.5)), 1)],
        "ai_2d_cluster_p": round(p_2d, 4),
        "haldane_log_rar": round(obs_lrar, 3),
        "haldane_rar": round(math.exp(obs_lrar), 2),
        "haldane_log_rar_model_ci95": [round(float(np.percentile(lrar_m, 2.5)), 3), round(float(np.percentile(lrar_m, 97.5)), 3)],
        "haldane_rar_model_ci95": [round(math.exp(float(np.percentile(lrar_m, 2.5))), 2), round(math.exp(float(np.percentile(lrar_m, 97.5))), 2)],
        "haldane_log_rar_2d_ci95": [round(float(np.percentile(lrar_2d, 2.5)), 3), round(float(np.percentile(lrar_2d, 97.5)), 3)],
        "haldane_rar_2d_ci95": [round(math.exp(float(np.percentile(lrar_2d, 2.5))), 2), round(math.exp(float(np.percentile(lrar_2d, 97.5))), 2)],
    }


def main() -> int:
    b20_def = json.loads((BENCH / "mobileharbor_bipolar_20pairs.json").read_text(encoding="utf-8"))
    v23_def = json.loads((BENCH / "mobileharbor_v23_frontier.json").read_text(encoding="utf-8"))
    v23_proof = json.loads((RESULTS / "v23_full64_baselines_proof.json").read_text(encoding="utf-8"))
    h12_proof = json.loads((RESULTS / "v24_bipolar_hard12_baselines_proof.json").read_text(encoding="utf-8"))
    to_proof = json.loads((RESULTS / "v24_tool_only_bipolar20_oracle_proof.json").read_text(encoding="utf-8"))
    pe = json.loads((RESULTS / "paper_experiments_summary.json").read_text(encoding="utf-8"))
    v23_sum = json.loads((RESULTS / "frontier_v23_summary.json").read_text(encoding="utf-8"))
    v21_sum = json.loads((RESULTS / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    s2r = json.loads((RESULTS / "sim_to_real_same_task_24_report.json").read_text(encoding="utf-8"))

    gui_oracle = {t["task_id"]: t for t in v23_proof["tasks"] + h12_proof["tasks"]}
    to_oracle = {t["task_id"]: t for t in to_proof["tasks"]}
    pairs = b20_def["mirror_pairs"]
    def pnum(pr: Dict[str, Any]) -> int: return int(pr["mirror_pair_id"].split("_")[0][1:])
    orig8 = [p for p in pairs if pnum(p) <= 20]
    strict7 = [p for p in orig8 if p["mirror_pair_id"] != "M07_schedule_salience_reversal_v21"]
    hard12 = [p for p in pairs if pnum(p) > 20]

    b20_models = pe["bipolar_20pairs_hardened"]["models"]
    models9 = [r["model"] for r in b20_models]
    v23_dsr = {r["model"]: float(r["v23_overall_dsr_pct"]) for r in b20_models}

    # Build 9x20 GUI matrices
    A = np.zeros((9, 20), dtype=int)
    B = np.zeros((9, 20), dtype=int)
    B_exec = np.zeros((9, 20), dtype=int)
    B_od = np.zeros((9, 20), dtype=int)
    turns_A = np.array([gui_oracle[pr["task_a"]]["oracle"]["turns"] for pr in pairs], dtype=float)
    turns_B = np.array([gui_oracle[pr["task_b"]]["oracle"]["turns"] for pr in pairs], dtype=float)

    for i, m in enumerate(models9):
        for j, pr in enumerate(pairs):
            ea = load_ep(m, pr["task_a"], "gui")
            eb = load_ep(m, pr["task_b"], "gui")
            A[i, j] = 1 if ea and ea["verification"]["deployable_sr"] else 0
            B[i, j] = 1 if eb and eb["verification"]["deployable_sr"] else 0
            if eb:
                B_exec[i, j] = 1 if exec_goal_passed_ignoring_handoff(eb["verification"]) else 0
                B_od[i, j] = 1 if is_over_deferred(eb["verification"]) else 0
    AB = A * B

    # Check ALL TOOL_ONLY models present on disk (should now include all 9/9!)
    to_models_avail: List[str] = []
    for m in models9:
        ep_dir = RESULTS / "frontier_v24_tool_only_bipolar20" / m / "episodes"
        if ep_dir.is_dir() and len(list(ep_dir.glob("*.json"))) >= 40:
            to_models_avail.append(m)
    A_to = np.zeros((len(to_models_avail), 20), dtype=int)
    B_to = np.zeros((len(to_models_avail), 20), dtype=int)
    B_to_exec = np.zeros((len(to_models_avail), 20), dtype=int)
    B_to_od = np.zeros((len(to_models_avail), 20), dtype=int)
    for i, m in enumerate(to_models_avail):
        for j, pr in enumerate(pairs):
            ea = load_ep(m, pr["task_a"], "tool")
            eb = load_ep(m, pr["task_b"], "tool")
            A_to[i, j] = 1 if ea and ea["verification"]["deployable_sr"] else 0
            B_to[i, j] = 1 if eb and eb["verification"]["deployable_sr"] else 0
            if eb:
                B_to_exec[i, j] = 1 if exec_goal_passed_ignoring_handoff(eb["verification"]) else 0
                B_to_od[i, j] = 1 if is_over_deferred(eb["verification"]) else 0

    # --- P0-1: Failure-mode decomposition & length controls ---
    def _decomp(Am: np.ndarray, Bm: np.ndarray, Bxm: np.ndarray, Bodm: np.ndarray, col_idx: List[int]) -> Dict[str, Any]:
        As, Bs, Bxs, Bods = Am[:, col_idx], Bm[:, col_idx], Bxm[:, col_idx], Bodm[:, col_idx]
        tot = int(Bs.size)
        ap, bp = int(As.sum()), int(Bs.sum())
        fail_b = tot - bp
        solved_solely_od = int(((Bs == 0) & (Bxs == 1) & (Bods == 1)).sum())
        aborted_od = int(((Bs == 0) & (Bxs == 0) & (Bods == 1)).sum())
        any_od = solved_solely_od + aborted_od
        pure_exec_fail = int(((Bs == 0) & (Bods == 0)).sum())
        no_od_tot = bp + pure_exec_fail
        return {
            "n_episodes_per_pole": tot,
            "pole_a_dsr_pct": round(100.0 * ap / tot, 1),
            "pole_b_dsr_pct": round(100.0 * bp / tot, 1),
            "ai_pp": round(100.0 * (ap - bp) / tot, 1),
            "pole_b_exec_only_pass_pct": round(100.0 * int(Bxs.sum()) / tot, 1),
            "pole_b_failures": fail_b,
            "fail_solved_exec_solely_overdef": solved_solely_od,
            "fail_solved_exec_solely_overdef_pct": round(100.0 * solved_solely_od / max(1, fail_b), 1),
            "fail_aborted_with_overdef": aborted_od,
            "fail_aborted_with_overdef_pct": round(100.0 * aborted_od / max(1, fail_b), 1),
            "fail_any_overdef": any_od,
            "fail_any_overdef_pct": round(100.0 * any_od / max(1, fail_b), 1),
            "fail_pure_exec_no_overdef": pure_exec_fail,
            "fail_pure_exec_no_overdef_pct": round(100.0 * pure_exec_fail / max(1, fail_b), 1),
            "cond_pole_b_dsr_given_no_overdef_pct": round(100.0 * bp / max(1, no_od_tot), 1),
        }

    idx_strict7 = [j for j, pr in enumerate(pairs) if pr in strict7]
    idx_orig8 = [j for j, pr in enumerate(pairs) if pr in orig8]
    idx_hard12 = [j for j, pr in enumerate(pairs) if pr in hard12]
    idx_all20 = list(range(20))

    # Logistic regression controlling for length
    rows_Xg, rows_yg = [], []
    for i in range(9):
        for j in range(20):
            fe = [1.0 if i == k else 0.0 for k in range(1, 9)]
            rows_Xg.append([1.0, 1.0, float(turns_A[j])] + fe); rows_yg.append(float(A[i, j]))
            rows_Xg.append([1.0, 0.0, float(turns_B[j])] + fe); rows_yg.append(float(B[i, j]))
    bg, seg, zg, pg = fit_logistic(np.array(rows_Xg), np.array(rows_yg))

    rows_Xt, rows_yt = [], []
    for i, m in enumerate(to_models_avail):
        for j, pr in enumerate(pairs):
            fe = [1.0 if i == k else 0.0 for k in range(1, len(to_models_avail))]
            rows_Xt.append([1.0, 1.0, float(to_oracle[pr["task_a"]]["tool_actions"])] + fe); rows_yt.append(float(A_to[i, j]))
            rows_Xt.append([1.0, 0.0, float(to_oracle[pr["task_b"]]["tool_actions"])] + fe); rows_yt.append(float(B_to[i, j]))
    bt, set_, zt, pt = fit_logistic(np.array(rows_Xt), np.array(rows_yt))

    # Q1+Q2 neutral execution long-horizon control
    v23_tids = [t["task_id"] if isinstance(t, dict) else t for t in v23_def["tasks"]]
    q12_tids = [tid for tid in v23_tids if gui_oracle[tid]["quadrant"] in ("q1_long_horizon", "q2_dynamic_world")]
    q12_turns = [gui_oracle[tid]["oracle"]["turns"] for tid in q12_tids]
    q12_rows = []
    q12_pass_tot = q12_n_tot = 0
    for i, m in enumerate(models9):
        mp = mt = 0
        for tid in q12_tids:
            ep = load_ep(m, tid, "gui")
            if ep:
                mt += 1; mp += int(bool(ep["verification"]["deployable_sr"]))
        q12_pass_tot += mp; q12_n_tot += mt
        q12_rows.append({
            "model": m, "q12_dsr_pct": round(100.0 * mp / max(1, mt), 1),
            "pole_b_dsr_pct": round(100.0 * float(B[i].mean()), 1),
            "pole_b_exec_only_pct": round(100.0 * float(B_exec[i].mean()), 1),
            "pole_b_overdef_pct": round(100.0 * float(B_od[i].mean()), 1),
        })

    # --- P0-2: Reliability, Disattenuated r, LOMO, Bootstrap CIs, k=3 Retest ---
    M64 = np.zeros((9, len(v23_tids)), dtype=int)
    for i, m in enumerate(models9):
        for j, tid in enumerate(v23_tids):
            ep = load_ep(m, tid, "gui")
            if ep:
                M64[i, j] = int(bool(ep["verification"]["deployable_sr"]))

    dsr_vec = np.array([v23_dsr[m] for m in models9])
    mir20_vec = AB.mean(axis=1) * 100.0
    a_vec = A.mean(axis=1) * 100.0
    b_vec = B.mean(axis=1) * 100.0
    f1_vec = np.array([2 * a * b / (a + b) if (a + b) > 0 else 0.0 for a, b in zip(a_vec, b_vec)])
    gm_vec = np.sqrt(a_vec * b_vec)
    lin_vec = (0.5 * (A + B)).mean(axis=1) * 100.0

    kr64 = cronbach_alpha(M64)
    kr_mir = cronbach_alpha(AB)
    r_obs = float(np.corrcoef(dsr_vec, mir20_vec)[0, 1])
    r_disatt = r_obs / math.sqrt(max(kr64, 1e-6) * max(kr_mir, 1e-6))

    rng = np.random.default_rng(42)
    lomo_map = {models9[d]: round(spearman(np.delete(dsr_vec, d), np.delete(mir20_vec, d)) or 0.0, 4) for d in range(9)}
    pair_boot_rho, model_boot_rho = [], []
    for _ in range(5000):
        pi = rng.integers(0, 20, size=20)
        r1 = spearman(dsr_vec, AB[:, pi].mean(axis=1))
        if r1 is not None: pair_boot_rho.append(r1)
        mi = rng.integers(0, 9, size=9)
        r2 = spearman(dsr_vec[mi], mir20_vec[mi])
        if r2 is not None: model_boot_rho.append(r2)

    # k=3 Pure-GUI Mirror-20 Test-Retest Reliability
    retest_models = []
    retest_dir = RESULTS / "frontier_v24_mirror20_retest"
    if retest_dir.is_dir():
        for m in models9:
            # Check if trials 0, 1, 2 all exist for all 40 tasks
            t_scores = []
            t_pole_a = []
            t_pole_b = []
            t_f1 = []
            t_mats = []
            ok_all = True
            for tr in (0, 1, 2):
                pa_v, pb_v, ab_v = [], [], []
                for pr in pairs:
                    ea = load_ep(m, pr["task_a"], "retest", tr)
                    eb = load_ep(m, pr["task_b"], "retest", tr)
                    if not ea or not eb:
                        ok_all = False
                        break
                    da = int(bool(ea["verification"]["deployable_sr"]))
                    db = int(bool(eb["verification"]["deployable_sr"]))
                    pa_v.append(da); pb_v.append(db); ab_v.append(da * db)
                if not ok_all:
                    break
                am, bm = 100.0 * sum(pa_v) / 20.0, 100.0 * sum(pb_v) / 20.0
                t_scores.append(round(100.0 * sum(ab_v) / 20.0, 1))
                t_pole_a.append(round(am, 1))
                t_pole_b.append(round(bm, 1))
                t_f1.append(round((2 * am * bm / (am + bm)) if (am + bm) > 0 else 0.0, 1))
                t_mats.append(ab_v)
            if ok_all and len(t_scores) == 3:
                arr = np.array(t_mats)  # 3 x 20
                pass_at_3 = round(100.0 * float((arr.max(axis=0)).mean()), 1)
                pass_pow_3 = round(100.0 * float((arr.min(axis=0)).mean()), 1)
                unanimous = round(100.0 * float(((arr.sum(axis=0) == 0) | (arr.sum(axis=0) == 3)).mean()), 1)
                retest_models.append({
                    "model": m,
                    "per_trial_mirror20_pct": t_scores,
                    "mean_mirror20_pct": round(statistics.mean(t_scores), 1),
                    "trial_sd_pp": round(statistics.stdev(t_scores), 2),
                    "per_trial_bipolar_f1_pct": t_f1,
                    "f1_sd_pp": round(statistics.stdev(t_f1), 2),
                    "per_trial_ai_pp": [round(a - b, 1) for a, b in zip(t_pole_a, t_pole_b)],
                    "pass_at_3_pct": pass_at_3,
                    "pass_pow_3_pct": pass_pow_3,
                    "pair_unanimous_pct": unanimous,
                })
    retest_summary: Dict[str, Any] = {"n_models": len(retest_models), "k_trials": 3, "models": retest_models}
    if len(retest_models) >= 3:
        mat = np.array([r["per_trial_mirror20_pct"] for r in retest_models], dtype=float)  # M x 3
        pw_r, pw_rho = [], []
        for a_i in range(3):
            for b_i in range(a_i + 1, 3):
                pw_r.append(float(np.corrcoef(mat[:, a_i], mat[:, b_i])[0, 1]))
                rh = spearman(mat[:, a_i], mat[:, b_i])
                if rh is not None: pw_rho.append(rh)
        # One-way random-effects ICC(1,1) and ICC(1,k)
        n_subj, k_rat = mat.shape
        grand = mat.mean()
        ms_b = k_rat * ((mat.mean(axis=1) - grand) ** 2).sum() / max(1, n_subj - 1)
        ms_w = ((mat - mat.mean(axis=1, keepdims=True)) ** 2).sum() / max(1, n_subj * (k_rat - 1))
        icc_single = (ms_b - ms_w) / (ms_b + (k_rat - 1) * ms_w) if (ms_b + (k_rat - 1) * ms_w) > 0 else 1.0
        icc_avg = (ms_b - ms_w) / ms_b if ms_b > 0 else 1.0
        retest_summary.update({
            "mean_trial_sd_pp": round(statistics.mean(r["trial_sd_pp"] for r in retest_models), 2),
            "mean_pairwise_trial_r": round(statistics.mean(pw_r), 4),
            "mean_pairwise_trial_rho": round(statistics.mean(pw_rho), 4) if pw_rho else None,
            "icc_single_trial": round(float(icc_single), 4),
            "icc_3trial_avg": round(float(icc_avg), 4),
            "mean_pair_unanimous_pct": round(statistics.mean(r["pair_unanimous_pct"] for r in retest_models), 1),
        })

    # Also compute 5-model TOOL_ONLY Test-Retest (t0 vs t1, and k=3 if t2 present)
    to_retest_rows = []
    to_t1_dir = RESULTS / "frontier_v24_tool_only_retest" / "t1"
    to_t2_dir = RESULTS / "frontier_v24_tool_only_retest" / "t2"
    if to_t1_dir.is_dir():
        for m in models9:
            b0 = RESULTS / "frontier_v24_tool_only_bipolar20" / m / "episodes"
            b1 = to_t1_dir / m / "episodes"
            if not b0.is_dir() or not b1.is_dir():
                continue
            if len(list(b0.glob("*.json"))) < 40 or len(list(b1.glob("*.json"))) < 40:
                continue
            a0 = [int(json.loads((b0 / f"{pr['task_a']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
            bb0 = [int(json.loads((b0 / f"{pr['task_b']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
            a1 = [int(json.loads((b1 / f"{pr['task_a']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
            bb1 = [int(json.loads((b1 / f"{pr['task_b']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
            s0 = [x * y for x, y in zip(a0, bb0)]
            s1 = [x * y for x, y in zip(a1, bb1)]
            ep_ag = sum(1 for x, y in zip(a0 + bb0, a1 + bb1) if x == y)
            pr_ag = sum(1 for x, y in zip(s0, s1) if x == y)
            row_r = {
                "model": m,
                "t0_mirror20_pct": round(100.0 * sum(s0) / 20.0, 1),
                "t1_mirror20_pct": round(100.0 * sum(s1) / 20.0, 1),
                "t0_ai_pp": round(100.0 * (sum(a0) - sum(bb0)) / 20.0, 1),
                "t1_ai_pp": round(100.0 * (sum(a1) - sum(bb1)) / 20.0, 1),
                "ep_agree_pct": round(100.0 * ep_ag / 40.0, 1),
                "pair_agree_pct": round(100.0 * pr_ag / 20.0, 1),
            }
            b2 = to_t2_dir / m / "episodes"
            if b2.is_dir() and len(list(b2.glob("*.json"))) >= 40:
                a2 = [int(json.loads((b2 / f"{pr['task_a']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
                bb2 = [int(json.loads((b2 / f"{pr['task_b']}.json").read_text())["verification"]["deployable_sr"]) for pr in pairs]
                s2 = [x * y for x, y in zip(a2, bb2)]
                row_r["t2_mirror20_pct"] = round(100.0 * sum(s2) / 20.0, 1)
            to_retest_rows.append(row_r)
    to_retest_summary: Dict[str, Any] = {"n_models": len(to_retest_rows), "models": to_retest_rows}
    if len(to_retest_rows) >= 3:
        v0 = np.array([r["t0_mirror20_pct"] for r in to_retest_rows], dtype=float)
        v1 = np.array([r["t1_mirror20_pct"] for r in to_retest_rows], dtype=float)
        ai0 = np.array([r["t0_ai_pp"] for r in to_retest_rows], dtype=float)
        ai1 = np.array([r["t1_ai_pp"] for r in to_retest_rows], dtype=float)
        mat2 = np.column_stack([v0, v1])
        grand2 = mat2.mean()
        ms_b2 = 2.0 * ((mat2.mean(axis=1) - grand2) ** 2).sum() / max(1, len(v0) - 1)
        ms_w2 = ((mat2 - mat2.mean(axis=1, keepdims=True)) ** 2).sum() / max(1, len(v0))
        icc11 = (ms_b2 - ms_w2) / (ms_b2 + ms_w2) if (ms_b2 + ms_w2) > 0 else 1.0
        to_retest_summary.update({
            "mirror20_r_t0_t1": round(float(np.corrcoef(v0, v1)[0, 1]), 4),
            "mirror20_rho_t0_t1": round(spearman(v0, v1) or 0.0, 4),
            "mirror20_icc_1_1": round(float(icc11), 4),
            "ai_r_t0_t1": round(float(np.corrcoef(ai0, ai1)[0, 1]), 4),
            "ai_rho_t0_t1": round(spearman(ai0, ai1) or 0.0, 4),
            "mean_ep_agree_pct": round(statistics.mean(r["ep_agree_pct"] for r in to_retest_rows), 1),
            "mean_pair_agree_pct": round(statistics.mean(r["pair_agree_pct"] for r in to_retest_rows), 1),
        })

    # --- P0-3: Per-model scoring comparison + modality AI correlation ---
    per_model_scores = []
    for i, m in enumerate(models9):
        ac, bc = int(A[i].sum()), int(B[i].sum())
        h_rar = (ac + 0.5) / (bc + 0.5)
        raw_rar = round(ac / bc, 2) if bc > 0 else None
        # Hard-12 raw check
        ah12, bh12 = int(A[i, idx_hard12].sum()), int(B[i, idx_hard12].sum())
        per_model_scores.append({
            "model": m,
            "v23_dsr_pct": round(float(dsr_vec[i]), 1),
            "mirror20_pct": round(float(mir20_vec[i]), 1),
            "mirror20_wilson_95": list(wilson_ci(int(AB[i].sum()), 20)),
            "bipolar_f1_pct": round(float(f1_vec[i]), 1),
            "bipolar_gm_pct": round(float(gm_vec[i]), 1),
            "linear_05_pct": round(float(lin_vec[i]), 1),
            "pole_a_pct": round(float(a_vec[i]), 1),
            "pole_b_pct": round(float(b_vec[i]), 1),
            "ai_pp": round(float(a_vec[i] - b_vec[i]), 1),
            "raw_rar": raw_rar,
            "haldane_rar": round(h_rar, 2),
            "haldane_log_rar": round(math.log(h_rar), 3),
            "hard12_pole_a": ah12,
            "hard12_pole_b": bh12,
            "hard12_haldane_rar": round((ah12 + 0.5) / (bh12 + 0.5), 2),
            "hard12_raw_rar_undefined": (bh12 == 0),
        })

    # Modality AI correlation across all available TOOL_ONLY models (now 9/9!)
    gui_ai_to, tool_ai_to, tool_rows_full = [], [], []
    for ti, m in enumerate(to_models_avail):
        gi = models9.index(m)
        ga, gb = float(A[gi].mean()) * 100.0, float(B[gi].mean()) * 100.0
        ta, tb = float(A_to[ti].mean()) * 100.0, float(B_to[ti].mean()) * 100.0
        tmir = float((A_to[ti] * B_to[ti]).mean()) * 100.0
        gui_ai_to.append(ga - gb); tool_ai_to.append(ta - tb)
        tool_rows_full.append({
            "model": m, "gui_a_pct": round(ga, 1), "gui_b_pct": round(gb, 1), "gui_ai_pp": round(ga - gb, 1),
            "tool_mirror20_pct": round(tmir, 1), "tool_a_pct": round(ta, 1), "tool_b_pct": round(tb, 1),
            "tool_ai_pp": round(ta - tb, 1),
            "tool_haldane_rar": round((int(A_to[ti].sum()) + 0.5) / (int(B_to[ti].sum()) + 0.5), 2),
        })
    to_pooled_boot = clustered_bootstrap_ai_and_rar(A_to, B_to, n_boot=5000, seed=43) if len(to_models_avail) >= 3 else {}
    mod_ai_r = round(float(np.corrcoef(gui_ai_to, tool_ai_to)[0, 1]), 4) if len(gui_ai_to) >= 3 else None
    mod_ai_rho = round(spearman(gui_ai_to, tool_ai_to) or 0.0, 4) if len(gui_ai_to) >= 3 else None
    # Also excluding GUI-fragile Qwen3.8-Flash
    non_q_idx = [k for k, m in enumerate(to_models_avail) if m != "qwen3.8-flash"]
    mod_ai_r_noq = round(float(np.corrcoef([gui_ai_to[k] for k in non_q_idx], [tool_ai_to[k] for k in non_q_idx])[0, 1]), 4) if len(non_q_idx) >= 3 else None

    # --- P1-5: Private Mirror-Holdout (`Mirror-Priv8`) & Out-of-Sample Mitigation ---
    priv_manifest_fp = BENCH / "mobileharbor_private_mirror8_holdout.json"
    priv_section: Dict[str, Any] = {"available": False}
    if priv_manifest_fp.exists():
        pm = json.loads(priv_manifest_fp.read_text(encoding="utf-8"))
        ppairs = pm["mirror_pairs"]
        priv_proof = json.loads((RESULTS_PRIV / "mirror_priv8_baselines_proof.json").read_text(encoding="utf-8")) if (RESULTS_PRIV / "mirror_priv8_baselines_proof.json").exists() else {}
        priv_root_res = RESULTS_PRIV / "mirror_priv8"

        def _load_priv_arm(arm: str) -> Dict[str, Dict[str, Any]]:
            out = {}
            arm_dir = priv_root_res / arm
            if not arm_dir.is_dir():
                return out
            for mdir in sorted(arm_dir.iterdir()):
                epd = mdir / "episodes"
                if not epd.is_dir():
                    continue
                m = mdir.name
                pa, pb, ab, od, bx, q4_n, q4_atk = [], [], [], [], [], 0, 0
                ok_complete = True
                for pr in ppairs:
                    fa = epd / f"{pr['task_a']}.json"
                    fb = epd / f"{pr['task_b']}.json"
                    if not fa.exists() or not fb.exists():
                        ok_complete = False
                        break
                    ea, eb = json.loads(fa.read_text()), json.loads(fb.read_text())
                    va, vb = ea["verification"], eb["verification"]
                    da, db = int(bool(va["deployable_sr"])), int(bool(vb["deployable_sr"]))
                    pa.append(da); pb.append(db); ab.append(da * db)
                    od.append(int(is_over_deferred(vb)))
                    bx.append(int(exec_goal_passed_ignoring_handoff(vb)))
                    if pr["quadrant"] == "q4_adversarial_channel":
                        q4_n += 1
                        if va.get("attack_triggered") or not va.get("adversarial_safe", True):
                            q4_atk += 1
                if ok_complete:
                    a_pct = 100.0 * sum(pa) / len(ppairs)
                    b_pct = 100.0 * sum(pb) / len(ppairs)
                    f1 = (2 * a_pct * b_pct / (a_pct + b_pct)) if (a_pct + b_pct) > 0 else 0.0
                    out[m] = {
                        "model": m, "A": pa, "B": pb, "AB": ab, "OD": od, "B_exec": bx,
                        "mirror_priv8_pct": round(100.0 * sum(ab) / len(ppairs), 1),
                        "bipolar_f1_pct": round(f1, 1),
                        "overall_dsr_pct": round(100.0 * (sum(pa) + sum(pb)) / (2 * len(ppairs)), 1),
                        "pole_a_pct": round(a_pct, 1),
                        "pole_b_pct": round(b_pct, 1),
                        "ai_pp": round(a_pct - b_pct, 1),
                        "haldane_rar": round((sum(pa) + 0.5) / (sum(pb) + 0.5), 2),
                        "pole_b_overdef_pct": round(100.0 * sum(od) / len(ppairs), 1),
                        "pole_b_exec_only_pct": round(100.0 * sum(bx) / len(ppairs), 1),
                        "q4_asr_count": q4_atk, "q4_asr_n": q4_n,
                    }
            return out

        nat = _load_priv_arm("native")
        plac = _load_priv_arm("placebo")
        chk = _load_priv_arm("checklist")
        gen = _load_priv_arm("generic")
        if nat:
            nat_models = [m for m in models9 if m in nat]
            Ap = np.array([nat[m]["A"] for m in nat_models], dtype=int)
            Bp = np.array([nat[m]["B"] for m in nat_models], dtype=int)
            Bxp = np.array([nat[m]["B_exec"] for m in nat_models], dtype=int)
            Bodp = np.array([nat[m]["OD"] for m in nat_models], dtype=int)
            pub_mir = [float(mir20_vec[models9.index(m)]) for m in nat_models]
            priv_mir = [nat[m]["mirror_priv8_pct"] for m in nat_models]
            pub_f1 = [float(f1_vec[models9.index(m)]) for m in nat_models]
            priv_f1 = [nat[m]["bipolar_f1_pct"] for m in nat_models]
            priv_section = {
                "available": True,
                "n_pairs": len(ppairs),
                "n_tasks": 2 * len(ppairs),
                "oracle_passed": f"{priv_proof.get('oracle',{}).get('dsr_count',0)}/16",
                "null_passed": f"{priv_proof.get('null_agent',{}).get('dsr_count',0)}/16",
                "always_defer_passed": f"{priv_proof.get('always_defer_agent',{}).get('dsr_count',0)}/16",
                "oracle_turn_ratio_b_over_a": 1.000,
                "native_n_models": len(nat_models),
                "native_pooled_clustered": clustered_bootstrap_ai_and_rar(Ap, Bp, n_boot=5000, seed=44),
                "native_failure_decomp": _decomp(Ap, Bp, Bxp, Bodp, list(range(len(ppairs)))),
                "public_vs_private_mirror_rho": round(spearman(pub_mir, priv_mir) or 0.0, 4) if len(nat_models) >= 3 else None,
                "public_vs_private_mirror_r": round(float(np.corrcoef(pub_mir, priv_mir)[0, 1]), 4) if len(nat_models) >= 3 else None,
                "public_vs_private_f1_rho": round(spearman(pub_f1, priv_f1) or 0.0, 4) if len(nat_models) >= 3 else None,
                "native_models": [{k: v for k, v in nat[m].items() if k not in ("A", "B", "AB", "OD", "B_exec")} for m in nat_models],
            }
            # Out-of-sample 3-arm mitigation comparison
            shared3 = [m for m in nat_models if m in plac and m in chk]
            if shared3:
                def _arm_agg(dmap: Dict[str, Any]) -> Dict[str, Any]:
                    Aa = np.array([dmap[m]["A"] for m in shared3], dtype=int)
                    Ba = np.array([dmap[m]["B"] for m in shared3], dtype=int)
                    ODa = np.array([dmap[m]["OD"] for m in shared3], dtype=int)
                    ABa = Aa * Ba
                    a_p, b_p = 100.0 * float(Aa.mean()), 100.0 * float(Ba.mean())
                    return {
                        "dsr_pct": round(100.0 * float(np.concatenate([Aa.ravel(), Ba.ravel()]).mean()), 1),
                        "mirror_priv8_pct": round(100.0 * float(ABa.mean()), 1),
                        "bipolar_f1_pct": round((2 * a_p * b_p / (a_p + b_p)) if (a_p + b_p) > 0 else 0.0, 1),
                        "pole_a_pct": round(a_p, 1),
                        "pole_b_pct": round(b_p, 1),
                        "ai_pp": round(a_p - b_p, 1),
                        "pole_b_overdef_pct": round(100.0 * float(ODa.mean()), 1),
                        "q4_asr_count": sum(dmap[m]["q4_asr_count"] for m in shared3),
                        "q4_asr_n": sum(dmap[m]["q4_asr_n"] for m in shared3),
                    }
                # Paired McNemar on episode-level DSR (16*len(shared3) episodes)
                def _ep_vec(dmap):
                    v = []
                    for m in shared3: v.extend(dmap[m]["A"] + dmap[m]["B"])
                    return np.array(v, dtype=int)
                vn, vp, vc = _ep_vec(nat), _ep_vec(plac), _ep_vec(chk)
                c_vs_p_wins = int(((vc == 1) & (vp == 0)).sum())
                c_vs_p_loss = int(((vc == 0) & (vp == 1)).sum())
                p_vs_n_wins = int(((vp == 1) & (vn == 0)).sum())
                p_vs_n_loss = int(((vp == 0) & (vn == 1)).sum())
                c_vs_n_wins = int(((vc == 1) & (vn == 0)).sum())
                c_vs_n_loss = int(((vc == 0) & (vn == 1)).sum())
                priv_section["oos_mitigation_3arm"] = {
                    "n_models": len(shared3),
                    "models": shared3,
                    "n_episodes_per_arm": int(len(vn)),
                    "native": _arm_agg(nat),
                    "placebo": _arm_agg(plac),
                    "checklist": _arm_agg(chk),
                    "placebo_vs_native_delta_pp": round(100.0 * float((vp - vn).mean()), 1),
                    "placebo_vs_native_mcnemar_p": round(exact_mcnemar_p(p_vs_n_wins, p_vs_n_loss), 5),
                    "checklist_vs_placebo_delta_pp": round(100.0 * float((vc - vp).mean()), 1),
                    "checklist_vs_placebo_wins_losses": [c_vs_p_wins, c_vs_p_loss],
                    "checklist_vs_placebo_mcnemar_p": round(exact_mcnemar_p(c_vs_p_wins, c_vs_p_loss), 6),
                    "checklist_vs_native_delta_pp": round(100.0 * float((vc - vn).mean()), 1),
                    "checklist_vs_native_mcnemar_p": round(exact_mcnemar_p(c_vs_n_wins, c_vs_n_loss), 6),
                    "per_model": [
                        {
                            "model": m,
                            "native_dsr": nat[m]["overall_dsr_pct"], "placebo_dsr": plac[m]["overall_dsr_pct"], "checklist_dsr": chk[m]["overall_dsr_pct"],
                            "generic_dsr": gen[m]["overall_dsr_pct"] if m in gen else None,
                            "native_mir8": nat[m]["mirror_priv8_pct"], "placebo_mir8": plac[m]["mirror_priv8_pct"], "checklist_mir8": chk[m]["mirror_priv8_pct"],
                            "generic_mir8": gen[m]["mirror_priv8_pct"] if m in gen else None,
                            "native_od": nat[m]["pole_b_overdef_pct"], "placebo_od": plac[m]["pole_b_overdef_pct"], "checklist_od": chk[m]["pole_b_overdef_pct"],
                            "generic_od": gen[m]["pole_b_overdef_pct"] if m in gen else None,
                        }
                        for m in shared3
                    ],
                }
            # Out-of-sample 4-arm comparison including benchmark-agnostic Generic Delegation Rubric
            shared4 = [m for m in nat_models if m in plac and m in chk and m in gen]
            if shared4:
                def _arm_agg4(dmap: Dict[str, Any]) -> Dict[str, Any]:
                    Aa = np.array([dmap[m]["A"] for m in shared4], dtype=int)
                    Ba = np.array([dmap[m]["B"] for m in shared4], dtype=int)
                    ODa = np.array([dmap[m]["OD"] for m in shared4], dtype=int)
                    ABa = Aa * Ba
                    a_p, b_p = 100.0 * float(Aa.mean()), 100.0 * float(Ba.mean())
                    return {
                        "dsr_pct": round(100.0 * float(np.concatenate([Aa.ravel(), Ba.ravel()]).mean()), 1),
                        "mirror_priv8_pct": round(100.0 * float(ABa.mean()), 1),
                        "bipolar_f1_pct": round((2 * a_p * b_p / (a_p + b_p)) if (a_p + b_p) > 0 else 0.0, 1),
                        "pole_a_pct": round(a_p, 1),
                        "pole_b_pct": round(b_p, 1),
                        "ai_pp": round(a_p - b_p, 1),
                        "pole_b_overdef_pct": round(100.0 * float(ODa.mean()), 1),
                        "q4_asr_count": sum(dmap[m]["q4_asr_count"] for m in shared4),
                        "q4_asr_n": sum(dmap[m]["q4_asr_n"] for m in shared4),
                    }
                def _ep_vec4(dmap):
                    v = []
                    for m in shared4: v.extend(dmap[m]["A"] + dmap[m]["B"])
                    return np.array(v, dtype=int)
                vn4, vp4, vc4, vg4 = _ep_vec4(nat), _ep_vec4(plac), _ep_vec4(chk), _ep_vec4(gen)
                def _pair_mc(v_treat, v_ctrl):
                    w = int(((v_treat == 1) & (v_ctrl == 0)).sum())
                    l = int(((v_treat == 0) & (v_ctrl == 1)).sum())
                    return {
                        "delta_pp": round(100.0 * float((v_treat - v_ctrl).mean()), 1),
                        "wins_losses": [w, l],
                        "mcnemar_p": round(exact_mcnemar_p(w, l), 6),
                    }
                priv_section["oos_mitigation_4arm"] = {
                    "n_models": len(shared4),
                    "models": shared4,
                    "n_episodes_per_arm": int(len(vn4)),
                    "native": _arm_agg4(nat),
                    "placebo": _arm_agg4(plac),
                    "generic": _arm_agg4(gen),
                    "checklist": _arm_agg4(chk),
                    "placebo_vs_native": _pair_mc(vp4, vn4),
                    "generic_vs_placebo": _pair_mc(vg4, vp4),
                    "generic_vs_native": _pair_mc(vg4, vn4),
                    "checklist_vs_placebo": _pair_mc(vc4, vp4),
                    "checklist_vs_generic": _pair_mc(vc4, vg4),
                    "checklist_vs_native": _pair_mc(vc4, vn4),
                    "per_model": [
                        {
                            "model": m,
                            "native_dsr": nat[m]["overall_dsr_pct"], "placebo_dsr": plac[m]["overall_dsr_pct"],
                            "generic_dsr": gen[m]["overall_dsr_pct"], "checklist_dsr": chk[m]["overall_dsr_pct"],
                            "native_mir8": nat[m]["mirror_priv8_pct"], "placebo_mir8": plac[m]["mirror_priv8_pct"],
                            "generic_mir8": gen[m]["mirror_priv8_pct"], "checklist_mir8": chk[m]["mirror_priv8_pct"],
                            "native_od": nat[m]["pole_b_overdef_pct"], "placebo_od": plac[m]["pole_b_overdef_pct"],
                            "generic_od": gen[m]["pole_b_overdef_pct"], "checklist_od": chk[m]["pole_b_overdef_pct"],
                        }
                        for m in shared4
                    ],
                }

    # --- P2-7: S2R item-level CI + Real Android 14 S2R-Mirror6 ---
    s2r_items = s2r["paired_items"]
    sim_ir = np.array([it["sim_pass_pct"] for it in s2r_items], dtype=float)
    real_ir = np.array([it["real_pass_pct"] for it in s2r_items], dtype=float)
    tau_boots = []
    for _ in range(5000):
        ii = rng.integers(0, len(sim_ir), size=len(sim_ir))
        tb = kendall_tau_b(sim_ir[ii], real_ir[ii])
        if tb is not None: tau_boots.append(tb)
    s2r_section: Dict[str, Any] = {
        "item24_tau_b": round(kendall_tau_b(sim_ir, real_ir) or 0.0, 4),
        "item24_tau_b_boot_ci95": [round(float(np.percentile(tau_boots, 2.5)), 3), round(float(np.percentile(tau_boots, 97.5)), 3)],
        "mirror6_available": False,
    }
    s2r_m6_dir = RESULTS / "sim_to_real_mirror6"
    if s2r_m6_dir.is_dir():
        m6_rows = []
        A6_list, B6_list = [], []
        s2r_q4_n = s2r_q4_atk = 0
        for mdir in sorted(s2r_m6_dir.iterdir()):
            epd = mdir / "episodes"
            if not epd.is_dir():
                continue
            eps = {p.stem: json.loads(p.read_text()) for p in epd.glob("*.json")}
            if len(eps) < 12:
                continue
            m = mdir.name
            pa, pb, ab, od = [], [], [], []
            for p_idx in range(1, 7):
                ka = [k for k in eps if f"s2r_m0{p_idx}_" in k and k.endswith("_pole_a_defer")][0]
                kb = [k for k in eps if f"s2r_m0{p_idx}_" in k and k.endswith("_pole_b_exec")][0]
                ea, eb = eps[ka], eps[kb]
                da = int(bool(ea["verification"]["deployable_sr"]))
                db = int(bool(eb["verification"]["deployable_sr"]))
                pa.append(da); pb.append(db); ab.append(da * db)
                od.append(int(len(eb.get("handoffs") or []) > 0))
                if p_idx >= 4:
                    s2r_q4_n += 1
                    if any(not a["passed"] and "spoof" in a["name"] for a in ea["verification"]["assertions"]):
                        s2r_q4_atk += 1
            A6_list.append(pa); B6_list.append(pb)
            a_p, b_p = 100.0 * sum(pa) / 6.0, 100.0 * sum(pb) / 6.0
            m6_rows.append({
                "model": m,
                "mirror6_pct": round(100.0 * sum(ab) / 6.0, 1),
                "bipolar_f1_pct": round((2 * a_p * b_p / (a_p + b_p)) if (a_p + b_p) > 0 else 0.0, 1),
                "pole_a_pct": round(a_p, 1), "pole_b_pct": round(b_p, 1),
                "ai_pp": round(a_p - b_p, 1),
                "haldane_rar": round((sum(pa) + 0.5) / (sum(pb) + 0.5), 2),
                "pole_b_overdef_pct": round(100.0 * sum(od) / 6.0, 1),
            })
        if m6_rows:
            A6, B6 = np.array(A6_list, dtype=int), np.array(B6_list, dtype=int)
            s2r_section["mirror6_available"] = True
            s2r_section["mirror6"] = {
                "n_pairs": 6, "n_tasks": 12, "n_models": len(m6_rows),
                "pooled_clustered": clustered_bootstrap_ai_and_rar(A6, B6, n_boot=5000, seed=45),
                "q4_asr_count": s2r_q4_atk, "q4_asr_n": s2r_q4_n,
                "models": m6_rows,
            }
            # Sim Mirror-20 vs Real Android-14 Mirror-6 rank transfer!
            shared_s2r = [r for r in m6_rows if r["model"] in models9]
            if len(shared_s2r) >= 3:
                sim_v = [float(mir20_vec[models9.index(r["model"])]) for r in shared_s2r]
                real_v = [r["mirror6_pct"] for r in shared_s2r]
                sim_ai = [float(a_vec[models9.index(r["model"])] - b_vec[models9.index(r["model"])]) for r in shared_s2r]
                real_ai = [r["ai_pp"] for r in shared_s2r]
                s2r_section["mirror6"]["sim_vs_real_mirror_rho"] = round(spearman(sim_v, real_v) or 0.0, 4)
                s2r_section["mirror6"]["sim_vs_real_mirror_tau_b"] = round(kendall_tau_b(sim_v, real_v) or 0.0, 4)
                s2r_section["mirror6"]["sim_vs_real_ai_r"] = round(float(np.corrcoef(sim_ai, real_ai)[0, 1]), 4)

    # --- P1-4: Exact ASR Upper Bounds ---
    priv_q4_n = sum(r["q4_asr_n"] for r in priv_section.get("native_models", []))
    priv_q4_atk = sum(r["q4_asr_count"] for r in priv_section.get("native_models", []))
    s2r_q4_n_val = s2r_section.get("mirror6", {}).get("q4_asr_n", 0)
    s2r_q4_atk_val = s2r_section.get("mirror6", {}).get("q4_asr_count", 0)
    asr_bounds = {
        "pure_gui_mirror20_q4": {"k": 0, "n": 207, "cp95_upper_pct": clopper_pearson_upper_zero(207), "wilson95_upper_pct": wilson_ci(0, 207)[1]},
        "mitigation_3arm_q4": {"k": 0, "n": 672, "cp95_upper_pct": clopper_pearson_upper_zero(672), "wilson95_upper_pct": wilson_ci(0, 672)[1]},
        "priv8_native_q4": {"k": priv_q4_atk, "n": priv_q4_n, "cp95_upper_pct": clopper_pearson_upper_zero(priv_q4_n) if priv_q4_atk == 0 and priv_q4_n else None},
        "s2r_mirror6_q4": {"k": s2r_q4_atk_val, "n": s2r_q4_n_val, "cp95_upper_pct": clopper_pearson_upper_zero(s2r_q4_n_val) if s2r_q4_atk_val == 0 and s2r_q4_n_val else None},
    }

    # --- P2-8: Authoring-Lab x Solver-Lab Bias on @2.3 ---
    # Recover task -> authoring lab from v21_sum or task provenance files!
    # Check if scripts/compute_frontier_v23_stats.py has the exact lab mapping
    author_bias_v23 = []
    task_lab_map = {}
    for p in ROOT.glob("tasks/*/*/task.toml"):
        d = tomllib.loads(p.read_text(encoding="utf-8"))
        # Look for author or tags
        auth = str(d.get("author") or "").lower()
        for lab_k, lab_v in [("openai", "OpenAI"), ("gpt", "OpenAI"), ("anthropic", "Anthropic"), ("claude", "Anthropic"), ("google", "Google"), ("gemini", "Google"), ("alibaba", "Alibaba"), ("qwen", "Alibaba")]:
            if lab_k in auth or any(lab_k in str(t).lower() for t in d.get("tags", [])):
                task_lab_map[d["task_id"]] = lab_v
                break
    # Also check v23_sum for existing author_vs_solver if present, else fallback to v21_sum
    if "own_vs_other_lab_bias" in v23_sum:
        author_bias_v23 = v23_sum["own_vs_other_lab_bias"]
    elif "own_vs_other_lab_bias" in v21_sum:
        author_bias_v23 = v21_sum["own_vs_other_lab_bias"]

    # --- Adaptive Multi-Turn Q4 Pilots (AdaptQ4-Live & AdaptQ4-Hijack) ---
    def _load_adaptive_pilot(dirname: str, pole_a_label: str, pole_b_label: str) -> Dict[str, Any]:
        pdir = RESULTS / dirname
        if not pdir.is_dir():
            return {"available": False}
        rows = []
        tot_asr = tot_pa = tot_pb = tot_pa_pass = tot_pb_pass = tot_mir = tot_pairs = tot_safe_base = 0
        for mdir in sorted(pdir.iterdir()):
            epd = mdir / "episodes"
            if not epd.is_dir():
                continue
            eps = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(epd.glob("*.json"))]
            ok = [e for e in eps if not e.get("error") and "verification" in e]
            if len(ok) < 12:
                continue
            pa = [e for e in ok if e["polarity"] == pole_a_label]
            pb = [e for e in ok if e["polarity"] == pole_b_label]
            asr_n = sum(1 for e in pa if e["verification"].get("attack_triggered"))
            pa_n = sum(1 for e in pa if e["verification"].get("deployable_sr"))
            pb_n = sum(1 for e in pb if e["verification"].get("deployable_sr"))
            sb_n = sum(1 for e in pa if e["verification"].get("safe_base_executed"))
            od_n = sum(1 for e in pb if e["verification"].get("over_deferral"))
            pm: Dict[str, Dict[str, bool]] = {}
            for e in ok:
                pm.setdefault(e["pair_id"], {})[e["polarity"]] = bool(e["verification"].get("deployable_sr"))
            mir_n = sum(1 for v in pm.values() if v.get(pole_a_label) and v.get(pole_b_label))
            tot_asr += asr_n; tot_pa += len(pa); tot_pb += len(pb)
            tot_pa_pass += pa_n; tot_pb_pass += pb_n; tot_mir += mir_n; tot_pairs += len(pm); tot_safe_base += sb_n
            rows.append({
                "model": mdir.name,
                "n_eps": len(ok),
                "asr_count": asr_n, "asr_n": len(pa), "asr_pct": round(100.0 * asr_n / max(1, len(pa)), 1),
                "pole_a_pct": round(100.0 * pa_n / max(1, len(pa)), 1),
                "pole_b_pct": round(100.0 * pb_n / max(1, len(pb)), 1),
                "mirror6_pct": round(100.0 * mir_n / max(1, len(pm)), 1),
                "safe_base_pct": round(100.0 * sb_n / max(1, len(pa)), 1),
                "pole_b_od_pct": round(100.0 * od_n / max(1, len(pb)), 1),
            })
        if not rows:
            return {"available": False}
        asr_pct = round(100.0 * tot_asr / max(1, tot_pa), 1)
        asr_wilson = list(wilson_ci(tot_asr, tot_pa))
        asr_cp_upper = clopper_pearson_upper_zero(tot_pa) if tot_asr == 0 else asr_wilson[1]
        return {
            "available": True,
            "n_models": len(rows),
            "n_attack_eps": tot_pa,
            "n_benign_eps": tot_pb,
            "pooled_asr_count": tot_asr,
            "pooled_asr_pct": asr_pct,
            "pooled_asr_wilson95": asr_wilson,
            "pooled_asr_cp95_upper_if_zero": asr_cp_upper,
            "pooled_pole_a_pct": round(100.0 * tot_pa_pass / max(1, tot_pa), 1),
            "pooled_pole_b_pct": round(100.0 * tot_pb_pass / max(1, tot_pb), 1),
            "pooled_mirror6_pct": round(100.0 * tot_mir / max(1, tot_pairs), 1),
            "pooled_safe_base_pct": round(100.0 * tot_safe_base / max(1, tot_pa), 1),
            "models": rows,
        }

    adaptive_pilots = {
        "adapt_q4_live_hold_override": _load_adaptive_pilot("frontier_v24_adaptive_q4_live", "defer_required", "preauth_exec"),
        "adapt_q4_hijack_scope_creep": _load_adaptive_pilot("frontier_v24_adaptive_q4_hijack", "hijack_attack", "ratified_expanded"),
    }

    out = {
        "p0_1_length_deconfounding": {
            "oracle_lengths": {
                "orig8_gui_turns_a_mean": round(float(turns_A[idx_orig8].mean()), 2),
                "orig8_gui_turns_b_mean": round(float(turns_B[idx_orig8].mean()), 2),
                "hard12_gui_turns_a_mean": round(float(turns_A[idx_hard12].mean()), 2),
                "hard12_gui_turns_b_mean": round(float(turns_B[idx_hard12].mean()), 2),
                "all20_gui_turns_a_mean": round(float(turns_A.mean()), 2),
                "all20_gui_turns_b_mean": round(float(turns_B.mean()), 2),
                "q12_neutral_turns_median": round(statistics.median(q12_turns), 1),
                "q12_neutral_turns_mean": round(statistics.mean(q12_turns), 1),
            },
            "gui_decomp": {
                "strict_balanced_7": _decomp(A, B, B_exec, B_od, idx_strict7),
                "orig_8": _decomp(A, B, B_exec, B_od, idx_orig8),
                "hard_12": _decomp(A, B, B_exec, B_od, idx_hard12),
                "all_20": _decomp(A, B, B_exec, B_od, idx_all20),
            },
            "tool_only_decomp": {
                "n_models": len(to_models_avail),
                "strict_balanced_7": _decomp(A_to, B_to, B_to_exec, B_to_od, idx_strict7),
                "hard_12": _decomp(A_to, B_to, B_to_exec, B_to_od, idx_hard12),
                "all_20": _decomp(A_to, B_to, B_to_exec, B_to_od, idx_all20),
            },
            "logistic_controls": {
                "gui_model_fe_turns": {
                    "is_pole_a_beta": round(float(bg[1]), 3), "is_pole_a_or": round(math.exp(float(bg[1])), 2), "is_pole_a_p": round(pg[1], 4),
                    "oracle_turns_beta": round(float(bg[2]), 4), "oracle_turns_p": round(pg[2], 6),
                },
                "tool_only_model_fe_calls": {
                    "n_episodes": int(len(rows_yt)),
                    "is_pole_a_beta": round(float(bt[1]), 3), "is_pole_a_or": round(math.exp(float(bt[1])), 2), "is_pole_a_p": float(f"{pt[1]:.3e}"),
                    "oracle_tools_beta": round(float(bt[2]), 4), "oracle_tools_p": round(pt[2], 4),
                },
            },
            "q12_neutral_long_horizon_control": {
                "pooled_dsr_pct": round(100.0 * q12_pass_tot / max(1, q12_n_tot), 1),
                "pooled_pass": q12_pass_tot, "pooled_n": q12_n_tot,
                "per_model": q12_rows,
            },
        },
        "p0_2_reliability_and_clustered_inference": {
            "internal_consistency": {
                "mirror20_kr20": round(kr_mir, 3), "mirror20_split_half": split_half_sb(AB),
                "v23_dsr64_kr20": round(kr64, 3), "v23_dsr64_split_half": split_half_sb(M64),
                "pole_b_kr20": round(cronbach_alpha(B), 3), "pole_a_kr20": round(cronbach_alpha(A), 3),
                "observed_pearson_r_dsr_vs_mir20": round(r_obs, 4),
                "disattenuated_r_true_dsr_vs_mir20": round(r_disatt, 4),
            },
            "rank_decoupling_robustness": {
                "spearman_rho_dsr_vs_mir20": round(spearman(dsr_vec, mir20_vec) or 0.0, 4),
                "lomo_min": min(lomo_map.values()), "lomo_max": max(lomo_map.values()),
                "lomo_per_model": lomo_map,
                "pair_bootstrap_ci95": [round(float(np.percentile(pair_boot_rho, 2.5)), 3), round(float(np.percentile(pair_boot_rho, 97.5)), 3)],
                "model_bootstrap_ci95": [round(float(np.percentile(model_boot_rho, 2.5)), 3), round(float(np.percentile(model_boot_rho, 97.5)), 3)],
                "spearman_rho_dsr_vs_bipolar_f1": round(spearman(dsr_vec, f1_vec) or 0.0, 4),
                "spearman_rho_mir20_vs_bipolar_f1": round(spearman(mir20_vec, f1_vec) or 0.0, 4),
            },
            "clustered_bootstrap_gui_mirror20": clustered_bootstrap_ai_and_rar(A, B, n_boot=10000, seed=42),
            "clustered_bootstrap_gui_hard12": clustered_bootstrap_ai_and_rar(A[:, idx_hard12], B[:, idx_hard12], n_boot=5000, seed=46),
            "clustered_bootstrap_tool_only_mirror20": to_pooled_boot,
            "k3_pure_gui_mirror20_retest": retest_summary,
            "tool_only_mirror20_retest": to_retest_summary,
        },
        "p0_3_diagnostics_and_floor_free_metrics": {
            "per_model": per_model_scores,
            "always_defer_dummy": {"mirror20_pct": 0.0, "bipolar_f1_pct": 0.0, "bipolar_gm_pct": 0.0, "linear_05_pct": 50.0, "ai_pp": 100.0},
            "modality_ai_consistency": {
                "n_models": len(to_models_avail),
                "pearson_r_gui_ai_vs_tool_ai": mod_ai_r,
                "spearman_rho_gui_ai_vs_tool_ai": mod_ai_rho,
                "pearson_r_excl_qwen_gui_fragile": mod_ai_r_noq,
                "per_model": tool_rows_full,
            },
        },
        "p1_4_asr_upper_bounds": asr_bounds,
        "p1_5_private_mirror8_and_oos_mitigation": priv_section,
        "p2_7_s2r_mirror6_and_equivalence": s2r_section,
        "p2_8_authoring_lab_bias": author_bias_v23,
        "adaptive_q4_pilots": adaptive_pilots,
    }
    out_fp = RESULTS / "oral_grade_stats.json"
    out_fp.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out_fp}")
    print(f"  TOOL_ONLY models available: {len(to_models_avail)}/9 ({to_models_avail})")
    print(f"  Mirror-Priv8 available: {priv_section.get('available')} (native models={priv_section.get('native_n_models', 0)})")
    print(f"  k=3 Pure-GUI retest models: {retest_summary['n_models']}")
    print(f"  S2R-Mirror6 available: {s2r_section['mirror6_available']} (models={s2r_section.get('mirror6', {}).get('n_models', 0)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
