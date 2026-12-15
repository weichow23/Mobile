#!/usr/bin/env python3
"""Joint 1PL Rasch IRT & Elo Ability-Difficulty Calibration for MobileHarbor-Frontier v2.1.

Fits penalized Maximum A Posteriori (MAP) 1PL Rasch IRT:
    P(Y_{m,i} = 1 | theta_m, b_i) = sigmoid(theta_m - b_i)
with zero-centered item difficulties (mean(b_i) = 0 -> Elo 1500) and exact Elo scaling:
    Elo = 1500 + (400 / ln(10)) * logit   (~173.7178 Elo per logit)
so that Elo_m == Elo_i <=> P(pass) = 50.0% and Elo_m - Elo_i = +400 <=> P(pass) = 90.9%.

Provides:
  1. Model Elo ratings with Fisher SE and B=400 item-bootstrap 95% CIs (both Primary Valid-8
     non-confounded fit and Full-11 sensitivity fit).
  2. Item difficulty Elo ratings across all 64 public tasks (Wright Map coordinates) +
     fit diagnostics (infit/outfit mean-square, AUC, Brier score, log-loss).
  3. Quantitative answers to the three benchmark-design questions:
     - How much headroom remains above #1 (`gemini-4-neon`)?
     - Which items are IRT-saturated and candidates for retirement?
     - What exact Elo difficulty band must `v3.0` tasks target so #1 scores 25%-45%?

Writes: `results/frontier_v21_irt_elo.json`
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
SUMMARY_PATH = ROOT / "results" / "frontier_v21_summary.json"
OUT_PATH = ROOT / "results" / "frontier_v21_irt_elo.json"

ELO_SCALE = 400.0 / math.log(10.0)  # 173.71779276130073
ELO_BASE = 1500.0


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def fit_rasch_map(
    matrix: List[List[float]],
    *,
    lam_theta: float = 0.08,
    lam_b: float = 0.08,
    max_iter: int = 80,
) -> Tuple[List[float], List[float], List[float], List[float]]:
    """Fits MAP 1PL Rasch model via alternating damped Newton-Raphson.

    Returns (thetas, bs, se_thetas, se_bs) with mean(bs) == 0.0.
    """
    n_m = len(matrix)
    n_i = len(matrix[0]) if n_m else 0
    thetas = [0.0] * n_m
    bs = [0.0] * n_i

    for _ in range(max_iter):
        max_step = 0.0
        # Update model abilities theta_m
        for m in range(n_m):
            g = -lam_theta * thetas[m]
            h = lam_theta
            row = matrix[m]
            for i in range(n_i):
                p = _sigmoid(thetas[m] - bs[i])
                g += row[i] - p
                h += p * (1.0 - p)
            step = max(-1.5, min(1.5, g / max(h, 1e-6)))
            thetas[m] += step
            max_step = max(max_step, abs(step))

        # Update item difficulties b_i
        for i in range(n_i):
            g = -lam_b * bs[i]
            h = lam_b
            for m in range(n_m):
                p = _sigmoid(thetas[m] - bs[i])
                # d/db_i [ y*(theta-b) - log(1+exp(theta-b)) ] = -(y - p) = p - y
                g += p - matrix[m][i]
                h += p * (1.0 - p)
            step = max(-1.5, min(1.5, g / max(h, 1e-6)))
            bs[i] += step
            max_step = max(max_step, abs(step))

        # Re-center item difficulties at 0.0 (preserving theta_m - b_i exactly)
        mean_b = sum(bs) / max(1, n_i)
        bs = [b - mean_b for b in bs]
        thetas = [t - mean_b for t in thetas]

        if max_step < 1e-7:
            break

    # Fisher information standard errors
    se_thetas = []
    for m in range(n_m):
        info = lam_theta + sum(_sigmoid(thetas[m] - bs[i]) * (1.0 - _sigmoid(thetas[m] - bs[i])) for i in range(n_i))
        se_thetas.append(1.0 / math.sqrt(max(info, 1e-9)))
    se_bs = []
    for i in range(n_i):
        info = lam_b + sum(_sigmoid(thetas[m] - bs[i]) * (1.0 - _sigmoid(thetas[m] - bs[i])) for m in range(n_m))
        se_bs.append(1.0 / math.sqrt(max(info, 1e-9)))
    return thetas, bs, se_thetas, se_bs


def compute_fit_diagnostics(matrix: List[List[int]], thetas: List[float], bs: List[float]) -> Dict[str, Any]:
    n_m = len(matrix)
    n_i = len(matrix[0]) if n_m else 0
    ll = 0.0
    brier = 0.0
    pos_scores: List[float] = []
    neg_scores: List[float] = []
    for m in range(n_m):
        for i in range(n_i):
            y = matrix[m][i]
            p = _sigmoid(thetas[m] - bs[i])
            p_c = max(1e-9, min(1.0 - 1e-9, p))
            ll += y * math.log(p_c) + (1 - y) * math.log(1.0 - p_c)
            brier += (y - p) ** 2
            if y == 1:
                pos_scores.append(p)
            else:
                neg_scores.append(p)
    # Exact ROC AUC
    conc = ties = 0
    for ps in pos_scores:
        for ns in neg_scores:
            if ps > ns + 1e-12:
                conc += 1
            elif abs(ps - ns) <= 1e-12:
                ties += 1
    auc = (conc + 0.5 * ties) / max(1, len(pos_scores) * len(neg_scores))
    n_obs = max(1, n_m * n_i)
    return {
        "n_obs": n_obs,
        "mean_log_loss": round(-ll / n_obs, 4),
        "brier_score": round(brier / n_obs, 4),
        "roc_auc": round(auc, 4),
    }


def compute_item_infit_outfit(matrix: List[List[int]], thetas: List[float], bs: List[float]) -> Tuple[List[float], List[float]]:
    n_m = len(matrix)
    n_i = len(matrix[0]) if n_m else 0
    infits, outfits = [], []
    for i in range(n_i):
        num_in = den_in = sum_z2 = 0.0
        for m in range(n_m):
            p = _sigmoid(thetas[m] - bs[i])
            var = max(1e-6, p * (1.0 - p))
            resid = matrix[m][i] - p
            num_in += resid * resid
            den_in += var
            sum_z2 += (resid * resid) / var
        infits.append(round(num_in / max(1e-6, den_in), 3))
        outfits.append(round(sum_z2 / max(1, n_m), 3))
    return infits, outfits


def compute_continuous_diagnostics(matrix: List[List[float]], thetas: List[float], bs: List[float]) -> Dict[str, Any]:
    """Goodness-of-fit diagnostics for fractional-logit Rasch fit on continuous rewards r in [0, 1]."""
    n_m = len(matrix)
    n_i = len(matrix[0]) if n_m else 0
    sse = sae = ll = 0.0
    ys: List[float] = []
    ps: List[float] = []
    for m in range(n_m):
        for i in range(n_i):
            y = float(matrix[m][i])
            p = _sigmoid(thetas[m] - bs[i])
            p_c = max(1e-9, min(1.0 - 1e-9, p))
            ll += y * math.log(p_c) + (1.0 - y) * math.log(1.0 - p_c)
            sse += (y - p) ** 2
            sae += abs(y - p)
            ys.append(y)
            ps.append(p)
    n_obs = max(1, n_m * n_i)
    y_bar = sum(ys) / n_obs
    sst = sum((y - y_bar) ** 2 for y in ys)
    r2 = 1.0 - (sse / sst) if sst > 1e-12 else 0.0
    return {
        "n_obs": n_obs,
        "mean_fractional_log_loss": round(-ll / n_obs, 4),
        "rmse": round(math.sqrt(sse / n_obs), 4),
        "mae": round(sae / n_obs, 4),
        "r_squared": round(r2, 4),
    }


def _load_continuous_reward_matrix(models: List[str], tids: List[str], eval_dir: Path) -> List[List[float]]:
    """Loads per-(model, task) continuous verification.reward in [0, 1] from verified episode JSONs."""
    mat: List[List[float]] = []
    for m in models:
        row: List[float] = []
        ep_dir = eval_dir / m / "episodes"
        for tid in tids:
            p = ep_dir / f"{tid}.json"
            val = 0.0
            if p.is_file():
                d = json.loads(p.read_text(encoding="utf-8"))
                ver = d.get("verification") or {}
                raw_r = ver.get("reward")
                if raw_r is None:
                    raw_r = ver.get("assertion_pass_rate", 0.0)
                val = max(0.0, min(1.0, float(raw_r or 0.0)))
            row.append(val)
        mat.append(row)
    return mat


def bootstrap_model_elo_cis(
    matrix: List[List[float]],
    *,
    n_boot: int = 400,
    seed: int = 20261207,
    lam_theta: float = 0.08,
    lam_b: float = 0.08,
) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    n_m = len(matrix)
    n_i = len(matrix[0]) if n_m else 0
    samples: List[List[float]] = [[] for _ in range(n_m)]
    for _ in range(n_boot):
        idx = [rng.randrange(n_i) for _ in range(n_i)]
        sub = [[matrix[m][j] for j in idx] for m in range(n_m)]
        th, _b, _st, _sb = fit_rasch_map(sub, lam_theta=lam_theta, lam_b=lam_b, max_iter=45)
        for m in range(n_m):
            samples[m].append(ELO_BASE + ELO_SCALE * th[m])
    cis = []
    for m in range(n_m):
        arr = sorted(samples[m])
        lo = arr[int(0.025 * len(arr))]
        hi = arr[min(len(arr) - 1, int(0.975 * len(arr)))]
        cis.append((round(lo, 1), round(hi, 1)))
    return cis


def main() -> None:
    ap = argparse.ArgumentParser(description="Joint 1PL Rasch IRT & Continuous Fractional-Logit Elo Calibration")
    ap.add_argument("--summary-json", type=Path, default=SUMMARY_PATH)
    ap.add_argument("--eval-dir", type=Path, default=ROOT / "results" / "frontier_v21_verified")
    ap.add_argument("--out-json", type=Path, default=OUT_PATH)
    ap.add_argument("--benchmark", default="MobileHarbor-Frontier@2.1")
    args = ap.parse_args()

    s = json.loads(args.summary_json.read_text(encoding="utf-8"))
    lb = [r for r in s.get("leaderboard", []) if r.get("complete")]
    items = s.get("items") or []
    tids = [it["task_id"] for it in items]

    # Primary fit: valid non-confounded models (excludes Band-3 coordinate-confounded / unmeasured rows)
    valid_rows = [r for r in lb if r.get("measurement_status") == "valid"]
    valid_models = [r["model"] for r in valid_rows]
    all_models = [r["model"] for r in lb]

    def _build_mat(models: List[str]) -> List[List[int]]:
        return [[1 if bool(it["per_model"].get(m)) else 0 for it in items] for m in models]

    mat_valid = _build_mat(valid_models)
    th_v, b_v, se_th_v, se_b_v = fit_rasch_map(mat_valid)
    diag_v = compute_fit_diagnostics(mat_valid, th_v, b_v)
    infit_v, outfit_v = compute_item_infit_outfit(mat_valid, th_v, b_v)
    cis_v = bootstrap_model_elo_cis(mat_valid, n_boot=400)

    # Full-11 sensitivity fit (includes Band-3 0/64 models under MAP prior)
    mat_all = _build_mat(all_models)
    th_a, b_a, se_th_a, se_b_a = fit_rasch_map(mat_all)
    diag_a = compute_fit_diagnostics(mat_all, th_a, b_a)
    cis_a = bootstrap_model_elo_cis(mat_all, n_boot=300)

    # Continuous Fractional-Logit Rasch IRT fit on verification.reward in [0, 1] across ALL models
    # Eliminates Gaussian-prior pile-up for 0/64 Band-3 models and yields finite continuous item difficulty for floor items.
    eval_dir = args.eval_dir
    mat_cont = _load_continuous_reward_matrix(all_models, tids, eval_dir)
    th_c, b_c, se_th_c, se_b_c = fit_rasch_map(mat_cont, lam_theta=0.05, lam_b=0.05, max_iter=100)
    diag_c = compute_continuous_diagnostics(mat_cont, th_c, b_c)
    cis_c = bootstrap_model_elo_cis(mat_cont, n_boot=400, seed=20261208, lam_theta=0.05, lam_b=0.05)

    # Map valid-fit Elo for valid models; project Band-3 models onto valid-fit item difficulties b_v
    valid_idx = {m: idx for idx, m in enumerate(valid_models)}
    all_idx = {m: idx for idx, m in enumerate(all_models)}

    model_ratings: List[Dict[str, Any]] = []
    for r in lb:
        m = r["model"]
        ka = all_idx[m]
        c_elo = round(ELO_BASE + ELO_SCALE * th_c[ka], 1)
        c_se = round(ELO_SCALE * se_th_c[ka], 1)
        c_ci = list(cis_c[ka])
        mean_rew_pct = round(100.0 * sum(mat_cont[ka]) / max(1, len(tids)), 2)
        if m in valid_idx:
            k = valid_idx[m]
            th = th_v[k]
            se = se_th_v[k]
            elo = ELO_BASE + ELO_SCALE * th
            ci_lo, ci_hi = cis_v[k]
            source = "primary_valid_8_fit"
            bin_censored = False
        else:
            # Project onto fixed valid-8 item difficulties b_v via 1D MAP so scale stays anchored to Valid-8
            row_y = [1 if bool(it["per_model"].get(m)) else 0 for it in items]
            th = -3.0
            for _ in range(50):
                g = -0.08 * th + sum(row_y[i] - _sigmoid(th - b_v[i]) for i in range(len(items)))
                h = 0.08 + sum(_sigmoid(th - b_v[i]) * (1.0 - _sigmoid(th - b_v[i])) for i in range(len(items)))
                th += max(-1.5, min(1.5, g / max(h, 1e-6)))
            info = 0.08 + sum(_sigmoid(th - b_v[i]) * (1.0 - _sigmoid(th - b_v[i])) for i in range(len(items)))
            se = 1.0 / math.sqrt(max(info, 1e-9))
            elo = ELO_BASE + ELO_SCALE * th
            ci_lo = round(elo - 1.96 * ELO_SCALE * se, 1)
            ci_hi = round(elo + 1.96 * ELO_SCALE * se, 1)
            source = "projected_onto_valid_8_scale"
            bin_censored = bool(r.get("dsr_count", 0) == 0)
        model_ratings.append(
            {
                "model": m,
                "lab": r["lab"],
                "dsr_pct": r["dsr_pct"],
                "mean_reward_pct": mean_rew_pct,
                "measurement_status": r.get("measurement_status", "valid"),
                "theta": round(th, 4),
                "theta_se": round(se, 4),
                "elo": round(elo, 1),
                "elo_se": round(ELO_SCALE * se, 1),
                "elo_ci95_boot": [ci_lo, ci_hi],
                "scale_source": source,
                "binary_is_left_censored": bin_censored,
                "binary_censor_note": (
                    "0/64 binary DSR: binary Rasch has no finite MLE and sits on Gaussian prior floor; "
                    "use continuous_reward_elo for finite partial-credit ordering (measurement_status caveats still apply)."
                    if bin_censored
                    else None
                ),
                "continuous_reward_theta": round(th_c[ka], 4),
                "continuous_reward_elo": c_elo,
                "continuous_reward_elo_se": c_se,
                "continuous_reward_elo_ci95_boot": c_ci,
                "full11_elo": round(ELO_BASE + ELO_SCALE * th_a[ka], 1),
                "full11_elo_ci95_boot": list(cis_a[ka]),
            }
        )
    model_ratings.sort(key=lambda x: (-x["elo"], -x["continuous_reward_elo"], -x["dsr_pct"]))

    band1_models = [
        m for m in ("gemini-4-neon", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-astra", "gpt-6.1-sol", "claude-opus-4-8", "claude-opus-4-7")
        if m in valid_idx
    ]
    top_m = "gemini-4-neon" if "gemini-4-neon" in valid_idx else max(valid_models, key=lambda m: th_v[valid_idx[m]])
    th_top = th_v[valid_idx[top_m]]
    item_ratings: List[Dict[str, Any]] = []
    for i, it in enumerate(items):
        b = b_v[i]
        se = se_b_v[i]
        elo = ELO_BASE + ELO_SCALE * b
        p_neon = _sigmoid(th_top - b)
        p_astra = _sigmoid(th_v[valid_idx["gpt-6.2-astra"]] - b)
        b1_pass = sum(1 for m in band1_models if it["per_model"].get(m))
        v8_pass = sum(1 for m in valid_models if it["per_model"].get(m))
        is_right_censored = (v8_pass == 0)
        zone = (
            "saturated_retire"
            if (band1_models and b1_pass == len(band1_models))
            else "floor_hard"
            if is_right_censored
            else "above_top_frontier"
            if b > th_top
            else "active_discriminating"
        )
        c_item_elo = round(ELO_BASE + ELO_SCALE * b_c[i], 1)
        c_item_se = round(ELO_SCALE * se_b_c[i], 1)
        item_mean_rew = round(100.0 * sum(mat_cont[m][i] for m in range(len(all_models))) / max(1, len(all_models)), 1)
        item_ratings.append(
            {
                "task_id": it["task_id"],
                "quadrant": it["quadrant"],
                "pass_count_valid8": v8_pass,
                "pass_count_band1": b1_pass,
                "b_logit": round(b, 4),
                "b_se": round(se, 4),
                "elo": round(elo, 1),
                "elo_se": round(ELO_SCALE * se, 1),
                "is_right_censored": is_right_censored,
                "censored": "right_lower_bound" if is_right_censored else None,
                "lower_bound_elo": round(elo - ELO_SCALE * se, 1) if is_right_censored else None,
                "upper_bound_elo": None if is_right_censored else round(elo + 1.96 * ELO_SCALE * se, 1),
                "continuous_reward_elo": c_item_elo,
                "continuous_reward_elo_se": c_item_se,
                "mean_reward_pct": item_mean_rew,
                "infit_msq": infit_v[i],
                "outfit_msq": outfit_v[i],
                "p_pass_neon": round(p_neon, 3),
                "p_pass_astra": round(p_astra, 3),
                "zone": zone,
            }
        )
    item_ratings.sort(key=lambda x: (x["elo"], x["continuous_reward_elo"]))

    # Answer the 3 strategic questions quantitatively
    th_neon = th_top
    elo_neon = round(ELO_BASE + ELO_SCALE * th_neon, 1)
    b1_min_model = min(band1_models, key=lambda m: th_v[valid_idx[m]])
    th_b1_min = th_v[valid_idx[b1_min_model]]
    elo_b1_min = round(ELO_BASE + ELO_SCALE * th_b1_min, 1)

    items_above_neon = [it for it in item_ratings if it["b_logit"] > th_neon]
    items_disc_above_neon = [it for it in items_above_neon if it["pass_count_valid8"] > 0]
    saturated_items = [it for it in item_ratings if it["zone"] == "saturated_retire"]
    floor_items = [it for it in item_ratings if it["zone"] == "floor_hard"]

    # Projected DSR for hypothetical stronger future models (+100, +200, +300 Elo above neon)
    future_projections = {}
    for d_elo in (0, 100, 200, 300, 400):
        th_f = th_neon + d_elo / ELO_SCALE
        exp_dsr = sum(_sigmoid(th_f - b) for b in b_v) / len(b_v) * 100.0
        exp_disc53 = sum(_sigmoid(th_f - it["b_logit"]) for it in item_ratings if it["zone"] != "saturated_retire") / max(1, len(item_ratings) - len(saturated_items)) * 100.0
        future_projections[f"+{d_elo}_elo"] = {
            "elo": round(elo_neon + d_elo, 1),
            "projected_full64_dsr_pct": round(exp_dsr, 1),
            "projected_disc53_dsr_pct": round(exp_disc53, 1),
        }

    # Exact v3.0 difficulty target band so gemini-4-neon sits at 25%..45% DSR
    b_lo = th_neon + math.log(0.55 / 0.45)  # P(pass) = 45%
    b_hi = th_neon + math.log(0.75 / 0.25)  # P(pass) = 25%
    v3_target = {
        "target_neon_dsr_band_pct": [25.0, 45.0],
        "neon_current_elo": elo_neon,
        "target_item_b_logit_range": [round(b_lo, 3), round(b_hi, 3)],
        "target_item_elo_range": [round(ELO_BASE + ELO_SCALE * b_lo, 1), round(ELO_BASE + ELO_SCALE * b_hi, 1)],
        "elo_above_neon_needed": [round(ELO_SCALE * (b_lo - th_neon), 1), round(ELO_SCALE * (b_hi - th_neon), 1)],
        "current_v21_items_in_target_band": sum(1 for it in item_ratings if b_lo <= it["b_logit"] <= b_hi),
    }

    quad_elo: Dict[str, Any] = {}
    for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
        q_its = [it["elo"] for it in item_ratings if it["quadrant"] == q]
        quad_elo[q] = {
            "n": len(q_its),
            "mean_elo": round(sum(q_its) / max(1, len(q_its)), 1),
            "min_elo": min(q_its) if q_its else 0.0,
            "max_elo": max(q_its) if q_its else 0.0,
        }

    out = {
        "benchmark": args.benchmark,
        "method": "MAP 1PL Rasch IRT (lambda=0.08, item mean b=0 -> Elo 1500, Elo scale=400/ln(10)=173.72 per logit)",
        "primary_fit_models": valid_models,
        "primary_fit_diagnostics": diag_v,
        "full11_fit_diagnostics": diag_a,
        "continuous_reward_method": "Fractional-Logit MAP 1PL Rasch on continuous verification.reward in [0, 1] across all 11 models (lambda=0.05, mean item b=0 -> Elo 1500); resolves binary all-zero pile-up for Band-3 models and yields finite continuous item difficulties for binary floor items.",
        "continuous_reward_diagnostics": diag_c,
        "elo_scale_per_logit": round(ELO_SCALE, 4),
        "models": model_ratings,
        "items": item_ratings,
        "quadrant_difficulty_elo": quad_elo,
        "headroom_analysis": {
            "top_model": top_m,
            "top_model_elo": elo_neon,
            "band1_min_model": b1_min_model,
            "band1_min_elo": elo_b1_min,
            "band1_elo_span": round(elo_neon - elo_b1_min, 1),
            "hardest_item_elo": item_ratings[-1]["elo"] if item_ratings else 0.0,
            "easiest_item_elo": item_ratings[0]["elo"] if item_ratings else 0.0,
            "items_harder_than_top_count": len(items_above_neon),
            "items_harder_than_top_pct": round(100.0 * len(items_above_neon) / max(1, len(item_ratings)), 1),
            "non_floor_items_harder_than_top_count": len(items_disc_above_neon),
            "right_censored_floor_items_count": len(floor_items),
            "right_censored_note": f"{len(floor_items)} binary 0/{len(all_models)} floor items have only a finite lower bound (MAP SE≈±288 Elo, no upper bound) and must be rendered as right-pointing arrows on binary Wright Maps.",
            "saturated_retire_count": len(saturated_items),
            "floor_items_count": len(floor_items),
            "future_model_scaling_projections": future_projections,
            "v3_target_difficulty": v3_target,
        },
    }
    args.out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"=== 1PL Rasch IRT / Elo Fit (Primary Valid-8: AUC={diag_v['roc_auc']}, Brier={diag_v['brier_score']}) | Continuous Fractional-Logit (All-11: RMSE={diag_c['rmse']}, R2={diag_c['r_squared']}) ===")
    for mr in model_ratings:
        print(
            f"  {mr['model']:24s} | DSR={mr['dsr_pct']:5.1f}% | BinElo={mr['elo']:6.1f} | "
            f"ContRew={mr['mean_reward_pct']:5.2f}% -> ContElo={mr['continuous_reward_elo']:6.1f} "
            f"[{mr['continuous_reward_elo_ci95_boot'][0]:.0f}, {mr['continuous_reward_elo_ci95_boot'][1]:.0f}] | {mr['measurement_status']}"
        )
    print(f"\nHeadroom above #1 (neon Elo={elo_neon}):")
    print(f"  Items harder than #1 (b > theta_neon): {len(items_above_neon)}/64 ({len(items_disc_above_neon)} non-floor + {len(floor_items)} floor)")
    print(f"  Saturated Band-1 ceiling items (retire): {len(saturated_items)}/64 (mean Elo={sum(x['elo'] for x in saturated_items)/len(saturated_items):.1f})")
    print(f"  v3.0 Target Item Elo for 25%-45% neon DSR: {v3_target['target_item_elo_range']} (+{v3_target['elo_above_neon_needed'][0]}..+{v3_target['elo_above_neon_needed'][1]} Elo above neon)")
    print("  Future model projections:", json.dumps(future_projections))
    print(f"Wrote {args.out_json}")


if __name__ == "__main__":
    main()
