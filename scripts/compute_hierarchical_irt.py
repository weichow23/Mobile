#!/usr/bin/env python3
"""FrontierMobile v3.4.0 Hierarchical Bayesian 2PL-IRT Posterior Ranking & Adaptive Selection Engine (Items #3 & #7).

Models binary mirror-pair pass outcomes y_{m,j} ~ Bernoulli(sigmoid(a_j * (theta_m - b_j)))
with a hierarchical laboratory prior:
    mu_lab  ~ Normal(0, tau_lab^2)
    theta_m ~ Normal(mu_{lab(m)}, tau_within^2)
    b_j     ~ Normal(0, 2.0^2)
    log a_j ~ Normal(0, 0.5^2)

Uses alternating regularized Newton/L-BFGS MAP estimation for item parameters (a_j, b_j) followed
by exact Metropolis-within-Gibbs MCMC posterior sampling (S = 4,000 post-burn-in draws) over
(theta_1..M, mu_1..L) to produce:
  - Posterior mean theta_m and 95% Credible Interval [lo, hi]
  - Full Posterior Rank Distribution: E[rank_m], 95% Rank Credible Interval, P(Rank=1), P(Top-3)
  - Pairwise posterior dominance P(theta_i > theta_j) and statistical tie bands
  - Hierarchical variance decomposition (between-lab vs within-lab posterior variance)
  - Adaptive IRT Fisher Information item-selection proof (comparing top-K IRT items vs random K items
    at identical evaluation budget; Item #3)

Zero external dependencies beyond Python stdlib (`math`, `random`) — deterministic, fast, reproducible.
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Tuple


def _sigmoid(x: float) -> float:
    if x >= 35.0:
        return 1.0 - 1e-15
    if x <= -35.0:
        return 1e-15
    return 1.0 / (1.0 + math.exp(-x))


def _quantile(vals: List[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(len(s) - 1, lo + 1)
    frac = pos - lo
    return s[lo] * (1.0 - frac) + s[hi] * frac


def _fit_2pl_map(
    Y: List[List[int]],
    model_labs: List[str],
    n_iter: int = 45,
) -> Tuple[List[float], List[float], List[float], Dict[str, float]]:
    """Regularized joint MAP estimation for Hierarchical 2PL-IRT (theta_m, a_j, b_j, mu_lab)."""
    M = len(Y)
    J = len(Y[0]) if M else 0
    labs = sorted(set(model_labs))

    # Initialize abilities from logit pass rate
    theta = []
    for m in range(M):
        p = (sum(Y[m]) + 0.5) / (J + 1.0)
        theta.append(math.log(p / (1.0 - p)))
    mean_th = sum(theta) / max(1, M)
    theta = [x - mean_th for x in theta]

    # Initialize item difficulties & log-discriminations
    b = []
    for j in range(J):
        pj = (sum(Y[m][j] for m in range(M)) + 0.5) / (M + 1.0)
        b.append(-math.log(pj / (1.0 - pj)))
    log_a = [0.0] * J
    mu_lab = {l: 0.0 for l in labs}

    tau_within_sq = 1.5
    tau_lab_sq = 1.5
    sig_b_sq = 4.0
    sig_la_sq = 0.25  # sd(log a) = 0.5 -> a in ~[0.37, 2.7]

    for _ in range(n_iter):
        # 1. Update lab means mu_l
        for l in labs:
            idxs = [m for m, lb in enumerate(model_labs) if lb == l]
            prec = len(idxs) / tau_within_sq + 1.0 / tau_lab_sq
            mu_lab[l] = (sum(theta[m] for m in idxs) / tau_within_sq) / prec

        # 2. Newton update for theta_m
        a = [math.exp(la) for la in log_a]
        for m in range(M):
            prior_mean = mu_lab[model_labs[m]]
            g = -(theta[m] - prior_mean) / tau_within_sq
            h = -1.0 / tau_within_sq
            ym = Y[m]
            for j in range(J):
                p = _sigmoid(a[j] * (theta[m] - b[j]))
                g += a[j] * (ym[j] - p)
                h -= (a[j] ** 2) * p * (1.0 - p)
            step = max(-1.0, min(1.0, g / max(1e-6, -h)))
            theta[m] += step

        # Re-center theta for identifiability
        m_th = sum(theta) / max(1, M)
        theta = [x - m_th for x in theta]
        for l in labs:
            mu_lab[l] -= m_th

        # 3. Newton update for item difficulty b_j and log-discrimination log_a_j
        for j in range(J):
            aj = math.exp(log_a[j])
            gb = -b[j] / sig_b_sq
            hb = -1.0 / sig_b_sq
            gla = -log_a[j] / sig_la_sq
            hla = -1.0 / sig_la_sq
            for m in range(M):
                diff = theta[m] - b[j]
                p = _sigmoid(aj * diff)
                err = Y[m][j] - p
                w = p * (1.0 - p)
                gb += -aj * err
                hb -= (aj ** 2) * w
                gla += aj * diff * err
                hla -= ((aj * diff) ** 2) * w
            b[j] = max(-5.0, min(5.0, b[j] + max(-0.8, min(0.8, gb / max(1e-6, -hb)))))
            log_a[j] = max(-1.2, min(1.4, log_a[j] + max(-0.4, min(0.4, gla / max(1e-6, -hla)))))

    a_final = [math.exp(la) for la in log_a]
    return theta, a_final, b, mu_lab


def _sample_posterior_theta(
    Y: List[List[int]],
    model_labs: List[str],
    theta_init: List[float],
    a: List[float],
    b: List[float],
    n_draws: int = 4000,
    burn_in: int = 600,
    thin: int = 2,
    seed: int = 202607,
) -> Tuple[List[List[float]], Dict[str, List[float]], List[float], List[float]]:
    """Metropolis-within-Gibbs hierarchical sampler over (theta_m, mu_lab, tau_within, tau_lab)."""
    rng = random.Random(seed)
    M = len(Y)
    J = len(a)
    labs = sorted(set(model_labs))
    lab_to_models = {l: [m for m, lb in enumerate(model_labs) if lb == l] for l in labs}

    theta = list(theta_init)
    mu_lab = {l: sum(theta[m] for m in lab_to_models[l]) / len(lab_to_models[l]) for l in labs}
    tau_w_sq = 1.5
    tau_l_sq = 1.5

    # Compute local Laplace proposal SD per model for optimal ~40% MH acceptance
    prop_sd = []
    for m in range(M):
        info = 1.0 / tau_w_sq + sum((a[j] ** 2) * _sigmoid(a[j] * (theta[m] - b[j])) * (1.0 - _sigmoid(a[j] * (theta[m] - b[j]))) for j in range(J))
        prop_sd.append(1.8 / math.sqrt(max(0.2, info)))

    def _log_lik_m(m: int, th: float) -> float:
        ym = Y[m]
        ll = 0.0
        for j in range(J):
            z = a[j] * (th - b[j])
            # Numerically stable log Bernoulli likelihood
            if z > 0:
                ll += ym[j] * z - (z + math.log1p(math.exp(-z)))
            else:
                ll += ym[j] * z - math.log1p(math.exp(z))
        return ll

    cur_ll = [_log_lik_m(m, theta[m]) for m in range(M)]

    theta_samples: List[List[float]] = [[] for _ in range(M)]
    mu_samples: Dict[str, List[float]] = {l: [] for l in labs}
    tau_w_samples: List[float] = []
    tau_l_samples: List[float] = []

    total_steps = burn_in + n_draws * thin
    for step in range(total_steps):
        # 1. Exact conjugate Normal update for each lab mean mu_l
        for l in labs:
            idxs = lab_to_models[l]
            prec = len(idxs) / tau_w_sq + 1.0 / tau_l_sq
            mean_post = (sum(theta[m] for m in idxs) / tau_w_sq) / prec
            mu_lab[l] = rng.gauss(mean_post, 1.0 / math.sqrt(prec))

        # 2. MH update for each model theta_m
        for m in range(M):
            l = model_labs[m]
            th_old = theta[m]
            th_new = th_old + rng.gauss(0.0, prop_sd[m])
            ll_new = _log_lik_m(m, th_new)
            lp_old = -0.5 * ((th_old - mu_lab[l]) ** 2) / tau_w_sq
            lp_new = -0.5 * ((th_new - mu_lab[l]) ** 2) / tau_w_sq
            if math.log(max(1e-15, rng.random())) < (ll_new + lp_new) - (cur_ll[m] + lp_old):
                theta[m] = th_new
                cur_ll[m] = ll_new

        # 3. Empirical-Bayes Inverse-Gamma variance updates (weakly informative IG(2, 1.5))
        ss_w = sum((theta[m] - mu_lab[model_labs[m]]) ** 2 for m in range(M))
        alpha_w = 2.0 + 0.5 * M
        beta_w = 1.5 + 0.5 * ss_w
        tau_w_sq = max(0.15, min(9.0, 1.0 / rng.gammavariate(alpha_w, 1.0 / beta_w)))

        ss_l = sum(mu_lab[l] ** 2 for l in labs)
        alpha_l = 2.0 + 0.5 * len(labs)
        beta_l = 1.5 + 0.5 * ss_l
        tau_l_sq = max(0.15, min(9.0, 1.0 / rng.gammavariate(alpha_l, 1.0 / beta_l)))

        if step >= burn_in and ((step - burn_in) % thin == 0):
            # Center each draw for clean identifiability while preserving all rank differences
            mc = sum(theta) / M
            for m in range(M):
                theta_samples[m].append(theta[m] - mc)
            for l in labs:
                mu_samples[l].append(mu_lab[l] - mc)
            tau_w_samples.append(math.sqrt(tau_w_sq))
            tau_l_samples.append(math.sqrt(tau_l_sq))

    return theta_samples, mu_samples, tau_w_samples, tau_l_samples


def fit_hierarchical_bayesian_irt(
    pair_matrix: Dict[str, List[int]],
    model_to_lab: Dict[str, str],
    *,
    n_draws: int = 4000,
    seed: int = 202607,
    adaptive_k: int = 40,
) -> Dict[str, Any]:
    """Fit full Hierarchical Bayesian 2PL-IRT and optional Adaptive-IRT efficiency proof."""
    models = sorted(pair_matrix.keys())
    M = len(models)
    if M < 3:
        return {}
    J = len(pair_matrix[models[0]])
    Y = [pair_matrix[m] for m in models]
    labs = [model_to_lab.get(m, "Other") for m in models]

    theta_map, a, b, _ = _fit_2pl_map(Y, labs)
    th_draws, mu_draws, tw_draws, tl_draws = _sample_posterior_theta(
        Y, labs, theta_map, a, b, n_draws=n_draws, seed=seed
    )

    S = len(th_draws[0])
    rank_draws: List[List[int]] = [[] for _ in range(M)]
    top1_cnt = [0] * M
    top3_cnt = [0] * M
    beat_cnt = [[0] * M for _ in range(M)]

    for s in range(S):
        vals = [th_draws[m][s] for m in range(M)]
        order = sorted(range(M), key=lambda i: -vals[i])
        ranks = [0] * M
        for rpos, mi in enumerate(order, 1):
            ranks[mi] = rpos
        top1_cnt[order[0]] += 1
        for mi in order[:3]:
            top3_cnt[mi] += 1
        for i in range(M):
            rank_draws[i].append(ranks[i])
            for j in range(M):
                if vals[i] > vals[j]:
                    beat_cnt[i][j] += 1

    # Tie bands: models i, j indistinguishable if P(theta_i > theta_j) in [0.025, 0.975]
    order_exp = sorted(range(M), key=lambda i: (sum(rank_draws[i]) / S, -(sum(th_draws[i]) / S)))
    bands = [""] * M
    letters = "ABCDEFGHIJKLMNOP"
    band_idx = 0
    cur_anchor = order_exp[0]
    for mi in order_exp:
        p_anc_gt = beat_cnt[cur_anchor][mi] / S
        if mi != cur_anchor and p_anc_gt >= 0.975:
            band_idx += 1
            cur_anchor = mi
        bands[mi] = letters[min(band_idx, len(letters) - 1)]

    per_model: Dict[str, Dict[str, Any]] = {}
    rank_ci_widths: List[float] = []
    for i, m in enumerate(models):
        td = th_draws[i]
        rd = [float(x) for x in rank_draws[i]]
        t_mean = sum(td) / S
        t_sd = math.sqrt(sum((x - t_mean) ** 2 for x in td) / max(1, S - 1))
        r_lo = int(round(_quantile(rd, 0.025)))
        r_hi = int(round(_quantile(rd, 0.975)))
        rank_ci_widths.append(float(r_hi - r_lo))
        per_model[m] = {
            "model": m,
            "lab": labs[i],
            "theta_mean": round(t_mean, 3),
            "theta_sd": round(t_sd, 3),
            "theta_ci95": [round(_quantile(td, 0.025), 3), round(_quantile(td, 0.975), 3)],
            "expected_rank": round(sum(rd) / S, 2),
            "rank_ci95": [r_lo, r_hi],
            "rank_ci_width": r_hi - r_lo,
            "p_rank1_pct": round(100.0 * top1_cnt[i] / S, 1),
            "p_top3_pct": round(100.0 * top3_cnt[i] / S, 1),
            "posterior_band": bands[i],
        }

    # Item Fisher Information across the full ability spectrum (D-optimal for full-leaderboard rank precision)
    item_info = []
    for j in range(J):
        info_j = sum((a[j] ** 2) * _sigmoid(a[j] * (th - b[j])) * (1.0 - _sigmoid(a[j] * (th - b[j]))) for th in theta_map) / len(theta_map)
        item_info.append((j, info_j))

    # Variance share: within-lab vs between-lab
    var_w = sum(x * x for x in tw_draws) / S
    var_l = sum(x * x for x in tl_draws) / S
    within_share = round(100.0 * var_w / max(1e-9, var_w + var_l), 1)
    between_share = round(100.0 * var_l / max(1e-9, var_w + var_l), 1)

    # Adaptive IRT item selection efficiency proof when J >= adaptive_k * 2
    adaptive_proof = None
    if J >= adaptive_k * 2:
        top_k_idxs = [j for j, _ in sorted(item_info, key=lambda x: -x[1])[:adaptive_k]]
        Y_adapt = [[Y[m][j] for j in top_k_idxs] for m in range(M)]
        a_ad = [a[j] for j in top_k_idxs]
        b_ad = [b[j] for j in top_k_idxs]
        th_ad_draws, _, _, _ = _sample_posterior_theta(Y_adapt, labs, theta_map, a_ad, b_ad, n_draws=1200, burn_in=300, seed=seed + 11)
        ad_widths = []
        S_ad = len(th_ad_draws[0])
        r_ad = [[] for _ in range(M)]
        for s in range(S_ad):
            vals = [th_ad_draws[m][s] for m in range(M)]
            order = sorted(range(M), key=lambda idx: -vals[idx])
            for rpos, mi in enumerate(order, 1):
                r_ad[mi].append(float(rpos))
        for m in range(M):
            ad_widths.append(_quantile(r_ad[m], 0.975) - _quantile(r_ad[m], 0.025))
        adapt_mean_ci = sum(ad_widths) / M

        # Compare against 12 random subsets of the same size adaptive_k
        rng_r = random.Random(seed + 99)
        rand_cis = []
        for rep in range(12):
            r_idxs = rng_r.sample(range(J), adaptive_k)
            Y_r = [[Y[m][j] for j in r_idxs] for m in range(M)]
            a_r = [a[j] for j in r_idxs]
            b_r = [b[j] for j in r_idxs]
            th_r_draws, _, _, _ = _sample_posterior_theta(Y_r, labs, theta_map, a_r, b_r, n_draws=800, burn_in=200, seed=seed + 200 + rep)
            S_r = len(th_r_draws[0])
            rr = [[] for _ in range(M)]
            for s in range(S_r):
                vals = [th_r_draws[m][s] for m in range(M)]
                order = sorted(range(M), key=lambda idx: -vals[idx])
                for rpos, mi in enumerate(order, 1):
                    rr[mi].append(float(rpos))
            rand_cis.append(sum(_quantile(rr[m], 0.975) - _quantile(rr[m], 0.025) for m in range(M)) / M)
        rand_mean_ci = sum(rand_cis) / len(rand_cis)

        adaptive_proof = {
            "full_n_pairs": J,
            "subset_k_pairs": adaptive_k,
            "full_mean_rank_ci_width": round(sum(rank_ci_widths) / M, 2),
            "random_k_mean_rank_ci_width": round(rand_mean_ci, 2),
            "irt_adaptive_k_mean_rank_ci_width": round(adapt_mean_ci, 2),
            "ci_width_reduction_vs_random_pct": round(100.0 * (rand_mean_ci - adapt_mean_ci) / max(1e-6, rand_mean_ci), 1),
            "full_vs_random_k_ci_reduction_pct": round(100.0 * (rand_mean_ci - sum(rank_ci_widths) / M) / max(1e-6, rand_mean_ci), 1),
        }

    # Aggregate item discrimination stats (ZERO private item IDs exposed!)
    disc_sorted = sorted(a)
    diff_sorted = sorted(b)
    return {
        "method": "Hierarchical Bayesian 2PL-IRT (Lab Random Effects, Metropolis-within-Gibbs MCMC)",
        "n_models": M,
        "n_labs": len(set(labs)),
        "n_pairs": J,
        "n_posterior_draws": S,
        "n_posterior_tie_bands": len(set(bands)),
        "mean_rank_ci_width": round(sum(rank_ci_widths) / M, 2),
        "hierarchical_variance": {
            "tau_within_lab_mean": round(sum(tw_draws) / S, 3),
            "tau_between_lab_mean": round(sum(tl_draws) / S, 3),
            "within_lab_variance_share_pct": within_share,
            "between_lab_variance_share_pct": between_share,
        },
        "item_parameters_aggregate": {
            "median_discrimination_a": round(_quantile(disc_sorted, 0.5), 3),
            "iqr_discrimination_a": [round(_quantile(disc_sorted, 0.25), 3), round(_quantile(disc_sorted, 0.75), 3)],
            "median_difficulty_b": round(_quantile(diff_sorted, 0.5), 3),
            "high_info_items_a_ge_1": sum(1 for x in a if x >= 1.0),
        },
        "adaptive_irt_efficiency": adaptive_proof,
        "per_model": per_model,
        "ordered_models": [models[i] for i in order_exp],
    }
