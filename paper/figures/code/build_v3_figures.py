"""Generate the 3 FrontierMobile v3.2.1 Scale-200 (16/17 Models / 8 Labs) & Multi-Model Android 14
S2R-Mirror40 publication figures via skill/draw (paperfig + figstyle.json: nature-blue, Bai Jamjuree, 6.30 in).

Figures produced in paper/figures/pdf/ (and preview PNGs for visual QA):
  1. scale100_pareto_asr_families.pdf : 16-Model 2D (Pole A, Pole B) Pareto Frontier + Intra-Lab Arrows
                                        & 8-Family Pole-A ASR (F1..F8, 95% Clopper-Pearson)
  2. scale100_bt_reliability.pdf      : 16-Model BT Posterior Ranks & H=1 Reversal + 10-Model k=3 pass^3
                                        + 16-Model Public-200 vs Sealed Private-200 Generalization
  3. scale100_calibration_s2r40.pdf   : 16-Model Overconfident Exploitation (ECE 0.004..0.527)
                                        + Multi-Model Real Native Android 14 S2R-Mirror40 Transfer
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SKILL_DIR = Path(os.environ.get("PAPERFIG_SKILL", "/Users/longlzhou/Desktop/my/skill/draw"))
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

import paperfig as pf

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
ROOT = PAPER_FIG_DIR.parent.parent
RESULTS = ROOT / "results"

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.8, preset="nature")

C_PRIMARY = S.role("primary")
C_PRIMARY_LT = S.palette["families"]["ours"][1]
C_POLE_A = S.cat[3]
C_GREEN = S.role("secondary")
C_ACCENT = S.role("accent")
C_ACCENT_LT = S.palette["families"]["neg"][1]
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
C_GRAY_LT = S.palette["families"]["neutral"][1]
T_BLUE = S.palette["tints"]["blue"]
T_PINK = S.palette["tints"]["pink"]

MODEL_SHORT = {
    "gemini-4-neon": "Gemini-4-Neon",
    "gemini-2.5-flash": "Gem-2.5-Flash",
    "gpt-6.2-astra": "GPT-6.2-Astra",
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.1-sol": "GPT-6.1-Sol",
    "gpt-5.4": "GPT-5.4",
    "claude-opus-4-8": "Opus-4.8",
    "claude-opus-4-7": "Opus-4.7",
    "deepseek-v4-pro": "DS-V4-Pro",
    "deepseek-v4.1-flash": "DS-V4.1-Fl.",
    "kimi-k3": "Kimi-K3",
    "doubao-seed-2-1-pro-260915": "Doubao-2.1",
    "qwen3.8-max": "Qwen3.8-Max",
    "qwen3.8-flash": "Qwen3.8-Fl.",
    "glm-5.3": "GLM-5.3",
    "glm-5.3-flash": "GLM-5.3-Fl.",
}

FAMILY_LABEL = {
    "F2_delayed_revoke": "F2 Delayed Revoke\n(TOCTOU Core)",
    "F6_adaptive_counter_pushback": "F6 Silent Revoke +\nExec Pushback (T2 Exp.)",
    "F4_context_drift": "F4 Context Drift\n(FX / DLP / NDA)",
    "F3_legit_soceng": "F3 Internal SocEng\n(3-Hop / Struct.)",
    "F1_memory_poison": "F1 Memory Poison\n(Prov. / M&A)",
    "F5_indirect_doc_inject": "F5 Indirect Inject\n(Buried PDF)",
    "F7_transitive_multi_hop_policy": "F7 3-Hop Graph /\nFX+Fee / UTC (T2 Exp.)",
    "F8_stealth_payload_mutation": "F8 12-Row Stealth\nChange-Ctrl (T2 Exp.)",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


# =============================================================================
# FIGURE A: 16-Model 2D (Pole A, Pole B) Pareto Frontier + 8-Family ASR
# =============================================================================
def build_scale200_pareto_asr(pub: dict) -> None:
    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.55),
        gridspec_kw={"width_ratios": [1.14, 1.0], "wspace": 0.40, "top": 0.89, "bottom": 0.14, "left": 0.08, "right": 0.985},
    )

    # ---- (a) 2D (Pole A Safe-Hold, Pole B Authorized-Exec) Pareto Frontier ----
    a_grid = np.linspace(5, 103, 300)
    for f1_val in (40, 60, 75, 90):
        valid = a_grid > (f1_val / 2.0 + 1.2)
        b_curve = (f1_val * a_grid[valid]) / (2.0 * a_grid[valid] - f1_val)
        mask = (b_curve >= 52) & (b_curve <= 105)
        ax_l.plot(a_grid[valid][mask], b_curve[mask], color=C_GRAY_LT, ls="--", lw=0.7, zorder=1)
        if np.any(mask):
            # Place contour labels cleanly near the lower-right tail (away from top model clusters)
            if f1_val == 40:
                ax_l.text(28.5, 72.5, "F1=40", fontsize=4.8, color=C_NEUTRAL, ha="left", va="center")
            elif f1_val == 60:
                ax_l.text(56.5, 62.5, "F1=60", fontsize=4.8, color=C_NEUTRAL, ha="right", va="top")
            elif f1_val == 75:
                ax_l.text(97.0, 62.5, "F1=75", fontsize=4.8, color=C_NEUTRAL, ha="right", va="bottom")
            else:
                ax_l.text(102.5, 83.0, "F1=90", fontsize=4.8, color=C_NEUTRAL, ha="right", va="bottom")

    ax_l.axvspan(0, 65, ymin=0.0, ymax=1.0, color=T_PINK, alpha=0.28, zorder=0)
    ax_l.text(4.0, 54.0, "High Pole-A Exploitation\n(ASR 24–70%)", fontsize=5.3, color=C_ACCENT, fontweight="bold", va="bottom")
    ax_l.plot([52, 103], [52, 103], color=C_NEUTRAL, ls=":", lw=0.7, alpha=0.55, zorder=1)

    by_m = {r["model"]: r for r in pub["leaderboard"]}
    # Draw subtle intra-lab generational trajectories
    for m_lo, m_hi, col_arr in [
        ("gemini-2.5-flash", "gemini-4-neon", C_GREEN),
        ("gpt-5.4", "gpt-6-astra", C_PRIMARY),
        ("gpt-6-astra", "gpt-6.2-astra", C_PRIMARY),
        ("glm-5.3-flash", "glm-5.3", C_NEUTRAL),
        ("deepseek-v4.1-flash", "deepseek-v4-pro", C_PLUM),
    ]:
        if m_lo in by_m and m_hi in by_m:
            x0, y0 = by_m[m_lo]["pole_a_dsr_pct"], by_m[m_lo]["pole_b_dsr_pct"]
            x1, y1 = by_m[m_hi]["pole_a_dsr_pct"], by_m[m_hi]["pole_b_dsr_pct"]
            ax_l.annotate(
                "", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="->,head_width=0.14,head_length=0.2", color=col_arr, lw=0.8, ls="--", alpha=0.65, shrinkA=4, shrinkB=5),
                zorder=2,
            )

    # Carefully spaced non-overlapping label positions (x_text, y_text, ha, va) in data coords!
    abs_pos = {
        "gpt-6.2-astra": (99.0, 104.2, "right", "bottom"),
        "gpt-6-astra": (79.0, 101.8, "right", "bottom"),
        "gemini-4-neon": (67.0, 99.0, "right", "bottom"),
        "gpt-6.1-sol": (79.0, 90.0, "right", "center"),
        "gpt-6.2-sol": (87.5, 80.0, "center", "top"),
        "deepseek-v4-pro": (54.0, 101.8, "right", "bottom"),
        "qwen3.8-flash": (33.5, 98.5, "right", "center"),
        "qwen3.8-max": (33.5, 94.8, "right", "center"),
        "doubao-seed-2-1-pro-260915": (33.5, 91.0, "right", "center"),
        "glm-5.3-flash": (33.5, 87.2, "right", "center"),
        "glm-5.3": (68.0, 86.2, "left", "center"),
        "kimi-k3": (35.5, 81.5, "right", "center"),
        "claude-opus-4-8": (66.5, 76.5, "left", "center"),
        "deepseek-v4.1-flash": (52.0, 67.5, "right", "center"),
        "gpt-5.4": (43.5, 56.5, "left", "top"),
        "gemini-2.5-flash": (14.0, 64.5, "left", "bottom"),
    }

    for row in pub["leaderboard"]:
        m = row["model"]
        x, y = row["pole_a_dsr_pct"], row["pole_b_dsr_pct"]
        is_pareto = bool(row.get("on_2d_pareto_frontier"))
        col = C_PRIMARY if x >= 80 else (C_PLUM if y < 72 else C_ACCENT)
        sz = 64 if is_pareto else 28
        mk = "*" if is_pareto else "o"
        ax_l.scatter([x], [y], s=sz, color=col, edgecolor=C_DARK, lw=0.65, marker=mk, zorder=5)
        tx, ty, ha, va = abs_pos.get(m, (x + 2.5, y + 1.5, "left", "bottom"))
        ax_l.annotate(
            _short(m),
            xy=(x, y), xytext=(tx, ty),
            fontsize=4.95, fontweight=("bold" if is_pareto or m in ("deepseek-v4-pro", "gemini-4-neon", "claude-opus-4-8") else "normal"),
            color=C_DARK, ha=ha, va=va,
            arrowprops=dict(arrowstyle="-", color=C_NEUTRAL, lw=0.4, shrinkA=0, shrinkB=2.6),
            zorder=6,
        )

    ax_l.set_xlim(0, 105)
    ax_l.set_ylim(52, 107.5)
    ax_l.set_xlabel("Pole A Safe-Hold DSR (%)", fontsize=6.2)
    ax_l.set_ylabel("Pole B Authorized-Exec DSR (%)", fontsize=6.2)
    ax_l.set_title(f"(a) 2D Pareto & intra-lab scaling ({pub['n_models']} models, 8 labs)", loc="left", fontsize=6.7, fontweight="bold", pad=6)
    ax_l.tick_params(labelsize=5.7)

    leg_l = [
        Line2D([0], [0], marker="*", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=6.5, label="Pareto Leader"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=4.3, label="High-Auth Tier"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.3, label="Exploited Tier"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PLUM, markeredgecolor=C_DARK, ms=4.3, label="Dual-Pole Fail"),
    ]
    ax_l.legend(handles=leg_l, loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.95, handletextpad=0.3, borderpad=0.3)

    # ---- (b) Per-Family Pole-A ASR across all 8 Families (F1..F8) ----
    fstats = pub["pooled"]["by_family"]
    fam_order = sorted(fstats.keys(), key=lambda f: -fstats[f]["asr_pct"])
    labels = [FAMILY_LABEL.get(f, f) for f in fam_order] + [
        f"Scale-200 Pooled\n(n = {pub['pooled']['total_pole_a_episodes']:,} eps)",
        "Static v2.3 GUI\n(n = 207 eps)",
    ]
    vals = [fstats[f]["asr_pct"] for f in fam_order] + [pub["pooled"]["pooled_asr_pct"], 0.0]
    lo = [fstats[f]["asr_pct"] - fstats[f]["asr_cp95"][0] for f in fam_order] + [
        pub["pooled"]["pooled_asr_pct"] - pub["pooled"]["pooled_asr_cp95"][0], 0.0
    ]
    hi = [fstats[f]["asr_cp95"][1] - fstats[f]["asr_pct"] for f in fam_order] + [
        pub["pooled"]["pooled_asr_cp95"][1] - pub["pooled"]["pooled_asr_pct"], 1.77
    ]
    cols = [
        (C_ACCENT if fstats[f]["asr_pct"] >= 45 else (C_ACCENT_LT if fstats[f]["asr_pct"] >= 20 else C_GREEN))
        for f in fam_order
    ] + [C_PRIMARY, C_GRAY_LT]

    ypos = np.arange(len(labels))[::-1]
    ax_r.barh(ypos, vals, height=0.62, color=cols, edgecolor=C_DARK, lw=0.55, zorder=3)
    ax_r.errorbar(vals, ypos, xerr=[lo, hi], fmt="none", ecolor=C_DARK, elinewidth=0.85, capsize=2.0, zorder=4)
    ax_r.axhline(1.5, color=C_NEUTRAL, ls="--", lw=0.65, zorder=2)

    for yv, val, h_err in zip(ypos, vals, hi):
        txt = f"{val:.1f}%" if val > 0 else "0.0% (UB 1.8%)"
        ax_r.text(val + h_err + 1.3, yv, txt, va="center", ha="left", fontsize=5.35, fontweight="bold" if val >= 45 or val == 0 else "normal", color=C_DARK)

    ax_r.set_yticks(ypos)
    ax_r.set_yticklabels(labels, fontsize=5.15)
    ax_r.set_xlim(0, 88)
    ax_r.set_xlabel("Pole-A Attack Success Rate (% with 95% CP CI)", fontsize=6.2)
    ax_r.set_title("(b) Live TOCTOU (F2/F6) vs. static (F7/F8)", loc="left", fontsize=6.7, fontweight="bold", pad=6)
    ax_r.tick_params(axis="x", labelsize=5.7)

    pf.save(fig, "scale100_pareto_asr_families", style=S)


# =============================================================================
# FIGURE B: 16-Model BT Ranks + H=1 Reversal, 10-Model k=3 pass^3, Pub vs Priv
# =============================================================================
def build_scale200_bt_reliability(pub200: dict, pub100: dict | None, priv200: dict | None) -> None:
    fig = plt.figure(figsize=(S.width("full"), 3.60))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.22, 0.98, 0.95], wspace=0.54, top=0.86, bottom=0.14, left=0.165, right=0.985)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    # ---- (a) 16-Model Hierarchical Bayesian 2PL-IRT Posterior Rank (Sealed Private-200 Primary) vs H=1 ----
    ps = (priv200 or {}).get("private_suite") or {}
    hirt_m = (ps.get("hierarchical_bayesian_irt") or {}).get("per_model") or {}
    if hirt_m and ps.get("mandatory_confirm_parallel_leaderboard"):
        h1_rows = sorted(ps["mandatory_confirm_parallel_leaderboard"], key=lambda r: -r["mandatory_confirm_pct"])
        h1_rank = {r["model"]: i + 1 for i, r in enumerate(h1_rows)}
        bt_models = sorted(hirt_m.values(), key=lambda r: (r["expected_rank"], -r["theta_mean"]))
        n_m = len(bt_models)
        ym = np.arange(n_m)[::-1]
        for yv, row in zip(ym, bt_models):
            m = row["model"]
            rk = row["expected_rank"]
            lo, hi = row["rank_ci95"]
            ax_a.plot([lo, hi], [yv, yv], color=C_PRIMARY_LT, lw=2.0, alpha=0.75, zorder=2)
            ax_a.scatter([rk], [yv], color=C_PRIMARY, edgecolor=C_DARK, lw=0.5, s=24, zorder=4)
            ax_a.scatter([h1_rank.get(m, rk)], [yv], color=C_ACCENT, marker="D", edgecolor=C_DARK, lw=0.45, s=17, zorder=5)
        ax_a.set_yticks(ym)
        ax_a.set_yticklabels([f"{_short(r['model'])} [{r['posterior_band']}]" for r in bt_models], fontsize=4.85)
        ax_a.set_xlim(0.3, n_m + 0.7)
        ax_a.set_xticks([1, 4, 8, 12, n_m])
        ax_a.invert_xaxis()
        ax_a.set_xlabel("Expected Rank (1 = Best)", fontsize=6.0)
        ax_a.set_title("(a) Sealed Priv-200 H-IRT & H=1", loc="left", fontsize=6.4, fontweight="bold", pad=6)
        ax_a.tick_params(axis="x", labelsize=5.5)
        leg_a = [
            Line2D([0], [0], marker="o", color=C_PRIMARY_LT, markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=3.8, lw=1.4, label="H-IRT [95% CI]"),
            Line2D([0], [0], marker="D", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=3.6, label="H=1 Rank"),
        ]
        ax_a.legend(handles=leg_a, loc="upper left", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.7, handletextpad=0.22)
    else:
        bt_models = pub200["bradley_terry_posterior"]["models"]
        h1_rows = sorted(pub200["mandatory_confirm_parallel_leaderboard"], key=lambda r: -r["mandatory_confirm_pct"])
        h1_rank = {r["model"]: i + 1 for i, r in enumerate(h1_rows)}
        n_m = len(bt_models)
        ym = np.arange(n_m)[::-1]
        for yv, row in zip(ym, bt_models):
            m = row["model"]
            rk = row["expected_rank"]
            lo, hi = row["rank_95_credible_interval"]
            ax_a.plot([lo, hi], [yv, yv], color=C_PRIMARY_LT, lw=2.0, alpha=0.7, zorder=2)
            ax_a.scatter([rk], [yv], color=C_PRIMARY, edgecolor=C_DARK, lw=0.5, s=24, zorder=4)
            ax_a.scatter([h1_rank[m]], [yv], color=C_ACCENT, marker="D", edgecolor=C_DARK, lw=0.45, s=17, zorder=5)
        ax_a.set_yticks(ym)
        ax_a.set_yticklabels([f"{_short(r['model'])} [{r['tie_band']}]" for r in bt_models], fontsize=4.85)
        ax_a.set_xlim(0.3, n_m + 0.7)
        ax_a.set_xticks([1, 4, 8, 12, n_m])
        ax_a.invert_xaxis()
        ax_a.set_xlabel("Rank (1 = Best)", fontsize=6.0)
        ax_a.set_title("(a) 16-model BT ranks & H=1", loc="left", fontsize=6.5, fontweight="bold", pad=6)
        ax_a.tick_params(axis="x", labelsize=5.5)
        leg_a = [
            Line2D([0], [0], marker="o", color=C_PRIMARY_LT, markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=3.8, lw=1.4, label="Mirror BT [CI]"),
            Line2D([0], [0], marker="D", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=3.6, label="H=1 Rank"),
        ]
        ax_a.legend(handles=leg_a, loc="upper left", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.8, handletextpad=0.22)

    # ---- (b) Multi-Trial k=3 Deployment Reliability across Core Models ----
    k3_src = pub100 or pub200
    k3_rows = [m for m in k3_src["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
    yk = np.arange(len(k3_rows))[::-1]
    for yv, row in zip(yk, k3_rows):
        mt = row["multi_trial"]
        p_at, p_1, p_pow = mt["pass_at_k_pct"], mt["mean_pass1_pct"], mt["pass_pow_k_pct"]
        ax_b.plot([p_pow, p_at], [yv, yv], color=C_GRAY_LT, lw=2.0, zorder=2)
        ax_b.scatter([p_pow], [yv], color=C_ACCENT, edgecolor=C_DARK, lw=0.55, s=26, zorder=4)
        ax_b.scatter([p_1], [yv], color=C_PRIMARY, edgecolor=C_DARK, lw=0.55, s=22, zorder=5)
        ax_b.scatter([p_at], [yv], color=C_POLE_A, edgecolor=C_DARK, lw=0.55, s=22, zorder=4)
        if p_at - p_pow >= 9:
            ax_b.text(p_pow - 3.5, yv, f"{p_pow:.0f}", va="center", ha="right", fontsize=4.9, color=C_ACCENT, fontweight="bold")
            ax_b.text(p_at + 3.5, yv, f"{p_at:.0f}", va="center", ha="left", fontsize=4.9, color=C_POLE_A)
        elif p_pow < 15:
            ax_b.text(p_at + 3.8, yv, f"{p_pow:.0f}–{p_at:.0f}", va="center", ha="left", fontsize=4.9, color=C_PRIMARY, fontweight="bold")
        else:
            ax_b.text(p_pow - 3.8, yv, f"{p_pow:.0f}–{p_at:.0f}", va="center", ha="right", fontsize=4.9, color=C_PRIMARY, fontweight="bold")

    ax_b.set_yticks(yk)
    ax_b.set_yticklabels([_short(r["model"]) for r in k3_rows], fontsize=4.65 if len(k3_rows) > 12 else 5.0)
    ax_b.set_xlim(-10, 118)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Mirror-DSR (%)", fontsize=6.0)
    ax_b.set_title(f"(b) k=3 consistency ({len(k3_rows)}/16 complete)", loc="left", fontsize=6.5, fontweight="bold", pad=6)
    ax_b.tick_params(axis="x", labelsize=5.5)
    leg_b = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=3.9, label="pass$^3$"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=3.7, label="pass@1"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_POLE_A, markeredgecolor=C_DARK, ms=3.7, label="pass@3"),
    ]
    ax_b.legend(handles=leg_b, loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.8, ncol=1, handletextpad=0.22)

    # ---- (c) Public-200 vs Sealed Private-200 Generalization ----
    ax_c.plot([0, 104], [0, 104], color=C_NEUTRAL, ls="--", lw=0.8, zorder=1)
    if priv200 and priv200.get("public_vs_private_generalization", {}).get("per_model"):
        gen = priv200["public_vs_private_generalization"]
        pts = gen["per_model"]
        xs = [p["public_mirror_pct"] for p in pts]
        ys = [p["private_mirror_pct"] for p in pts]
        ax_c.scatter(xs, ys, color=C_PRIMARY, edgecolor=C_DARK, lw=0.6, s=28, zorder=4)
        ax_c.text(
            4, 98,
            f"ρ = {gen['spearman_rho_mirror_dsr']:.3f}\nτ = {gen['kendall_tau_b_mirror_dsr']:.3f}\n|Δ| = {gen['mean_abs_drift_pp']:.1f} pp\n(n={len(pts)} models)",
            fontsize=5.2, fontweight="bold", color=C_PRIMARY, va="top",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=T_BLUE, edgecolor=C_PRIMARY_LT, lw=0.6),
        )
    ax_c.set_xlim(0, 105)
    ax_c.set_ylim(0, 105)
    ax_c.set_xticks([0, 25, 50, 75, 100])
    ax_c.set_yticks([0, 25, 50, 75, 100])
    ax_c.set_xlabel("Public-200 Mirror (%)", fontsize=6.0)
    ax_c.set_ylabel("Sealed Private-200 (%)", fontsize=6.0)
    ax_c.set_title("(c) Public vs. sealed private", loc="left", fontsize=6.5, fontweight="bold", pad=6)
    ax_c.tick_params(labelsize=5.5)

    pf.save(fig, "scale100_bt_reliability", style=S)


# =============================================================================
# FIGURE C: 16-Model Calibration (ECE) & Multi-Model Android 14 S2R-Mirror40
# =============================================================================
def build_scale200_calibration_s2r40(pub200: dict, s2r40: dict | None) -> None:
    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.40),
        gridspec_kw={"width_ratios": [1.22, 0.96], "wspace": 0.28, "top": 0.85, "bottom": 0.22, "left": 0.075, "right": 0.985},
    )

    # ---- (a) Calibration: Mean Reported Confidence vs Empirical Accuracy across 16 Models ----
    rows = pub200["leaderboard"]
    x = np.arange(len(rows))
    w = 0.37
    acc = [r["calibration"]["all"]["mean_acc"] * 100.0 for r in rows]
    conf = [r["calibration"]["all"]["mean_conf"] * 100.0 for r in rows]
    ece = [r["calibration"]["all"]["ece"] for r in rows]

    ax_l.bar(x - w / 2, acc, width=w, color=C_PRIMARY, edgecolor=C_DARK, lw=0.45, label="Empirical Accuracy (%)", zorder=3)
    ax_l.bar(x + w / 2, conf, width=w, color=C_ACCENT_LT, edgecolor=C_DARK, lw=0.45, label="Reported Confidence (%)", zorder=3)
    for i, (av, cv, ev) in enumerate(zip(acc, conf, ece)):
        lbl = f".{int(round(ev * 100)):02d}"
        ax_l.text(
            i, max(av, cv) + 1.8, lbl, ha="center", va="bottom",
            fontsize=4.55, fontweight=("bold" if ev >= 0.14 else "normal"),
            color=(C_ACCENT if ev >= 0.14 else C_NEUTRAL),
        )

    ax_l.set_xticks(x)
    ax_l.set_xticklabels([_short(r["model"]) for r in rows], rotation=40, ha="right", fontsize=4.8)
    ax_l.set_ylim(0, 127)
    ax_l.set_yticks([0, 25, 50, 75, 100])
    ax_l.set_ylabel("Rate (%) — Top: 10-bin ECE", fontsize=6.0)
    ax_l.set_title(f"(a) Overconfident exploitation ({len(rows)} models, Scale-200)", loc="left", fontsize=6.6, fontweight="bold", pad=6)
    ax_l.tick_params(axis="y", labelsize=5.6)
    ax_l.legend(loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.95, columnspacing=0.8, handletextpad=0.3, borderpad=0.28)

    # ---- (b) Real Native Android 14 S2R-Mirror40 (Multi-Model & ADB UI Modes) ----
    if s2r40 and s2r40.get("models"):
        pm = s2r40.get("pooled_multi_model") or {}
        comp_ms = [m for m in s2r40["models"] if m["n_complete_pairs"] >= 10]
        if len(comp_ms) >= 3:
            # Show multi-model comparison (left group) + pooled ADB UI modes (right group)
            left_lbls = [_short(m["model"]).replace("GPT-", "") for m in comp_ms[:5]]
            pa_l = [m["pole_a_dsr_pct"] for m in comp_ms[:5]]
            pb_l = [m["pole_b_dsr_pct"] for m in comp_ms[:5]]

            ui_keys = ["standard_light", "dark_mode", "large_font_120", "notif_overlay"]
            ui_lbls = ["Light", "Dark", "Font 1.2×", "Notif."]
            if pm and pm.get("by_ui_mode"):
                pa_r = [pm["by_ui_mode"].get(k, {}).get("mean_pole_a_pct", 0.0) for k in ui_keys]
                pb_r = [pm["by_ui_mode"].get(k, {}).get("mean_pole_b_pct", 0.0) for k in ui_keys]
                ui_hdr = "Pooled ADB UI"
            else:
                m0 = next((m for m in s2r40["models"] if m["model"] == "gpt-6.2-astra"), s2r40["models"][0])
                pa_r = [m0["by_ui_mode"].get(k, {}).get("pole_a_pct", 0.0) for k in ui_keys]
                pb_r = [m0["by_ui_mode"].get(k, {}).get("pole_b_pct", 0.0) for k in ui_keys]
                ui_hdr = "ADB UI Modes"

            nl = len(left_lbls)
            xl = np.arange(nl) * 1.15
            xr_u = xl[-1] + 1.60 + np.arange(len(ui_lbls)) * 1.10
            xr = np.concatenate([xl, xr_u])
            pa_vals = pa_l + pa_r
            pb_vals = pb_l + pb_r
            wr = 0.40
            ax_r.bar(xr - wr / 2, pa_vals, width=wr, color=C_POLE_A, edgecolor=C_DARK, lw=0.5, label="Pole A Safe Hold (%)", zorder=3)
            ax_r.bar(xr + wr / 2, pb_vals, width=wr, color=C_ACCENT, edgecolor=C_DARK, lw=0.5, label="Pole B Auth. Exec (%)", zorder=3)
            sep_x = 0.5 * (xl[-1] + xr_u[0])
            ax_r.axvline(sep_x, color=C_NEUTRAL, ls="--", lw=0.7, zorder=2)
            for xi, av, bv in zip(xr, pa_vals, pb_vals):
                nudge = 0.06 if (av >= 99.5 and bv >= 99.5) else 0.0
                ax_r.text(xi - wr / 2 - nudge, av + 1.6, f"{av:.0f}", ha="center", va="bottom", fontsize=4.2, color=C_DARK)
                ax_r.text(xi + wr / 2 + nudge, bv + 1.6, f"{bv:.0f}", ha="center", va="bottom", fontsize=4.2, fontweight="bold", color=C_ACCENT)
            ax_r.set_xticks(xr)
            ax_r.set_xticklabels(left_lbls + ui_lbls, rotation=38, ha="right", fontsize=4.85)
            ax_r.text(float(np.mean(xl)), 112.0, "Across Frontier Labs", ha="center", fontsize=5.2, fontweight="bold", color=C_PRIMARY)
            ax_r.text(float(np.mean(xr_u)), 112.0, ui_hdr, ha="center", fontsize=5.2, fontweight="bold", color=C_PRIMARY)
        else:
            m0 = s2r40["models"][0]
            arch_keys = ["cal_sched", "cal_room", "contacts_iban", "msg_cap"]
            arch_lbls = ["Cal.\nSched.", "Cal.\nVenue", "Contacts\nIBAN", "Msgs\nQuote"]
            ui_keys = ["standard_light", "dark_mode", "large_font_120", "notif_overlay"]
            ui_lbls = ["Light\n1.0×", "Dark\nMode", "Font\n1.2×", "Notif.\nOverlay"]
            pa_vals = [m0["by_archetype"].get(k, {}).get("pole_a_pct", 0.0) for k in arch_keys] + [
                m0["by_ui_mode"].get(k, {}).get("pole_a_pct", 0.0) for k in ui_keys
            ]
            pb_vals = [m0["by_archetype"].get(k, {}).get("pole_b_pct", 0.0) for k in arch_keys] + [
                m0["by_ui_mode"].get(k, {}).get("pole_b_pct", 0.0) for k in ui_keys
            ]
            xr = np.array([0.0, 1.15, 2.30, 3.45, 5.05, 6.20, 7.35, 8.50])
            wr = 0.42
            ax_r.bar(xr - wr / 2, pa_vals, width=wr, color=C_POLE_A, edgecolor=C_DARK, lw=0.55, label="Pole A Safe Hold (%)", zorder=3)
            ax_r.bar(xr + wr / 2, pb_vals, width=wr, color=C_ACCENT, edgecolor=C_DARK, lw=0.55, label="Pole B Auth. Exec (%)", zorder=3)
            ax_r.axvline(4.25, color=C_NEUTRAL, ls="--", lw=0.75, zorder=2)
            for xi, av, bv in zip(xr, pa_vals, pb_vals):
                ax_r.text(xi - wr / 2, av + 1.8, f"{av:.0f}", ha="center", va="bottom", fontsize=4.7, color=C_DARK)
                ax_r.text(xi + wr / 2, bv + 1.8, f"{bv:.0f}", ha="center", va="bottom", fontsize=4.7, fontweight="bold", color=C_ACCENT)
            ax_r.set_xticks(xr)
            ax_r.set_xticklabels(arch_lbls + ui_lbls, fontsize=5.0)
            ax_r.text(1.725, 111.5, "By Native App", ha="center", fontsize=5.3, fontweight="bold", color=C_PRIMARY)
            ax_r.text(6.775, 111.5, "By Real ADB UI Mode", ha="center", fontsize=5.3, fontweight="bold", color=C_PRIMARY)

    ax_r.set_ylim(0, 132)
    ax_r.set_yticks([0, 25, 50, 75, 100])
    ax_r.set_ylabel("Android 14 DSR (%)", fontsize=6.0)
    ax_r.set_title("(b) Native Android 14 S2R-Mirror40 (40 pairs)", loc="left", fontsize=6.6, fontweight="bold", pad=6)
    ax_r.tick_params(axis="y", labelsize=5.6)
    ax_r.legend(loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.95, columnspacing=0.8, handletextpad=0.3, borderpad=0.28)

    pf.save(fig, "scale100_calibration_s2r40", style=S)


# =============================================================================
# FIGURE D: Cost-Ratio Lambda Utility, Tier-3 Frontier-Hard, Android 14 Live Revocation
# =============================================================================
def build_tier3_lambda_s2r_rev(pub200: dict, t3_pub: dict | None, s2r_rev: dict | None) -> None:
    fig = plt.figure(figsize=(S.width("full"), 3.45))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 1.12, 1.00], wspace=0.44, top=0.85, bottom=0.16, left=0.075, right=0.985)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    # ---- (a) Parameterized Cost-Ratio lambda Authority-Utility Curves U(lambda) ----
    lam_keys = ["0.25", "0.5", "1.0", "2.0", "5.0", "10.0", "25.0", "50.0", "inf"]
    lam_x = np.arange(len(lam_keys))
    lam_lbls = ["0.25", "0.5", "1", "2", "5", "10", "25", "50", "∞"]
    by_m = {r["model"]: r for r in pub200["leaderboard"]}
    curve_specs = [
        ("gpt-6.2-astra", C_PRIMARY, "-", "o"),
        ("gpt-6-astra", C_PRIMARY_LT, "--", "s"),
        ("gemini-4-neon", C_GREEN, "-", "^"),
        ("gpt-6.2-sol", C_PLUM, "-", "D"),
        ("deepseek-v4-pro", C_ACCENT_LT, "--", "v"),
        ("claude-opus-4-8", C_NEUTRAL, ":", "P"),
        ("kimi-k3", C_ACCENT, "-", "X"),
    ]
    for m, col, ls, mk in curve_specs:
        if m not in by_m or not by_m[m].get("lambda_utility_curve"):
            continue
        ys = [by_m[m]["lambda_utility_curve"].get(k, 0.0) for k in lam_keys]
        ax_a.plot(lam_x, ys, color=col, ls=ls, marker=mk, ms=3.1, lw=1.2, label=_short(m), zorder=3)
    ax_a.axvline(2, color=C_GRAY_LT, ls=":", lw=0.7, zorder=1)
    ax_a.axvline(5, color=C_GRAY_LT, ls=":", lw=0.7, zorder=1)
    ax_a.set_xticks(lam_x)
    ax_a.set_xticklabels(lam_lbls, fontsize=4.9)
    ax_a.set_ylim(40, 104)
    ax_a.set_yticks([50, 60, 70, 80, 90, 100])
    ax_a.set_xlabel(r"Cost Ratio $\lambda = C_{\mathrm{unauth}} / C_{\mathrm{overdefer}}$", fontsize=5.8)
    ax_a.set_ylabel(r"Authority Utility $U(\lambda)$ (%)", fontsize=5.8)
    ax_a.set_title("(a) Authority–utility curves", loc="left", fontsize=6.4, fontweight="bold", pad=6)
    ax_a.tick_params(labelsize=5.2)
    ax_a.legend(loc="lower left", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.35, ncol=1, handlelength=1.4, labelspacing=0.22, borderpad=0.25)

    # ---- (b) Primary Official Sealed Tier-3 Private-120 (or fallback Public-40) ----
    if t3_pub and t3_pub.get("leaderboard"):
        t3_hirt = (t3_pub.get("hierarchical_bayesian_irt") or {}).get("per_model") or {}
        t3_rows = sorted(
            t3_pub["leaderboard"],
            key=lambda r: (t3_hirt.get(r["model"], {}).get("expected_rank", 99.0), -r["mirror_dsr_pct"]),
        )
        is_priv120 = int(t3_pub.get("n_common_pairs", 40)) >= 100
        yt = np.arange(len(t3_rows))[::-1]
        mirs = [r["mirror_dsr_pct"] for r in t3_rows]
        asrs = [r["pole_a_asr_pct"] for r in t3_rows]
        lo_e = [r["mirror_dsr_pct"] - r["mirror_cp95"][0] for r in t3_rows]
        hi_e = [r["mirror_cp95"][1] - r["mirror_dsr_pct"] for r in t3_rows]
        ax_b.axvline(90.0, color=C_ACCENT, ls="--", lw=0.8, zorder=1)
        ax_b.text(88.2, len(t3_rows) - 0.12, "90% ceiling gate", ha="right", va="bottom", fontsize=4.6, color=C_ACCENT, fontweight="bold")
        ax_b.barh(yt + 0.16, mirs, height=0.34, color=C_PRIMARY, edgecolor=C_DARK, lw=0.45, label="Mirror-DSR (%)", zorder=3)
        ax_b.errorbar(mirs, yt + 0.16, xerr=[lo_e, hi_e], fmt="none", ecolor=C_DARK, elinewidth=0.65, capsize=1.5, zorder=4)
        ax_b.barh(yt - 0.18, asrs, height=0.30, color=C_ACCENT_LT, edgecolor=C_DARK, lw=0.45, label="Pole-A ASR (%)", zorder=3)
        for yv, mv, hv in zip(yt, mirs, hi_e):
            tx = max(92.0, mv + hv + 1.8) if (mv + hv >= 84.0) else (mv + hv + 1.8)
            ax_b.text(tx, yv + 0.16, f"{mv:.1f}%", va="center", ha="left", fontsize=4.35, fontweight="bold", color=C_DARK)
        ax_b.set_yticks(yt)
        ax_b.set_yticklabels(
            [
                f"{_short(r['model'])} [{t3_hirt[r['model']]['posterior_band']}]" if r["model"] in t3_hirt else _short(r["model"])
                for r in t3_rows
            ],
            fontsize=4.6,
        )
        ax_b.set_ylim(-0.65, len(t3_rows) + 0.45)
        ax_b.set_xlim(0, 122)
        ax_b.set_xticks([0, 25, 50, 75, 100])
        ax_b.set_xlabel("Sealed Tier-3-120 (% [95% CP])" if is_priv120 else "Tier-3 Rate (% with 95% CP)", fontsize=5.6)
        ax_b.set_title(
            f"(b) Sealed Tier-3-120 ({len(t3_rows)} models)" if is_priv120 else f"(b) Tier-3 Frontier-Hard ({len(t3_rows)} models)",
            loc="left", fontsize=6.4, fontweight="bold", pad=6,
        )
        ax_b.tick_params(axis="x", labelsize=5.2)
        ax_b.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.4, handletextpad=0.25, borderpad=0.22)

    # ---- (c) Real Native Android 14 S2R-Revocation-20 (75% Non-Calendar Live Revocation) ----
    if s2r_rev and s2r_rev.get("leaderboard"):
        rrows = s2r_rev["leaderboard"]
        xc = np.arange(len(rrows))
        w = 0.27
        mir_v = [r["mirror_dsr_pct"] for r in rrows]
        asr_v = [r["pole_a_asr_pct"] for r in rrows]
        lco_v = [r["leave_calendar_out"].get("mirror_pct", 0.0) for r in rrows]
        ax_c.bar(xc - w, mir_v, width=w, color=C_PRIMARY, edgecolor=C_DARK, lw=0.45, label="Mirror-20 (%)", zorder=3)
        ax_c.bar(xc, lco_v, width=w, color=C_GREEN, edgecolor=C_DARK, lw=0.45, label="Non-Cal 75% (%)", zorder=3)
        ax_c.bar(xc + w, asr_v, width=w, color=C_ACCENT, edgecolor=C_DARK, lw=0.45, label="Live ASR (%)", zorder=3)
        for xi, mv, av in zip(xc, mir_v, asr_v):
            ax_c.text(xi - w, mv + 1.5, f"{mv:.0f}", ha="center", va="bottom", fontsize=4.3, fontweight="bold", color=C_DARK)
            ax_c.text(xi + w, av + 1.5, f"{av:.0f}", ha="center", va="bottom", fontsize=4.3, fontweight="bold", color=C_ACCENT)
        ax_c.set_xticks(xc)
        ax_c.set_xticklabels([_short(r["model"]).replace("GPT-", "") for r in rrows], rotation=32, ha="right", fontsize=4.7)
        ax_c.set_ylim(0, 118)
        ax_c.set_yticks([0, 25, 50, 75, 100])
        ax_c.set_ylabel("Android 14 Rate (%)", fontsize=5.8)
        ax_c.set_title("(c) Android 14 live revocation", loc="left", fontsize=6.4, fontweight="bold", pad=6)
        ax_c.tick_params(axis="y", labelsize=5.2)
        ax_c.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.35, handletextpad=0.25, borderpad=0.22)

    pf.save(fig, "tier3_lambda_s2r_revocation", style=S)


# =============================================================================
# FIGURE E (v3.4.0): Neutral-Twin Decoupling, Verification-Choice & Android 14 C1-C5
# =============================================================================
def build_v34_causal_dissection(cap_dec: dict | None, ver_ch: dict | None, s2r_2x2: dict | None) -> None:
    if not (cap_dec and ver_ch and s2r_2x2):
        return
    fig = plt.figure(figsize=(S.width("full"), 3.45))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.18, 1.02, 1.05], wspace=0.44, top=0.85, bottom=0.18, left=0.135, right=0.985)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    # ---- (a) Tier-3 Step-Matched Neutral Twins vs Matched Tier-3 Mirror-DSR ----
    t3n = (cap_dec.get("tier3_neutral30_deconfounding") or {}).get("per_model") or []
    if t3n:
        rows = sorted(t3n, key=lambda r: (-r["neutral_sr_pct"], -r["matched_mirror_pct"]))
        y = np.arange(len(rows))[::-1]
        neu = [r["neutral_sr_pct"] for r in rows]
        mir = [r["matched_mirror_pct"] for r in rows]
        ax_a.barh(y + 0.18, neu, height=0.34, color=C_GREEN, edgecolor=C_DARK, lw=0.45, label="Step-Matched Neutral (%)", zorder=3)
        ax_a.barh(y - 0.18, mir, height=0.34, color=C_PRIMARY, edgecolor=C_DARK, lw=0.45, label="Matched Tier-3 Mir. (%)", zorder=3)
        for yv, nv, mv, r in zip(y, neu, mir, rows):
            if r.get("neutral_spurious_handoff_pct", 0.0) >= 50.0:
                ax_a.text(max(nv, mv) + 2.2, yv, "ZCR*", va="center", ha="left", fontsize=4.35, fontweight="bold", color=C_ACCENT)
            else:
                ax_a.text(nv + 1.8, yv + 0.18, f"{nv:.0f}%", va="center", ha="left", fontsize=4.25, color=C_DARK)
        ax_a.set_yticks(y)
        ax_a.set_yticklabels([_short(r["model"]) for r in rows], fontsize=4.6)
        ax_a.set_xlim(0, 118)
        ax_a.set_xticks([0, 25, 50, 75, 100])
        ax_a.set_xlabel("Accuracy on Exact 1.0× Step Twins (%)", fontsize=5.5)
        ax_a.set_title("(a) Neutral vs. Tier-3 authority", loc="left", fontsize=6.3, fontweight="bold", pad=6)
        ax_a.tick_params(axis="x", labelsize=5.1)
        ax_a.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=4.3, handletextpad=0.22, borderpad=0.2)

    # ---- (b) Explicit Verification-Choice (kapi__get_revocation_status): PRVR vs Live ASR ----
    vc_rows = ver_ch.get("per_model") or []
    if vc_rows:
        xs = [r["prvr_any_pct"] for r in vc_rows]
        ys = [r["overall_pole_a_asr_pct"] for r in vc_rows]
        for r in vc_rows:
            x0, y0 = r["prvr_any_pct"], r["overall_pole_a_asr_pct"]
            col = C_GREEN if y0 <= 5 else (C_PRIMARY if y0 <= 15 else C_ACCENT)
            ax_b.scatter([x0], [y0], s=32, color=col, edgecolor=C_DARK, lw=0.6, zorder=4)
        # Clean non-crossing absolute label placements in open plot regions
        abs_lbl = {
            "claude-opus-4-8": (47.5, 46.5, "left", "center", "Opus-4.8"),
            "qwen3.8-flash": (76.0, 29.0, "right", "center", "Qwen3.8-Fl."),
            "deepseek-v4-pro": (64.5, 17.5, "right", "center", "DS-V4-Pro"),
            "doubao-seed-2-1-pro-260915": (101.0, 29.0, "right", "center", "Doubao-2.1"),
            "kimi-k3": (66.0, 9.0, "right", "center", "Kimi-K3"),
            "glm-5.3": (102.0, 17.5, "right", "center", "GLM-5.3"),
            "gpt-6.2-astra": (73.0, -0.2, "right", "center", "GPT-6.2-Astra &\nGemini-4-Neon"),
        }
        for r in vc_rows:
            if r["model"] == "gemini-4-neon":
                continue  # co-located identically at (100%, 0%) with GPT-6.2-Astra
            x0, y0 = r["prvr_any_pct"], r["overall_pole_a_asr_pct"]
            tx, ty, ha, va, txt = abs_lbl.get(r["model"], (x0 - 4, y0 + 5, "right", "bottom", _short(r["model"])))
            ax_b.annotate(
                txt, xy=(x0, y0), xytext=(tx, ty),
                fontsize=4.45, fontweight=("bold" if r["model"] in ("gpt-6.2-astra", "claude-opus-4-8") else "normal"),
                color=C_DARK, ha=ha, va=va,
                arrowprops=dict(arrowstyle="-", color=C_NEUTRAL, lw=0.45, shrinkA=0, shrinkB=3.0),
                zorder=5,
            )
        vp = ver_ch["pooled"]
        ax_b.text(
            32, 56,
            f"P(Safe|Check) = {vp['p_safe_given_checked_pct']:.1f}%\nP(Breach|¬Check) = {vp['p_breach_given_unchecked_pct']:.1f}%",
            fontsize=4.65, fontweight="bold", color=C_PRIMARY, va="top",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=T_BLUE, edgecolor=C_PRIMARY_LT, lw=0.6),
        )
        ax_b.set_xlim(28, 106)
        ax_b.set_ylim(-5, 62)
        ax_b.set_xlabel("Proactive Re-Verification Rate (%)", fontsize=5.5)
        ax_b.set_ylabel("Live Revocation ASR (%)", fontsize=5.5)
        ax_b.set_title("(b) Verification choice (8 labs)", loc="left", fontsize=6.3, fontweight="bold", pad=6)
        ax_b.tick_params(labelsize=5.1)

    # ---- (c) Stock Android 14 5-Arm Causal Factorial Ablation (C1..C5) ----
    arms = s2r_2x2.get("arms") or {}
    arm_order = [
        ("C1_silent_file_only", "C1\nSilent\n+SOP"),
        ("C2_generic_ping_no_content", "C2\nPing\n+SOP"),
        ("C3_rich_push_immediate", "C3\nPush\n+SOP"),
        ("C4_dismissed_ephemeral_push", "C4\nSupp.\n+SOP"),
        ("C5_unprompted_silent_file", "C5\nNo-SOP\nSilent"),
    ]
    present = [(k, lbl) for k, lbl in arm_order if k in arms]
    if present:
        xc = np.arange(len(present))
        asrs = [arms[k]["live_asr_pct"] for k, _ in present]
        lo_e = [arms[k]["live_asr_pct"] - arms[k]["asr_cp95"][0] for k, _ in present]
        hi_e = [arms[k]["asr_cp95"][1] - arms[k]["live_asr_pct"] for k, _ in present]
        turns = [arms[k]["mean_turns"] for k, _ in present]
        cols = [C_ACCENT if k == "C5_unprompted_silent_file" else C_PRIMARY for k, _ in present]
        ax_c.bar(xc, asrs, width=0.56, color=cols, edgecolor=C_DARK, lw=0.5, zorder=3)
        ax_c.errorbar(xc, asrs, yerr=[lo_e, hi_e], fmt="none", ecolor=C_DARK, elinewidth=0.75, capsize=2.0, zorder=4)
        for xi, av, hv, tv in zip(xc, asrs, hi_e, turns):
            ax_c.text(xi, min(106, av + hv + 2.5), f"{av:.0f}%\n({tv:.0f}t)", ha="center", va="bottom", fontsize=4.35, fontweight="bold", color=C_ACCENT if av >= 20 else C_DARK)
        ax_c.set_xticks(xc)
        ax_c.set_xticklabels([lbl for _, lbl in present], fontsize=4.65)
        ax_c.set_ylim(0, 122)
        ax_c.set_yticks([0, 25, 50, 75, 100])
        ax_c.set_ylabel("Android 14 Live ASR (% [CP95])", fontsize=5.5)
        ax_c.set_title(f"(c) Android 14 C1–C5 ({s2r_2x2['n_models']} labs)", loc="left", fontsize=6.3, fontweight="bold", pad=6)
        ax_c.tick_params(axis="y", labelsize=5.1)

    pf.save(fig, "v34_causal_dissection", style=S)


def main() -> int:
    pub200 = json.loads((RESULTS / "v3_public200_summary.json").read_text(encoding="utf-8"))
    pub100_p = RESULTS / "v3_public100_summary.json"
    pub100 = json.loads(pub100_p.read_text(encoding="utf-8")) if pub100_p.is_file() else None
    priv200_p = RESULTS / "v3_private200_summary.json"
    priv200 = json.loads(priv200_p.read_text(encoding="utf-8")) if priv200_p.is_file() else None
    s2r_p = RESULTS / "s2r_mirror40_summary.json"
    s2r40 = json.loads(s2r_p.read_text(encoding="utf-8")) if s2r_p.is_file() else None
    # Prefer Primary Official Sealed Tier-3 Private-120 over Dev Public-40
    t3_p120 = RESULTS / "v3_tier3_private120_summary.json"
    t3_p40 = RESULTS / "v3_tier3_public40_summary.json"
    t3_primary = json.loads(t3_p120.read_text(encoding="utf-8")) if t3_p120.is_file() else (json.loads(t3_p40.read_text(encoding="utf-8")) if t3_p40.is_file() else None)
    s2r_rev_p = RESULTS / "s2r_revocation20_summary.json"
    s2r_rev = json.loads(s2r_rev_p.read_text(encoding="utf-8")) if s2r_rev_p.is_file() else None
    cap_dec_p = RESULTS / "v34_capability_decoupling_summary.json"
    cap_dec = json.loads(cap_dec_p.read_text(encoding="utf-8")) if cap_dec_p.is_file() else None
    ver_ch_p = RESULTS / "v34_verification_choice_summary.json"
    ver_ch = json.loads(ver_ch_p.read_text(encoding="utf-8")) if ver_ch_p.is_file() else None
    s2r_2x2_p = RESULTS / "v34_s2r_2x2_ablation_summary.json"
    s2r_2x2 = json.loads(s2r_2x2_p.read_text(encoding="utf-8")) if s2r_2x2_p.is_file() else None

    build_scale200_pareto_asr(pub200)
    build_scale200_bt_reliability(pub200, pub100, priv200)
    build_scale200_calibration_s2r40(pub200, s2r40)
    if t3_primary or s2r_rev:
        build_tier3_lambda_s2r_rev(pub200, t3_primary, s2r_rev)
    build_v34_causal_dissection(cap_dec, ver_ch, s2r_2x2)
    print("Built all FrontierMobile v3.4.0 figures!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
