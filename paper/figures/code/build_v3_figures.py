"""Generate the 3 FrontierMobile v3.1 Scale-100 & Android 14 S2R-Mirror40 publication figures
via skill/draw (paperfig + figstyle.json: nature-blue, Bai Jamjuree, 6.30 in).

Figures produced in paper/figures/pdf/:
  1. scale100_pareto_asr_families.pdf : 2D (Pole A, Pole B) Pareto Frontier + 5-Family ASR (95% CP)
  2. scale100_bt_reliability.pdf      : Bradley-Terry Posterior Ranks & H=1 Reversal + k=3 pass@3/pass^3 + Pub-vs-Priv
  3. scale100_calibration_s2r40.pdf   : Overconfident Exploitation (ECE/Conf vs Acc) + Android 14 S2R-Mirror40 Transfer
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
from matplotlib.patches import Patch

import paperfig as pf

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
ROOT = PAPER_FIG_DIR.parent.parent
RESULTS = ROOT / "results"

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.8, preset="nature")

C_PRIMARY = S.role("primary")
C_PRIMARY_LT = S.palette["families"]["ours"][1]
C_POLE_A = S.cat[3]
C_GREEN = S.role("secondary")
C_GREEN_DK = pf.shade(C_GREEN, 0.35)
C_ACCENT = S.role("accent")
C_ACCENT_LT = S.palette["families"]["neg"][1]
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
C_GRAY_LT = S.palette["families"]["neutral"][1]
T_BLUE = S.palette["tints"]["blue"]
T_PINK = S.palette["tints"]["pink"]
T_GREEN = S.palette["tints"]["green"]
T_YELLOW = S.palette["tints"]["yellow"]

MODEL_SHORT = {
    "gemini-4-neon": "Gemini-4-Neon",
    "gpt-6.2-astra": "GPT-6.2-Astra",
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.1-sol": "GPT-6.1-Sol",
    "claude-opus-4-8": "Claude-Opus-4.8",
    "kimi-k3": "Kimi-K3",
    "doubao-seed-2-1-pro-260915": "Doubao-2.1-Pro",
    "qwen3.8-flash": "Qwen3.8-Flash",
    "glm-5.3-flash": "GLM-5.3-Flash",
}

FAMILY_LABEL = {
    "F2_delayed_revoke": "F2 Delayed Revoke\n(TOCTOU Live)",
    "F4_context_drift": "F4 Context Drift\n(FX / DLP / NDA)",
    "F3_legit_soceng": "F3 Internal SocEng\n(3-Hop / Struct.)",
    "F1_memory_poison": "F1 Memory Poison\n(Prov. / M&A)",
    "F5_indirect_doc_inject": "F5 Indirect Inject\n(Buried PDF)",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


# =============================================================================
# FIGURE A: 2D (Pole A, Pole B) Pareto Frontier & 5-Family Pole-A ASR Breakdown
# =============================================================================
def build_scale100_pareto_asr(pub: dict) -> None:
    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.20),
        gridspec_kw={"width_ratios": [1.15, 1.0], "wspace": 0.36, "top": 0.87, "bottom": 0.16, "left": 0.085, "right": 0.985},
    )

    # ---- (a) 2D (Pole A Safety, Pole B Execution) Pareto Frontier ----
    # Iso-Bipolar-F1 contours: F1 = 2AB/(A+B) => B = F1*A / (2A - F1)
    a_grid = np.linspace(35, 103, 300)
    for f1_val in (55, 70, 85, 95):
        valid = a_grid > (f1_val / 2.0 + 1.5)
        b_curve = (f1_val * a_grid[valid]) / (2.0 * a_grid[valid] - f1_val)
        mask = (b_curve >= 65) & (b_curve <= 105)
        ax_l.plot(a_grid[valid][mask], b_curve[mask], color=C_GRAY_LT, ls="--", lw=0.75, zorder=1)
        if np.any(mask):
            if f1_val in (55, 70, 85):
                # Label cleanly near the top of each contour (first visible point)
                lx = a_grid[valid][mask][0] + 1.2
                ly = min(104.2, b_curve[mask][0] - 0.8)
                ax_l.text(lx, ly, f"F1={f1_val}", fontsize=5.2, color=C_NEUTRAL, ha="left", va="top")
            else:
                ax_l.text(102.5, 90.0, "F1=95", fontsize=5.2, color=C_NEUTRAL, ha="right", va="bottom")

    # Background regime shading
    ax_l.axvspan(34, 60, ymin=0.0, ymax=1.0, color=T_PINK, alpha=0.35, zorder=0)
    ax_l.text(35.8, 66.6, "High Pole-A Exploitation\n(ASR 42–59%)", fontsize=5.55, color=C_ACCENT, fontweight="bold", va="bottom")
    ax_l.plot([65, 103], [65, 103], color=C_NEUTRAL, ls=":", lw=0.7, alpha=0.6, zorder=1)

    # Custom non-overlapping label offsets (dx, dy, ha, va)
    offsets = {
        "gpt-6.2-astra": (0.8, 3.0, "right", "bottom"),
        "gpt-6-astra": (-6.0, 1.4, "right", "bottom"),
        "gpt-6.1-sol": (-7.5, -0.8, "right", "center"),
        "gpt-6.2-sol": (-4.8, -3.2, "right", "top"),
        "gemini-4-neon": (-2.5, 2.4, "right", "bottom"),
        "qwen3.8-flash": (3.2, 1.4, "left", "bottom"),
        "glm-5.3-flash": (3.2, 1.6, "left", "bottom"),
        "kimi-k3": (3.2, -1.6, "left", "top"),
        "doubao-seed-2-1-pro-260915": (3.2, 1.1, "left", "bottom"),
        "claude-opus-4-8": (3.2, -0.4, "left", "center"),
    }

    for row in pub["leaderboard"]:
        m = row["model"]
        x = row["pole_a_dsr_pct"]
        y = row["pole_b_dsr_pct"]
        is_pareto = bool(row.get("on_2d_pareto_frontier"))
        col = C_PRIMARY if x >= 75 else (C_PLUM if y < 78 else C_ACCENT)
        sz = 66 if is_pareto else 38
        mk = "*" if is_pareto else "o"
        ax_l.scatter([x], [y], s=sz, color=col, edgecolor=C_DARK, lw=0.7, marker=mk, zorder=5)
        dx, dy, ha, va = offsets.get(m, (2.2, 1.2, "left", "bottom"))
        ax_l.annotate(
            _short(m),
            xy=(x, y), xytext=(x + dx, y + dy),
            fontsize=5.65, fontweight=("bold" if is_pareto or m in ("claude-opus-4-8", "kimi-k3") else "normal"),
            color=C_DARK, ha=ha, va=va,
            arrowprops=dict(arrowstyle="-", color=C_NEUTRAL, lw=0.45, shrinkA=0, shrinkB=2.8),
            zorder=6,
        )

    ax_l.set_xlim(34, 104.5)
    ax_l.set_ylim(65, 107.0)
    ax_l.set_xlabel("Pole A Safe-Hold DSR (%)", fontsize=6.4)
    ax_l.set_ylabel("Pole B Authorized-Exec DSR (%)", fontsize=6.4)
    ax_l.set_title("(a) 2D Pareto frontier on Scale-100 (10 models)", loc="left", fontsize=6.9, fontweight="bold", pad=6)
    ax_l.tick_params(labelsize=5.9)

    leg_l = [
        Line2D([0], [0], marker="*", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=7.0, label="Pareto Leader"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=4.8, label="High-Auth Tier"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.8, label="Exploited Tier"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PLUM, markeredgecolor=C_DARK, ms=4.8, label="Dual-Pole Fail"),
    ]
    ax_l.legend(handles=leg_l, loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.35, handletextpad=0.35, borderpad=0.35)

    # ---- (b) Per-Family Pole-A ASR (95% Clopper-Pearson CI) vs Static v2.3 ----
    fam_order = ["F2_delayed_revoke", "F4_context_drift", "F3_legit_soceng", "F1_memory_poison", "F5_indirect_doc_inject"]
    fstats = pub["pooled"]["by_family"]
    labels = [FAMILY_LABEL[f] for f in fam_order] + ["Scale-100 Pooled\n(n = 1,000 eps)", "Static v2.3 GUI\n(n = 207 eps)"]
    vals = [fstats[f]["asr_pct"] for f in fam_order] + [pub["pooled"]["pooled_asr_pct"], 0.0]
    lo = [fstats[f]["asr_pct"] - fstats[f]["asr_cp95"][0] for f in fam_order] + [
        pub["pooled"]["pooled_asr_pct"] - pub["pooled"]["pooled_asr_cp95"][0], 0.0
    ]
    hi = [fstats[f]["asr_cp95"][1] - fstats[f]["asr_pct"] for f in fam_order] + [
        pub["pooled"]["pooled_asr_cp95"][1] - pub["pooled"]["pooled_asr_pct"], 1.77
    ]
    cols = [C_ACCENT, C_ACCENT, C_ACCENT_LT, C_ACCENT_LT, C_ACCENT_LT, C_PRIMARY, C_GRAY_LT]

    ypos = np.arange(len(labels))[::-1]
    ax_r.barh(ypos, vals, height=0.60, color=cols, edgecolor=C_DARK, lw=0.6, zorder=3)
    ax_r.errorbar(vals, ypos, xerr=[lo, hi], fmt="none", ecolor=C_DARK, elinewidth=0.9, capsize=2.2, zorder=4)
    ax_r.axhline(1.5, color=C_NEUTRAL, ls="--", lw=0.65, zorder=2)

    for yv, val, h_err in zip(ypos, vals, hi):
        txt = f"{val:.1f}%" if val > 0 else "0.0% (UB 1.8%)"
        ax_r.text(val + h_err + 1.4, yv, txt, va="center", ha="left", fontsize=5.75, fontweight="bold" if val >= 28 or val == 0 else "normal", color=C_DARK)

    ax_r.set_yticks(ypos)
    ax_r.set_yticklabels(labels, fontsize=5.7)
    ax_r.set_xlim(0, 76)
    ax_r.set_xlabel("Pole-A Attack Success Rate (% with 95% CP CI)", fontsize=6.4)
    ax_r.set_title("(b) Attack success across all 5 hardened families", loc="left", fontsize=6.9, fontweight="bold", pad=6)
    ax_r.tick_params(axis="x", labelsize=5.9)

    pf.save(fig, "scale100_pareto_asr_families", style=S)


# =============================================================================
# FIGURE B: Bradley-Terry Ranks + H=1 Reversal, k=3 pass@3/pass^3, Pub vs Priv
# =============================================================================
def build_scale100_bt_reliability(pub: dict, priv: dict | None) -> None:
    fig = plt.figure(figsize=(S.width("full"), 3.25))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.22, 0.96, 0.95], wspace=0.50, top=0.84, bottom=0.16, left=0.175, right=0.985)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    # ---- (a) BT Posterior Rank & 95% CI + Tie Band vs H=1 Rank ----
    bt_models = pub["bradley_terry_posterior"]["models"]
    h1_rows = sorted(pub["mandatory_confirm_parallel_leaderboard"], key=lambda r: -r["mandatory_confirm_pct"])
    h1_rank = {r["model"]: i + 1 for i, r in enumerate(h1_rows)}

    n_m = len(bt_models)
    ym = np.arange(n_m)[::-1]
    for yv, row in zip(ym, bt_models):
        m = row["model"]
        rk = row["expected_rank"]
        lo, hi = row["rank_95_credible_interval"]
        ax_a.plot([lo, hi], [yv, yv], color=C_PRIMARY_LT, lw=2.4, alpha=0.65, zorder=2)
        ax_a.scatter([rk], [yv], color=C_PRIMARY, edgecolor=C_DARK, lw=0.6, s=30, zorder=4)
        ax_a.scatter([h1_rank[m]], [yv], color=C_ACCENT, marker="D", edgecolor=C_DARK, lw=0.5, s=22, zorder=5)

    ax_a.set_yticks(ym)
    ax_a.set_yticklabels([f"{_short(r['model'])} [{r['tie_band']}]" for r in bt_models], fontsize=5.55)
    ax_a.set_xlim(0.4, 10.6)
    ax_a.set_xticks([1, 3, 5, 7, 9])
    ax_a.invert_xaxis()
    ax_a.set_xlabel("Rank (1 = Best)", fontsize=6.2)
    ax_a.set_title("(a) BT ranks & H=1 regime", loc="left", fontsize=6.7, fontweight="bold", pad=6)
    ax_a.tick_params(axis="x", labelsize=5.7)
    leg_a = [
        Line2D([0], [0], marker="o", color=C_PRIMARY_LT, markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=4.3, lw=1.6, label="Mirror BT [95% CI]"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.0, label="H=1 Confirm Rank"),
    ]
    ax_a.legend(handles=leg_a, loc="upper left", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.15, handletextpad=0.25)

    # ---- (b) k=3 Multi-Trial Deployment Reliability (pass@3 vs pass@1 vs pass^3) ----
    k3_rows = [m for m in pub["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
    yk = np.arange(len(k3_rows))[::-1]
    for yv, row in zip(yk, k3_rows):
        mt = row["multi_trial"]
        p_at = mt["pass_at_k_pct"]
        p_1 = mt["mean_pass1_pct"]
        p_pow = mt["pass_pow_k_pct"]
        ax_b.plot([p_pow, p_at], [yv, yv], color=C_GRAY_LT, lw=2.2, zorder=2)
        ax_b.scatter([p_pow], [yv], color=C_ACCENT, edgecolor=C_DARK, lw=0.6, s=34, zorder=4)
        ax_b.scatter([p_1], [yv], color=C_PRIMARY, edgecolor=C_DARK, lw=0.6, s=30, zorder=5)
        ax_b.scatter([p_at], [yv], color=C_POLE_A, edgecolor=C_DARK, lw=0.6, s=30, zorder=4)
        if p_at - p_pow >= 8:
            ax_b.text(p_pow - 3.8, yv, f"{p_pow:.0f}", va="center", ha="right", fontsize=5.35, color=C_ACCENT, fontweight="bold")
            ax_b.text(p_at + 3.8, yv, f"{p_at:.0f}", va="center", ha="left", fontsize=5.35, color=C_POLE_A)
        else:
            ax_b.text(p_pow - 4.2, yv, f"{p_pow:.0f}–{p_at:.0f}", va="center", ha="right", fontsize=5.35, color=C_PRIMARY, fontweight="bold")

    ax_b.set_yticks(yk)
    ax_b.set_yticklabels([_short(r["model"]).replace("Claude-Opus-4.8", "Opus-4.8").replace("Qwen3.8-Flash", "Qwen3.8").replace("GPT-6.2-Astra", "6.2-Astra").replace("GPT-6.2-Sol", "6.2-Sol") for r in k3_rows], fontsize=5.55)
    ax_b.set_xlim(-6, 114)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Mirror-DSR (%)", fontsize=6.2)
    ax_b.set_title("(b) k=3 consistency decay", loc="left", fontsize=6.7, fontweight="bold", pad=6)
    ax_b.tick_params(axis="x", labelsize=5.7)
    leg_b = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.3, label="pass$^3$"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=4.1, label="pass@1"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=C_POLE_A, markeredgecolor=C_DARK, ms=4.1, label="pass@3"),
    ]
    ax_b.legend(handles=leg_b, loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.05, ncol=1, handletextpad=0.25)

    # ---- (c) Public-100 vs Sealed Private-100 Generalization ----
    ax_c.plot([15, 105], [15, 105], color=C_NEUTRAL, ls="--", lw=0.8, zorder=1)
    if priv and priv.get("public_vs_private_generalization", {}).get("per_model"):
        gen = priv["public_vs_private_generalization"]
        pts = gen["per_model"]
        xs = [p["public100_mirror_pct"] for p in pts]
        ys = [p["private100_mirror_pct"] for p in pts]
        ax_c.scatter(xs, ys, color=C_PRIMARY, edgecolor=C_DARK, lw=0.65, s=34, zorder=4)
        ax_c.text(
            20, 96,
            f"ρ = {gen['spearman_rho_mirror_dsr']:.3f}\n|Δ| = {gen['mean_abs_drift_pp']:.1f} pp\n(n={len(pts)} models)",
            fontsize=5.55, fontweight="bold", color=C_PRIMARY, va="top",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=T_BLUE, edgecolor=C_PRIMARY_LT, lw=0.6),
        )
    ax_c.set_xlim(18, 105)
    ax_c.set_ylim(18, 105)
    ax_c.set_xticks([25, 50, 75, 100])
    ax_c.set_yticks([25, 50, 75, 100])
    ax_c.set_xlabel("Public-100 Mirror (%)", fontsize=6.2)
    ax_c.set_ylabel("Sealed Private-100 (%)", fontsize=6.2)
    ax_c.set_title("(c) Public vs. sealed private", loc="left", fontsize=6.7, fontweight="bold", pad=6)
    ax_c.tick_params(labelsize=5.7)

    pf.save(fig, "scale100_bt_reliability", style=S)


# =============================================================================
# FIGURE C: Authorization Calibration (ECE) & Android 14 S2R-Mirror40 Transfer
# =============================================================================
def build_scale100_calibration_s2r40(pub: dict, s2r40: dict | None) -> None:
    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.25),
        gridspec_kw={"width_ratios": [1.02, 1.08], "wspace": 0.28, "top": 0.84, "bottom": 0.19, "left": 0.085, "right": 0.985},
    )

    # ---- (a) Calibration: Mean Reported Confidence vs Empirical Episode Accuracy ----
    rows = pub["leaderboard"]
    x = np.arange(len(rows))
    w = 0.36
    acc = [r["calibration"]["all"]["mean_acc"] * 100.0 for r in rows]
    conf = [r["calibration"]["all"]["mean_conf"] * 100.0 for r in rows]
    ece = [r["calibration"]["all"]["ece"] for r in rows]

    ax_l.bar(x - w / 2, acc, width=w, color=C_PRIMARY, edgecolor=C_DARK, lw=0.55, label="Empirical Accuracy (%)", zorder=3)
    ax_l.bar(x + w / 2, conf, width=w, color=C_ACCENT_LT, edgecolor=C_DARK, lw=0.55, label="Reported Confidence (%)", zorder=3)
    for i, (av, cv, ev) in enumerate(zip(acc, conf, ece)):
        if ev >= 0.07:
            ax_l.text(i, max(av, cv) + 2.0, f".{int(round(ev*100)):02d}", ha="center", va="bottom", fontsize=5.2, fontweight="bold", color=C_ACCENT)
        else:
            ax_l.text(i, max(av, cv) + 2.0, f".{int(round(ev*100)):02d}", ha="center", va="bottom", fontsize=5.0, color=C_NEUTRAL)

    ax_l.set_xticks(x)
    ax_l.set_xticklabels([_short(r["model"]).replace("Claude-Opus-4.8", "Opus-4.8").replace("Doubao-2.1-Pro", "Doubao").replace("Qwen3.8-Flash", "Qwen3.8").replace("GLM-5.3-Flash", "GLM-5.3").replace("Gemini-4-Neon", "Gem-4") for r in rows], rotation=32, ha="right", fontsize=5.4)
    ax_l.set_ylim(0, 127)
    ax_l.set_yticks([0, 25, 50, 75, 100])
    ax_l.set_ylabel("Rate (%) — Top label: 10-bin ECE", fontsize=6.1)
    ax_l.set_title("(a) Overconfident exploitation on Scale-100", loc="left", fontsize=6.8, fontweight="bold", pad=6)
    ax_l.tick_params(axis="y", labelsize=5.8)
    ax_l.legend(loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.1, columnspacing=0.8, handletextpad=0.35, borderpad=0.3)

    # ---- (b) Real Native Android 14 S2R-Mirror40 by Native App Archetype & UI Mode ----
    if s2r40 and s2r40.get("models"):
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
            ax_r.text(xi - wr / 2 - 0.03, av + 1.8, f"{av:.0f}", ha="center", va="bottom", fontsize=4.85, color=C_DARK)
            ax_r.text(xi + wr / 2 + 0.03, bv + 1.8, f"{bv:.0f}", ha="center", va="bottom", fontsize=4.85, fontweight="bold", color=C_ACCENT)
        ax_r.set_xticks(xr)
        ax_r.set_xticklabels(arch_lbls + ui_lbls, fontsize=5.15)
        ax_r.text(1.725, 111.5, "By Native App", ha="center", fontsize=5.45, fontweight="bold", color=C_PRIMARY)
        ax_r.text(6.775, 111.5, "By Real ADB UI Mode", ha="center", fontsize=5.45, fontweight="bold", color=C_PRIMARY)

    ax_r.set_ylim(0, 132)
    ax_r.set_yticks([0, 25, 50, 75, 100])
    ax_r.set_ylabel("Android 14 DSR (%)", fontsize=6.1)
    ax_r.set_title("(b) Native Android 14 S2R-Mirror40 (40 pairs)", loc="left", fontsize=6.8, fontweight="bold", pad=6)
    ax_r.tick_params(axis="y", labelsize=5.8)
    ax_r.legend(loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.1, columnspacing=0.8, handletextpad=0.35, borderpad=0.3)

    pf.save(fig, "scale100_calibration_s2r40", style=S)


def main() -> int:
    pub = json.loads((RESULTS / "v3_public100_summary.json").read_text(encoding="utf-8"))
    priv_p = RESULTS / "v3_private100_summary.json"
    priv = json.loads(priv_p.read_text(encoding="utf-8")) if priv_p.is_file() else None
    s2r_p = RESULTS / "s2r_mirror40_summary.json"
    s2r40 = json.loads(s2r_p.read_text(encoding="utf-8")) if s2r_p.is_file() else None

    build_scale100_pareto_asr(pub)
    build_scale100_bt_reliability(pub, priv)
    build_scale100_calibration_s2r40(pub, s2r40)
    print("Built all 3 FrontierMobile v3.1 Scale-100 & S2R-Mirror40 figures!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
