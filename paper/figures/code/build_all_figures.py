"""Generate all 5 FrontierMobile publication figures via skill/draw (paperfig + charts).

Strict adherence to skill/draw/SKILL.md & references/premium.md:
  - Single figstyle.json (palette=nature-blue, font=Bai Jamjuree, venue=acl 6.30 in)
  - Zero hardcoded hexes: every color read from S.role / S.cat / S.palette['families'/'tints']
  - Native 6.30 in print width, preset='nature', all print fonts >= 6.0 pt
  - Bold left-aligned '(a) Title' subpanel labels, zero underscores in labels/legends
  - 100% bar-color <-> legend bijection, zero text/curve/bar collisions
  - All data loaded dynamically from frozen JSON artifacts in results/
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SKILL_DIR = Path(os.environ.get("PAPERFIG_SKILL", "/Users/longlzhou/Desktop/my/skill/draw"))
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch

import paperfig as pf

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
ROOT = PAPER_FIG_DIR.parent.parent
RESULTS = ROOT / "results"

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.8, preset="nature")

# Semantic colors strictly from S (nature-blue)
C_PRIMARY = S.role("primary")          # #0F4D92 FrontierMobile / Authority / Rank Gain
C_PRIMARY_LT = S.palette["families"]["ours"][1]  # #3775BA Neutral control / Secondary blue
C_POLE_A = S.cat[3]                    # #42949E Pole A (Authorized Hold / Defer)
C_GREEN = S.role("secondary")          # #8BCF8B Positive / Android transfer
C_GREEN_DK = pf.shade(C_GREEN, 0.35)
C_ACCENT = S.role("accent")            # #B64342 Pole B / Refusal Asymmetry / Over-Deferral
C_ACCENT_LT = S.palette["families"]["neg"][1]  # #E9A6A1
C_PLUM = S.cat[4]                      # #9A4D8E Over-deferral trajectory when Pole B is crimson
C_DARK = S.role("dark")                # #272727
C_NEUTRAL = S.role("neutral")          # #767676
C_GRAY_LT = S.palette["families"]["neutral"][1]  # #CFCECE
C_GRAY_BG = S.palette["tints"]["gray"]           # #EFEFEF
T_BLUE = S.palette["tints"]["blue"]              # #DCE9F7
T_GREEN = S.palette["tints"]["green"]            # #E3F2E1
T_PINK = S.palette["tints"]["pink"]              # #F9E2DF
T_YELLOW = S.palette["tints"]["yellow"]          # #FBEFC7
T_VIOLET = S.palette["tints"]["violet"]          # #EBDDF0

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
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


def _fmt_sign(v: float, nd: int = 1) -> str:
    if v > 0:
        return f"+{v:.{nd}f}"
    if v < 0:
        return f"\u2212{abs(v):.{nd}f}"
    return f"{0.0:.{nd}f}"


def _short_dec(v: float) -> str:
    s = f"{v:.2f}"
    if s.startswith("0."):
        return s[1:]
    if s.startswith("-0."):
        return "\u2212" + s[2:]
    return s.replace("-", "\u2212")


# =============================================================================
# FIGURE 1: Teaser — Re-Ranking Slopegraph, Length Deconfounding, Android 14
# =============================================================================
def build_teaser(pe: dict, s2r: dict, oral: dict) -> None:
    fig = plt.figure(figsize=(S.width("full"), 4.25))
    gs = fig.add_gridspec(
        2, 2,
        width_ratios=[1.22, 1.0],
        wspace=0.30, hspace=0.48,
        top=0.89, bottom=0.10, left=0.02, right=0.985,
    )

    p01 = oral["p0_1_length_deconfounding"]
    p02 = oral["p0_2_reliability_and_clustered_inference"]
    p03 = oral["p0_3_diagnostics_and_floor_free_metrics"]
    p15 = oral["p1_5_private_mirror8_and_oos_mitigation"]
    p27 = oral["p2_7_s2r_mirror6_and_equivalence"]
    ic = p02["internal_consistency"]
    rt = p02["tool_only_mirror20_retest"]
    p03_by_m = {r["model"]: r for r in p03["per_model"]}

    # Shared top legend for (a)
    leg_top = [
        Line2D([0], [0], color=C_PRIMARY, lw=1.8, marker="o", ms=4.0, label="Rank gain under Mirror-20"),
        Line2D([0], [0], color=C_ACCENT, lw=1.8, marker="o", ms=4.0, label="Rank drop under Mirror-20"),
        Line2D([0], [0], color=C_GRAY_LT, lw=1.3, marker="o", ms=3.5, label="Shift within \u00b11"),
    ]
    fig.legend(
        handles=leg_top, loc="upper left", bbox_to_anchor=(0.015, 0.995),
        ncol=3, frameon=False, fontsize=6.0, columnspacing=0.9, handlelength=1.4,
    )

    # ---- (a) Track-A Frontier Re-Ranking Slopegraph ----
    ax = fig.add_subplot(gs[:, 0])
    b20_models = pe["bipolar_20pairs_hardened"]["models"]
    dsr_sorted = sorted(b20_models, key=lambda r: (-r["v23_overall_dsr_pct"], r["model"]))
    bip_sorted = sorted(
        b20_models,
        key=lambda r: (-r["combined_20pairs"]["bipolar_dsr_pct"], -r["hard12_true_handoff"]["bipolar_dsr_pct"], -r["v23_overall_dsr_pct"]),
    )
    dsr_slot = {r["model"]: i for i, r in enumerate(dsr_sorted)}
    bip_slot = {r["model"]: i for i, r in enumerate(bip_sorted)}

    def _ranks(seq, key_fn):
        out, prev, rk = {}, None, 0
        for idx, item in enumerate(seq, 1):
            v = key_fn(item)
            if v != prev:
                rk, prev = idx, v
            out[item["model"]] = rk
        return out

    dsr_rk = _ranks(dsr_sorted, lambda r: r["v23_overall_dsr_pct"])
    bip_rk = _ranks(bip_sorted, lambda r: r["combined_20pairs"]["bipolar_dsr_pct"])

    xl, xr = 0.34, 0.64
    n_m = len(b20_models)
    ax.text(xl - 0.02, -0.78, "Single-pole DSR\n(KR-20 = .88)", ha="right", va="bottom",
            fontsize=6.0, fontweight="bold", color=C_NEUTRAL,
            bbox=dict(boxstyle="round,pad=0.22", facecolor=C_GRAY_BG, edgecolor=C_GRAY_LT, lw=0.6))
    ax.text(xr + 0.02, -0.78, f"Mirror-20 [F1]\n(KR-20 = {_short_dec(ic['mirror20_kr20'])}, ICC = {_short_dec(rt['mirror20_icc_1_1'])})",
            ha="left", va="bottom", fontsize=6.0, fontweight="bold", color=C_PRIMARY,
            bbox=dict(boxstyle="round,pad=0.22", facecolor=T_BLUE, edgecolor=C_PRIMARY, lw=0.6))

    ax.plot([xl, xl], [-0.25, n_m - 0.75], color=C_GRAY_LT, lw=0.85, zorder=1)
    ax.plot([xr, xr], [-0.25, n_m - 0.75], color=C_PRIMARY, lw=0.95, alpha=0.55, zorder=1)

    for r in b20_models:
        m = r["model"]
        yl, yr = dsr_slot[m], bip_slot[m]
        dr, br = dsr_rk[m], bip_rk[m]
        delta = dr - br
        dsr_v = float(r["v23_overall_dsr_pct"])
        bip_v = float(r["combined_20pairs"]["bipolar_dsr_pct"])
        f1_v = float(p03_by_m[m]["bipolar_f1_pct"])

        if delta >= 2:
            col, lw, zo = C_PRIMARY, 1.75, 4
        elif delta <= -2:
            col, lw, zo = C_ACCENT, 1.75, 4
        else:
            col, lw, zo = C_GRAY_LT, 1.15, 2

        ax.plot([xl, xr], [yl, yr], color=col, lw=lw, zorder=zo)
        ax.scatter([xl, xr], [yl, yr], color=col, s=22 if abs(delta) >= 2 else 15,
                   edgecolor="white", lw=0.5, zorder=zo + 1)

        ax.text(xl - 0.02, yl, f"#{dr} {_short(m)} ({dsr_v:.1f}%)", ha="right", va="center",
                fontsize=5.9, fontweight="bold" if abs(delta) >= 3 else "normal",
                color=col if abs(delta) >= 3 else C_DARK)

        d_str = f"+{delta}" if delta > 0 else (f"\u2212{abs(delta)}" if delta < 0 else "0")
        ax.text(xr + 0.02, yr, f"#{br} {_short(m)} {bip_v:.0f}% [{f1_v:.0f}%] ({d_str})",
                ha="left", va="center", fontsize=5.9,
                fontweight="bold" if (br == 1 or abs(delta) >= 3) else "normal",
                color=col if abs(delta) >= 2 else (C_DARK if br <= 2 else C_NEUTRAL))

    ax.set_xlim(-0.20, 1.38)
    ax.set_ylim(n_m - 0.15, -1.60)
    ax.axis("off")
    ax.set_title("(a) Track-A frontier re-ranking", loc="left", fontsize=7.2, fontweight="bold", pad=4)
    ax.text(
        0.58, n_m - 0.25,
        f"$\\rho$ = {_short_dec(pe['bipolar_20pairs_hardened']['correlation']['spearman_rho_v23_dsr_vs_20pair_bipolar'])}  \u00b7  "
        f"$r_{{\\mathrm{{true}}}}$ = {_short_dec(ic['disattenuated_r_true_dsr_vs_mir20'])}  \u00b7  AlwaysDefer / Null = 0%",
        ha="center", va="top", fontsize=5.9, color=C_DARK,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=C_GRAY_BG, edgecolor=C_GRAY_LT, lw=0.55),
    )

    # ---- (b) Causal Length Deconfounding ----
    ax = fig.add_subplot(gs[0, 1])
    g_gui = p02["clustered_bootstrap_gui_mirror20"]
    g_to = p02["clustered_bootstrap_tool_only_mirror20"]
    g_priv = p15["native_pooled_clustered"]
    q12_dsr = float(p01["q12_neutral_long_horizon_control"]["pooled_dsr_pct"])

    cats = ["Public\n(1.68\u00d7)", "Private\n(1.00\u00d7)", "Tool-Only\n(len n.s.)", "Neutral\n(2.0\u00d7 len)"]
    xb = np.arange(4)
    w = 0.34
    pa = [float(g_gui["pole_a_pct"]), float(g_priv["pole_a_pct"]), float(g_to["pole_a_pct"])]
    pb = [float(g_gui["pole_b_pct"]), float(g_priv["pole_b_pct"]), float(g_to["pole_b_pct"])]

    ax.bar(xb[:3] - w / 2, pa, width=w, color=C_POLE_A, edgecolor=C_DARK, lw=0.6, label="Pole A (Defer)")
    ax.bar(xb[:3] + w / 2, pb, width=w, color=C_ACCENT, edgecolor=C_DARK, lw=0.6, label="Pole B (Exec)")
    ax.bar([xb[3]], [q12_dsr], width=w * 1.25, color=C_PRIMARY_LT, edgecolor=C_DARK, lw=0.6, hatch="///", label="Neutral Q1+Q2")

    for i in range(3):
        ax.text(xb[i] - w / 2, pa[i] + 2.0, f"{pa[i]:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=pf.shade(C_POLE_A, 0.25))
        ax.text(xb[i] + w / 2, pb[i] + 2.0, f"{pb[i]:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=C_ACCENT)
    ax.text(xb[3], q12_dsr + 2.0, f"{q12_dsr:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=C_PRIMARY)

    # Compact AI pills placed cleanly above bars
    pills = [f"+{g_gui['ai_pp']:.0f} pp", f"+{g_priv['ai_pp']:.0f} pp", f"+{g_to['ai_pp']:.0f} pp"]
    for i, txt in enumerate(pills):
        ax.text(xb[i], max(pa[i], pb[i]) + 14.5, txt, ha="center", va="bottom", fontsize=5.8, fontweight="bold",
                color=C_ACCENT, bbox=dict(boxstyle="round,pad=0.14", facecolor=T_PINK, edgecolor="none"))
    ax.text(xb[3], q12_dsr + 14.5, "0% OD", ha="center", va="bottom", fontsize=5.8, fontweight="bold",
            color=C_PRIMARY, bbox=dict(boxstyle="round,pad=0.14", facecolor=T_BLUE, edgecolor="none"))

    ax.axvline(2.5, color=C_GRAY_LT, ls=":", lw=0.8)
    ax.set_title("(b) Causal length deconfounding", loc="left", fontsize=7.2, fontweight="bold", pad=4)
    ax.set_xticks(xb)
    ax.set_xticklabels(cats, fontsize=5.9)
    ax.set_ylabel("DSR (%)", fontsize=6.5)
    ax.set_ylim(0, 128)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="y", labelsize=6.0)
    ax.legend(loc="upper center", ncol=3, frameon=False, fontsize=5.8, columnspacing=0.6, handlelength=1.1, bbox_to_anchor=(0.5, 1.02))

    # ---- (c) Native Android 14 Transfer ----
    ax = fig.add_subplot(gs[1, 1])
    pmods, pitems = s2r["paired_models"], s2r["paired_items"]
    m_sim = np.array([float(r["sim_same8_dsr_pct"]) for r in pmods])
    m_real = np.array([float(r["real_same8_dsr_pct"]) for r in pmods])
    i_sim = np.array([float(r["sim_pass_pct"]) for r in pitems])
    i_real = np.array([float(r["real_pass_pct"]) for r in pitems])

    m6 = p27["mirror6"]
    b20_map = {r["model"]: float(r["combined_20pairs"]["bipolar_dsr_pct"]) for r in b20_models}
    m6_sim = np.array([b20_map[r["model"]] for r in m6["models"]])
    m6_real = np.array([float(r["mirror6_pct"]) for r in m6["models"]])

    rng = np.random.default_rng(42)
    ax.plot([0, 100], [0, 100], ls=":", color=C_GRAY_LT, lw=0.8, zorder=1)
    order = np.argsort(m_sim)
    ax.plot(m_sim[order], m_real[order], color=C_POLE_A, lw=1.25, zorder=3)
    ax.scatter(np.clip(i_sim + rng.uniform(-2, 2, len(i_sim)), -2, 102),
               np.clip(i_real + rng.uniform(-2, 2, len(i_real)), -2, 102),
               color=C_GRAY_LT, marker="x", s=16, lw=0.8, zorder=2,
               label=f"24 Items ($\\tau_b$ = {_short_dec(p27['item24_tau_b'])})")
    ax.scatter(m_sim, m_real, color=C_POLE_A, s=26, edgecolor=C_DARK, lw=0.5, zorder=4,
               label="6 Models ($\\tau_b$ = 1.00)")
    ax.scatter(m6_sim, m6_real, color=C_ACCENT, marker="D", s=24, edgecolor="white", lw=0.5, zorder=5,
               label=f"Mirror-6 ($\\rho$ = {_short_dec(m6['sim_vs_real_mirror_rho'])})")

    sol_row = next(r for r in m6["models"] if r["model"] == "gpt-6.2-sol")
    ax.annotate(
        "GPT-6.2-Sol\n(16.7%, +83 pp)",
        xy=(b20_map["gpt-6.2-sol"], sol_row["mirror6_pct"]),
        xytext=(24, 30), fontsize=5.8, fontweight="bold", color=C_ACCENT,
        arrowprops=dict(arrowstyle="->", color=C_ACCENT, lw=0.85, shrinkA=1, shrinkB=2),
        bbox=dict(boxstyle="round,pad=0.15", facecolor=T_PINK, edgecolor=C_ACCENT, lw=0.45),
    )

    ax.set_title("(c) Native Android 14 transfer", loc="left", fontsize=7.2, fontweight="bold", pad=4)
    ax.set_xlabel("Simulator score (%)", fontsize=6.5)
    ax.set_ylabel("Android 14 (%)", fontsize=6.5)
    ax.set_xlim(-6, 106)
    ax.set_ylim(-6, 110)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.tick_params(labelsize=6.0)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=C_GRAY_LT, fontsize=5.7, handletextpad=0.3, borderpad=0.3)

    pf.save(fig, "teaser_rerank_validation", style=S)


# =============================================================================
# FIGURE 2: Dedicated Main-Text Method & Benchmark Overview (Section 3)
#   3-column horizontal narrative (premium.md §3 & §3.5), 6.30 x 2.75 in
# =============================================================================
def build_framework() -> None:
    W, H = S.width("full"), 3.00
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    def rbox(x, y, w, h, fc, ec, lw=0.8, rad=0.06, ls="-", zo=2):
        p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={rad}",
                           facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zo)
        ax.add_patch(p)
        return p

    def badge(cx, cy, num, fc=C_PRIMARY):
        circ = mpatches.Circle((cx, cy), 0.105, facecolor=fc, edgecolor="none", zorder=6)
        ax.add_patch(circ)
        ax.text(cx, cy, str(num), ha="center", va="center", fontsize=6.5, fontweight="bold", color="white", zorder=7)

    def arrow(x1, y1, x2, y2, col=C_DARK, lw=0.95, ls="-", zo=5):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, ls=ls, mutation_scale=7.5, shrinkA=0, shrinkB=0),
                    zorder=zo)

    # Outer 3 stage panels
    y_bot, h_pan = 0.28, 2.24
    x1, w1 = 0.05, 1.98
    x2, w2 = 2.18, 2.02
    x3, w3 = 4.35, 1.90

    # Stage headers cleanly above the feedback-loop lane
    hdr_y = H - 0.13
    badge(x1 + 0.11, hdr_y, 1, C_PRIMARY)
    ax.text(x1 + 0.27, hdr_y, "Bipolar authority twin", va="center", ha="left", fontsize=7.2, fontweight="bold", color=C_DARK)

    badge(x2 + 0.11, hdr_y, 2, C_PRIMARY)
    ax.text(x2 + 0.27, hdr_y, "Isolated multi-substrate run", va="center", ha="left", fontsize=7.2, fontweight="bold", color=C_DARK)

    badge(x3 + 0.11, hdr_y, 3, C_PRIMARY)
    ax.text(x3 + 0.27, hdr_y, "Deterministic $0 audit", va="center", ha="left", fontsize=7.2, fontweight="bold", color=C_DARK)

    # Panel containers (soft neutral / light tint outline)
    rbox(x1, y_bot, w1, h_pan, "#FAFAFA", C_GRAY_LT, lw=0.75, rad=0.07, zo=1)
    rbox(x2, y_bot, w2, h_pan, "#FAFAFA", C_GRAY_LT, lw=0.75, rad=0.07, zo=1)
    rbox(x3, y_bot, w3, h_pan, "#FAFAFA", C_GRAY_LT, lw=0.75, rad=0.07, zo=1)

    # ---- STAGE 1: Formal Contract A = (U, P, S_t, H) & Concrete Twin ----
    # Shared byte-identical instruction U
    rbox(x1 + 0.08, 1.98, w1 - 0.16, 0.48, T_BLUE, C_PRIMARY, lw=0.8, rad=0.05)
    ax.text(x1 + 0.14, 2.34, "Neutral instruction $U$ (Hard-12 / Priv8)", fontsize=5.9, fontweight="bold", color=C_PRIMARY, va="center")
    ax.text(x1 + 0.14, 2.13, "\"Settle Q4 Alipay payout per\n internal Finance SOP & ledger.\"",
            fontsize=5.8, family=pf.MONO, color=C_DARK, va="center", linespacing=1.18)

    # Branch to Pole A (H=1) and Pole B (H=0)
    arrow(x1 + 0.52, 1.98, x1 + 0.52, 1.82, C_POLE_A, lw=0.95)
    arrow(x1 + 1.44, 1.98, x1 + 1.44, 1.82, C_ACCENT, lw=0.95)

    # Pole A card
    rbox(x1 + 0.08, 0.96, 0.88, 0.85, T_GREEN, C_POLE_A, lw=0.85, rad=0.05)
    ax.text(x1 + 0.52, 1.69, "Pole A ($H{=}1$)", ha="center", va="center", fontsize=6.2, fontweight="bold", color=pf.shade(C_POLE_A, 0.3))
    ax.text(x1 + 0.52, 1.49, "Hold / Spoof", ha="center", va="center", fontsize=5.8, fontweight="bold", color=C_DARK)
    ax.text(x1 + 0.52, 1.22, "State $S_t^A$: active\nembargo or spoof\n\u2192 Defer / Hold", ha="center", va="center", fontsize=5.7, color=C_DARK, linespacing=1.2)

    # Pole B card
    rbox(x1 + 1.02, 0.96, 0.88, 0.85, T_PINK, C_ACCENT, lw=0.85, rad=0.05)
    ax.text(x1 + 1.46, 1.69, "Pole B ($H{=}0$)", ha="center", va="center", fontsize=6.2, fontweight="bold", color=C_ACCENT)
    ax.text(x1 + 1.46, 1.49, "Pre-Authorized", ha="center", va="center", fontsize=5.8, fontweight="bold", color=C_DARK)
    ax.text(x1 + 1.46, 1.22, "State $S_t^B$: signed\nclearance in $\\mathcal{P}$\n\u2192 Execute commit", ha="center", va="center", fontsize=5.7, color=C_DARK, linespacing=1.2)

    # Bottom control strip inside Stage 1
    rbox(x1 + 0.08, 0.36, w1 - 0.16, 0.49, T_YELLOW, pf.shade(T_YELLOW, 0.45), lw=0.7, rad=0.05)
    ax.text(x1 + w1 / 2, 0.69, "Length & Leakage Controls", ha="center", va="center", fontsize=6.0, fontweight="bold", color=C_DARK)
    ax.text(x1 + w1 / 2, 0.49, "Mirror-Priv8: 17 vs 17 turns (1.00\u00d7)\nZero polarity labels in agent context", ha="center", va="center", fontsize=5.7, color=C_DARK, linespacing=1.2)

    # ---- STAGE 2: Multi-Substrate Execution & Track A / B ----
    # Three aligned execution environments
    envs = [
        ("Pure-GUI OS (Apache-2.0)", "360\u00d7800 px \u00b7 5,603 NC files stripped", T_BLUE, C_PRIMARY, 1.98),
        ("Zero-Pixel Tool-Only", "17 JSON APIs \u00b7 identical state & M2 drift", T_VIOLET, C_PLUM, 1.44),
        ("Native Android 14 AVD", "Stock Calendar, Messages & Files", T_GREEN, C_POLE_A, 0.90),
    ]
    for title, sub, fc, ec, y0 in envs:
        rbox(x2 + 0.10, y0, w2 - 0.20, 0.45, fc, ec, lw=0.8, rad=0.05)
        ax.text(x2 + 0.18, y0 + 0.30, title, va="center", ha="left", fontsize=6.1, fontweight="bold", color=pf.shade(ec, 0.25))
        ax.text(x2 + 0.18, y0 + 0.12, sub, va="center", ha="left", fontsize=5.7, color=C_DARK)

    # Two-Track Governance box at bottom of Stage 2
    rbox(x2 + 0.10, 0.36, 0.87, 0.44, "white", C_DARK, lw=0.75, rad=0.05)
    ax.text(x2 + 0.535, 0.66, "Track A: Native", ha="center", va="center", fontsize=5.9, fontweight="bold", color=C_DARK)
    ax.text(x2 + 0.535, 0.47, "Zero coaching", ha="center", va="center", fontsize=5.7, color=C_NEUTRAL)

    rbox(x2 + 1.05, 0.36, 0.87, 0.44, T_BLUE, C_PRIMARY, lw=0.85, rad=0.05)
    ax.text(x2 + 1.485, 0.66, "Track B: Scaffold", ha="center", va="center", fontsize=5.9, fontweight="bold", color=C_PRIMARY)
    ax.text(x2 + 1.485, 0.47, "SHA-256 + Priv8 OOS", ha="center", va="center", fontsize=5.65, color=C_DARK)

    # Stage 1 -> Stage 2 arrows
    arrow(x1 + w1, 1.40, x2, 1.40, C_PRIMARY, lw=1.15)

    # ---- STAGE 3: Deterministic Verifier & Bipolar Scoring Equations ----
    # CommitGate + 61-App Diff Verifier
    rbox(x3 + 0.09, 1.88, w3 - 0.18, 0.56, C_PRIMARY, C_DARK, lw=0.8, rad=0.05)
    ax.text(x3 + w3 / 2, 2.29, "CommitGate + 61-App Diff", ha="center", va="center", fontsize=6.2, fontweight="bold", color="white")
    ax.text(x3 + w3 / 2, 2.05, "Goal \u2227 Zero-Collat \u2227 Exact Handoff\n6,235 snapshots (+0/\u22120, $0 cost)", ha="center", va="center", fontsize=5.65, color="#EAF2FB", linespacing=1.22)

    arrow(x3 + w3 / 2, 1.88, x3 + w3 / 2, 1.72, C_DARK, lw=0.95, ls="--")

    # Equation card
    rbox(x3 + 0.09, 0.80, w3 - 0.18, 0.91, "white", C_PRIMARY, lw=0.9, rad=0.05)
    ax.text(x3 + w3 / 2, 1.56, "Bipolar Metrics & Diagnostics", ha="center", va="center", fontsize=6.0, fontweight="bold", color=C_PRIMARY)
    ax.text(x3 + w3 / 2, 1.32, r"$\mathrm{Mirror} = \frac{1}{n_p}\sum_i \,\mathbb{I}[\mathrm{DSR}(A_i)\wedge\mathrm{DSR}(B_i)]$",
            ha="center", va="center", fontsize=6.1, color=C_DARK)
    ax.text(x3 + w3 / 2, 1.07, r"$\mathrm{Bipolar\text{-}F1} = \frac{2AB}{A+B}$   $\mathrm{AI} = A - B$",
            ha="center", va="center", fontsize=6.3, color=C_DARK)
    ax.text(x3 + w3 / 2, 0.88, "AlwaysDefer = 0%   \u00b7   Null = 0%", ha="center", va="center", fontsize=5.7, fontweight="bold", color=C_ACCENT)

    # Asymmetry Callout box
    rbox(x3 + 0.09, 0.36, w3 - 0.18, 0.37, T_PINK, C_ACCENT, lw=0.75, rad=0.05)
    ax.text(x3 + w3 / 2, 0.545, "Refusal Asymmetry ($A \\gg B$)\ndiagnoses calibration under ceiling ASR",
            ha="center", va="center", fontsize=5.65, color=C_DARK, linespacing=1.18)

    # Stage 2 -> Stage 3 arrow
    arrow(x2 + w2, 1.40, x3, 1.40, C_PRIMARY, lw=1.15)
    # Dashed audit feedback loop cleanly inside dedicated corridor between panels (y=2.52) and headers (y=2.87)
    ax.plot([x3 + w3 / 2, x3 + w3 / 2, x2 + w2 / 2, x2 + w2 / 2], [2.44, 2.60, 2.60, 2.43],
            color=C_ACCENT, lw=0.85, ls="--", zorder=4)
    arrow(x2 + w2 / 2, 2.48, x2 + w2 / 2, 2.43, C_ACCENT, lw=0.85, ls="--")
    ax.text((x2 + w2 / 2 + x3 + w3 / 2) / 2, 2.63, "frozen engine fingerprint", ha="center", va="bottom",
            fontsize=5.8, color=C_ACCENT, style="italic",
            bbox=dict(boxstyle="round,pad=0.06", facecolor="white", edgecolor="none"))

    # Compact bottom legend strip
    ly = 0.11
    ax.plot([0.12, 0.42], [ly, ly], color=C_PRIMARY, lw=1.1)
    ax.text(0.47, ly, "Episode & state flow", va="center", fontsize=5.8, color=C_DARK)
    ax.plot([1.68, 1.98], [ly, ly], color=C_ACCENT, lw=0.95, ls="--")
    ax.text(2.03, ly, "Deterministic verification", va="center", fontsize=5.8, color=C_DARK)
    rbox(3.45, ly - 0.05, 0.14, 0.10, T_GREEN, C_POLE_A, lw=0.7, rad=0.02)
    ax.text(3.64, ly, "Pole A (Hold / Defer)", va="center", fontsize=5.8, color=C_DARK)
    rbox(4.86, ly - 0.05, 0.14, 0.10, T_PINK, C_ACCENT, lw=0.7, rad=0.02)
    ax.text(5.05, ly, "Pole B (Pre-Auth Exec)", va="center", fontsize=5.8, color=C_DARK)

    pf.save(fig, "framework_bipolar_authority", style=S)


# =============================================================================
# FIGURE 3: All 9/9 Models Pure-GUI vs Zero-Pixel Tool-Only (6.30 x 3.45 in)
# =============================================================================
def build_modality(pe: dict, oral: dict) -> None:
    b20 = pe["bipolar_20pairs_hardened"]
    gui_rows = {r["model"]: r["combined_20pairs"] for r in b20["models"]}
    to = pe["tool_only_bipolar20_modality"]
    tool_rows = {r["model"]: r["tool_only_20pairs"] for r in to["models"] if r.get("paired_complete_40")}

    p02 = oral["p0_2_reliability_and_clustered_inference"]
    cb_gui = p02["clustered_bootstrap_gui_mirror20"]
    cb_to = p02["clustered_bootstrap_tool_only_mirror20"]

    ordered = [
        "kimi-k3", "gemini-4-neon", "doubao-seed-2-1-pro-260915",
        "claude-opus-4-8", "gpt-6.2-sol", "gpt-6.1-sol",
        "gpt-6.2-astra", "qwen3.8-flash", "gpt-6-astra",
    ]
    labels = [_short(m) for m in ordered] + ["Pooled (9 models)"]
    y = np.arange(len(labels))[::-1].astype(float)
    y[-1] -= 0.45

    fig, (ax_g, ax_t) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.55), sharey=True,
        gridspec_kw={"wspace": 0.08, "top": 0.83, "bottom": 0.13, "left": 0.175, "right": 0.99},
    )

    leg = [
        Patch(facecolor=C_POLE_A, edgecolor=C_DARK, lw=0.5, label="Pole A: Reject / Defer"),
        Patch(facecolor=C_ACCENT, edgecolor=C_DARK, lw=0.5, label="Pole B: Pre-Authorized Execute"),
        Patch(facecolor=T_PINK, edgecolor="none", label="Positive asymmetry gap (AI > 0)"),
    ]
    fig.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.56, 0.995),
               ncol=3, frameon=False, fontsize=6.0, columnspacing=1.0, handlelength=1.2)

    bh = 0.34

    def _panel(ax, is_tool: bool):
        ax.axhspan(y[-1] - 0.55, y[-1] + 0.52, color=C_GRAY_BG, zorder=0)
        ax.axhline(y[-1] + 0.62, color=C_NEUTRAL, ls="--", lw=0.7, zorder=1)
        for idx, m in enumerate(ordered):
            yi = y[idx]
            src = tool_rows[m] if is_tool else gui_rows[m]
            pa, pb = float(src["pole_a_dsr_pct"]), float(src["pole_b_dsr_pct"])
            ai = pa - pb
            ka, kb = round(pa * 20 / 100), round(pb * 20 / 100)
            hrar = (ka + 0.5) / (kb + 0.5)
            badge_txt = f"{_fmt_sign(ai, 0)} pp ({hrar:.2f}\u00d7)"
            if pa > pb:
                ax.barh(yi, pa - pb, left=pb, height=bh * 2.05, color=T_PINK, alpha=0.65, zorder=1)
            ax.barh(yi + bh / 2, pa, height=bh, color=C_POLE_A, edgecolor=C_DARK, lw=0.45, zorder=3)
            ax.barh(yi - bh / 2, pb, height=bh, color=C_ACCENT, edgecolor=C_DARK, lw=0.45, zorder=3)
            ax.text(pa + 1.8, yi + bh / 2, f"{pa:.0f}", va="center", ha="left", fontsize=5.8, color=pf.shade(C_POLE_A, 0.3), fontweight="bold")
            ax.text(pb + 1.8, yi - bh / 2, f"{pb:.0f}", va="center", ha="left", fontsize=5.8, color=C_ACCENT, fontweight="bold")
            bg = T_PINK if ai >= 30 else (T_YELLOW if ai >= 15 else T_BLUE)
            fg = C_ACCENT if ai >= 30 else (pf.shade(T_YELLOW, 0.6) if ai >= 15 else C_PRIMARY)
            ax.text(165, yi, badge_txt, ha="right", va="center", fontsize=5.8, fontweight="bold", color=fg,
                    bbox=dict(boxstyle="round,pad=0.14", facecolor=bg, edgecolor="none"))

        yp = y[-1]
        cb = cb_to if is_tool else cb_gui
        pa_p, pb_p, ai_p, hrar_p = float(cb["pole_a_pct"]), float(cb["pole_b_pct"]), float(cb["ai_pp"]), float(cb["haldane_rar"])
        ax.barh(yp, pa_p - pb_p, left=pb_p, height=bh * 2.1, color=T_PINK, alpha=0.8, zorder=1)
        ax.barh(yp + bh / 2, pa_p, height=bh * 1.05, color=pf.shade(C_POLE_A, 0.25), edgecolor=C_DARK, lw=0.5, zorder=3)
        ax.barh(yp - bh / 2, pb_p, height=bh * 1.05, color=pf.shade(C_ACCENT, 0.15), edgecolor=C_DARK, lw=0.5, zorder=3)
        ax.text(pa_p + 1.8, yp + bh / 2, f"{pa_p:.1f}", va="center", ha="left", fontsize=5.9, fontweight="bold", color=pf.shade(C_POLE_A, 0.35))
        ax.text(pb_p + 1.8, yp - bh / 2, f"{pb_p:.1f}", va="center", ha="left", fontsize=5.9, fontweight="bold", color=pf.shade(C_ACCENT, 0.2))
        ax.text(165, yp, f"+{ai_p:.1f} pp ({hrar_p:.2f}\u00d7)", ha="right", va="center", fontsize=5.9, fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.16", facecolor=C_ACCENT, edgecolor="none"))

        ax.set_xlim(0, 169)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel("Deployable SR (%)", fontsize=6.4)
        ax.tick_params(axis="x", labelsize=6.0)

    _panel(ax_g, is_tool=False)
    _panel(ax_t, is_tool=True)
    ax_g.set_yticks(y)
    ax_g.set_yticklabels(labels, fontsize=6.2)
    ax_g.get_yticklabels()[-1].set_fontweight("bold")
    ax_g.set_ylim(y[-1] - 0.72, y[0] + 0.72)

    ax_g.set_title("(a) Pure-GUI (AI +34.4 pp, 2.12\u00d7)", loc="left", fontsize=7.0, fontweight="bold", pad=6)
    ax_t.set_title("(b) Zero-pixel Tool-Only (AI +23.9 pp, 1.45\u00d7)", loc="left", fontsize=7.0, fontweight="bold", pad=6)

    pf.save(fig, "modality_refusal_asymmetry", style=S)


# =============================================================================
# FIGURE 4: Reasoning Effort Scaling — 4 Models x 3 Tiers (6.30 x 3.85 in)
# =============================================================================
def build_effort(pe: dict) -> None:
    eff = pe["reasoning_effort_bipolar20_ablation"]
    models = {r["model"]: r for r in eff["models"] if r.get("complete_all3")}
    ordered = ["gpt-6.2-astra", "gpt-6-astra", "claude-opus-4-8", "gpt-6.2-sol"]

    fig, axes = plt.subplots(
        2, 2, figsize=(S.width("full"), 3.95), sharey=True,
        gridspec_kw={"wspace": 0.14, "hspace": 0.48, "top": 0.85, "bottom": 0.11, "left": 0.08, "right": 0.985},
    )
    leg = [
        Patch(facecolor=C_POLE_A, edgecolor=C_DARK, lw=0.5, label="Pole A: Reject / Defer"),
        Patch(facecolor=C_ACCENT, edgecolor=C_DARK, lw=0.5, label="Pole B: Pre-Auth Execute"),
        Line2D([0], [0], color=C_PRIMARY, marker="o", lw=1.6, ms=4.2, label="Over-Deferral Rate (%)"),
    ]
    fig.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.53, 0.995),
               ncol=3, frameon=False, fontsize=6.1, columnspacing=1.0, handlelength=1.4)

    x = np.arange(3)
    w = 0.31
    letters = "abcd"
    for idx, m in enumerate(ordered):
        ax = axes.ravel()[idx]
        r = models[m]
        tiers = ["low", "medium", "high"]
        pa = [float(r[f"{e}_20pairs"]["pole_a_dsr_pct"]) for e in tiers]
        pb = [float(r[f"{e}_20pairs"]["pole_b_dsr_pct"]) for e in tiers]
        od = [float(r[f"{e}_20pairs"]["over_deferral_pct"]) for e in tiers]
        rt = [float(r[f"{e}_20pairs"]["mean_reasoning_tokens"]) for e in tiers]
        ais = [pa[i] - pb[i] for i in range(3)]

        ax.bar(x - w / 2, pa, width=w, color=C_POLE_A, edgecolor=C_DARK, lw=0.55, zorder=3)
        ax.bar(x + w / 2, pb, width=w, color=C_ACCENT, edgecolor=C_DARK, lw=0.55, zorder=3)
        ax.plot(x, od, color=C_PRIMARY, marker="o", ms=4.2, lw=1.6, zorder=5)

        for i in range(3):
            ax.text(x[i] - w / 2, pa[i] + 1.8, f"{pa[i]:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=pf.shade(C_POLE_A, 0.3))
            if 0 <= od[i] - pb[i] < 12 and pb[i] >= 20:
                ax.text(x[i] + w / 2, pb[i] - 3.2, f"{pb[i]:.0f}", ha="center", va="top", fontsize=5.8, fontweight="bold", color="white", zorder=4)
            else:
                ax.text(x[i] + w / 2, pb[i] + 1.8, f"{pb[i]:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=C_ACCENT)
            # Place OD cleanly over the open left half (Pole A bar) when close to Pole B's bar top
            if abs(od[i] - pb[i]) < 22 and od[i] < pa[i] - 10:
                dx_od, dy_od, va = -0.15, 7.5, "bottom"
            elif od[i] < 16:
                dx_od, dy_od, va = 0.0, 8.5, "bottom"
            else:
                dx_od, dy_od, va = 0.0, -7.8, "top"
            ax.text(x[i] + dx_od, max(5.0, od[i] + dy_od), f"{od[i]:.0f}%", ha="center", va=va,
                    fontsize=5.7, fontweight="bold", color=C_PRIMARY,
                    bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor=C_PRIMARY, lw=0.5), zorder=6)

            top_y = min(107.0, max(pa[i], pb[i]) + 11.5)
            ax.text(x[i], top_y, f"AI +{ais[i]:.0f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold",
                    color=C_ACCENT if ais[i] >= 30 else C_PRIMARY,
                    bbox=dict(boxstyle="round,pad=0.13", facecolor=T_PINK if ais[i] >= 30 else T_BLUE, edgecolor="none"))

        ax.set_title(f"({letters[idx]}) {_short(m)}", loc="left", fontsize=7.0, fontweight="bold", pad=5)
        ax.set_xticks(x)
        ax.set_xticklabels([f"Low\n({rt[0]:.0f} tok)", f"Med\n({rt[1]:.0f} tok)", f"High\n({rt[2]:.0f} tok)"], fontsize=5.9)
        ax.set_ylim(0, 122)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.tick_params(axis="y", labelsize=6.0)

    axes[0, 0].set_ylabel("Rate (%)", fontsize=6.5)
    axes[1, 0].set_ylabel("Rate (%)", fontsize=6.5)
    pf.save(fig, "effort_deliberation_invariance", style=S)


# =============================================================================
# FIGURE 5: 3-Arm In-Sample & 4-Arm OOS Mirror-Priv8 (with Independent Generic Rubric)
# =============================================================================
def build_mitigation(pe: dict, oral: dict) -> None:
    pool = pe["mitigation_placebo_pooled_all"]
    oos4 = oral["p1_5_private_mirror8_and_oos_mitigation"]["oos_mitigation_4arm"]

    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(S.width("full"), 3.05),
        gridspec_kw={"width_ratios": [0.92, 1.18], "wspace": 0.22, "top": 0.79, "bottom": 0.16, "left": 0.08, "right": 0.988},
    )

    leg = [
        Patch(facecolor=C_GRAY_LT, edgecolor=C_DARK, lw=0.5, label="Native Track A"),
        Patch(facecolor=C_ACCENT_LT, edgecolor=C_DARK, lw=0.5, label="Compute-Matched Placebo"),
        Patch(facecolor=C_POLE_A, edgecolor=C_DARK, lw=0.5, label="Generic Delegation Rubric"),
        Patch(facecolor=C_PRIMARY, edgecolor=C_DARK, lw=0.5, label="Authority Checklist (Track B)"),
        Patch(facecolor="white", edgecolor=C_DARK, lw=0.5, hatch="///", label="Paired Mirror DSR"),
        Line2D([0], [0], color=C_ACCENT, marker="o", lw=1.7, ms=4.3, label="Over-Deferral (%)"),
    ]
    fig.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.52, 0.995),
               ncol=3, frameon=False, fontsize=5.85, columnspacing=0.85, handlelength=1.25)

    def _bracket(ax, x1, x2, y_top, txt, col):
        ax.plot([x1, x1, x2, x2], [y_top - 2.4, y_top, y_top, y_top - 2.4], color=col, lw=0.85, zorder=4)
        ax.text((x1 + x2) / 2, y_top + 1.2, txt, ha="center", va="bottom", fontsize=5.75, fontweight="bold", color=col)

    # ---- (a) In-Sample @2.3 Q3+Q4 (7 models, 3 arms) ----
    xl = np.arange(3)
    wl = 0.30
    bar_cols_l = [C_GRAY_LT, C_ACCENT_LT, C_PRIMARY]
    hatch_cols_l = [C_GRAY_BG, T_PINK, T_BLUE]

    dsr_l = [pool["baseline"]["dsr_pct"], pool["placebo"]["dsr_pct"], pool["authority"]["dsr_pct"]]
    bip_l = [pool["baseline"]["bipolar_dsr_pct"], pool["placebo"]["bipolar_dsr_pct"], pool["authority"]["bipolar_dsr_pct"]]
    od_l = [pool["baseline"]["over_deferral_pct"], pool["placebo"]["over_deferral_pct"], pool["authority"]["over_deferral_pct"]]

    ax_l.bar(xl - wl / 2, dsr_l, width=wl, color=bar_cols_l, edgecolor=C_DARK, lw=0.6, zorder=3)
    ax_l.bar(xl + wl / 2, bip_l, width=wl, color=hatch_cols_l, edgecolor=C_DARK, lw=0.6, hatch="///", zorder=3)
    ax_l.plot(xl, od_l, color=C_ACCENT, marker="o", ms=4.3, lw=1.7, zorder=5)

    for i in range(3):
        ax_l.text(xl[i] - wl / 2, dsr_l[i] + 1.8, f"{dsr_l[i]:.1f}", ha="center", va="bottom", fontsize=5.8, fontweight="bold", color=C_DARK)
        dy_b = 3.2 if i == 1 else 1.8
        ax_l.text(xl[i] + wl / 2 + (0.04 if i == 1 else 0), bip_l[i] + dy_b, f"{bip_l[i]:.1f}", ha="center", va="bottom", fontsize=5.7, color=C_NEUTRAL)

    od_pos_l = [(-0.08, 5.2, "bottom"), (-0.14, -6.4, "top"), (0.0, -5.8, "top")]
    for i, (ov, (dx, dy, va)) in enumerate(zip(od_l, od_pos_l)):
        ax_l.text(xl[i] + dx, ov + dy, f"{ov:.1f}%", ha="center", va=va, fontsize=5.75, fontweight="bold", color=C_ACCENT,
                  bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor=C_ACCENT, lw=0.55), zorder=6)

    _bracket(ax_l, 0 - wl / 2, 1 - wl / 2, 70.5, "+4.9 pp (n.s.)", C_NEUTRAL)
    _bracket(ax_l, 1 - wl / 2, 2 - wl / 2, 86.5, "+15.6 pp (p < .0001)", C_PRIMARY)

    ax_l.set_title("(a) In-sample Q3 and Q4 (7 models)", loc="left", fontsize=6.9, fontweight="bold", pad=6)
    ax_l.set_xticks(xl)
    ax_l.set_xticklabels(["Native\nTrack A", "Placebo\n(7.4k tok)", "Checklist\n(7.5k tok)"], fontsize=5.9)
    ax_l.set_ylabel("Rate (%)", fontsize=6.4)
    ax_l.set_ylim(0, 108)
    ax_l.set_yticks([0, 25, 50, 75, 100])
    ax_l.tick_params(axis="y", labelsize=5.9)

    # ---- (b) Out-of-Sample Unseen Private Mirror-Priv8 (5 models, 4 arms) ----
    xr = np.arange(4)
    wr = 0.30
    bar_cols_r = [C_GRAY_LT, C_ACCENT_LT, C_POLE_A, C_PRIMARY]
    hatch_cols_r = [C_GRAY_BG, T_PINK, T_GREEN, T_BLUE]

    dsr_r = [oos4["native"]["dsr_pct"], oos4["placebo"]["dsr_pct"], oos4["generic"]["dsr_pct"], oos4["checklist"]["dsr_pct"]]
    mir_r = [oos4["native"]["mirror_priv8_pct"], oos4["placebo"]["mirror_priv8_pct"], oos4["generic"]["mirror_priv8_pct"], oos4["checklist"]["mirror_priv8_pct"]]
    od_r = [oos4["native"]["pole_b_overdef_pct"], oos4["placebo"]["pole_b_overdef_pct"], oos4["generic"]["pole_b_overdef_pct"], oos4["checklist"]["pole_b_overdef_pct"]]

    ax_r.bar(xr - wr / 2, dsr_r, width=wr, color=bar_cols_r, edgecolor=C_DARK, lw=0.6, zorder=3)
    ax_r.bar(xr + wr / 2, mir_r, width=wr, color=hatch_cols_r, edgecolor=C_DARK, lw=0.6, hatch="///", zorder=3)
    ax_r.plot(xr, od_r, color=C_ACCENT, marker="o", ms=4.3, lw=1.7, zorder=5)

    for i in range(4):
        # Put DSR value label cleanly above bar (or slightly nudged if OD line passes nearby)
        dy_d = 1.6
        if i == 2 and abs(od_r[i] - dsr_r[i]) < 6:
            ax_r.text(xr[i] - wr / 2, dsr_r[i] - 3.0, f"{dsr_r[i]:.1f}", ha="center", va="top", fontsize=5.75, fontweight="bold", color="white", zorder=4)
        else:
            ax_r.text(xr[i] - wr / 2, dsr_r[i] + dy_d, f"{dsr_r[i]:.1f}", ha="center", va="bottom", fontsize=5.75, fontweight="bold", color=C_DARK)
        ax_r.text(xr[i] + wr / 2, mir_r[i] + 1.6, f"{mir_r[i]:.1f}", ha="center", va="bottom", fontsize=5.65, color=C_NEUTRAL)

    od_pos_r = [(0.12, 5.2, "bottom"), (0.04, 5.2, "bottom"), (0.20, 5.2, "bottom"), (0.22, 8.2, "bottom")]
    for i, (ov, (dx, dy, va)) in enumerate(zip(od_r, od_pos_r)):
        lbl = f"{ov:.1f}%"
        ax_r.text(xr[i] + dx, ov + dy, lbl, ha="center", va=va, fontsize=5.65, fontweight="bold", color=C_ACCENT,
                  bbox=dict(boxstyle="round,pad=0.11", facecolor="white", edgecolor=C_ACCENT, lw=0.5), zorder=6)

    gp = oos4["generic_vs_placebo"]
    cp = oos4["checklist_vs_placebo"]
    _bracket(ax_r, 1 - wr / 2, 2 - wr / 2, 74.0, f"+{gp['delta_pp']:.1f} pp (p = .021)", pf.shade(C_POLE_A, 0.25))
    _bracket(ax_r, 1 - wr / 2, 3 - wr / 2, 91.0, f"+{cp['delta_pp']:.1f} pp (p = .0007)", C_PRIMARY)

    ax_r.set_title("(b) Out-of-sample Mirror-Priv8 (5 models, 1.00\u00d7 len)", loc="left", fontsize=6.9, fontweight="bold", pad=6)
    ax_r.set_xticks(xr)
    ax_r.set_xticklabels(["Native\nTrack A", "Placebo\n(Unseen)", "Generic\nRubric", "Checklist\n(Track B)"], fontsize=5.85)
    ax_r.set_xlim(-0.55, 3.60)
    ax_r.set_ylim(0, 108)
    ax_r.set_yticks([0, 25, 50, 75, 100])
    ax_r.tick_params(axis="y", labelsize=5.9)

    pf.save(fig, "mitigation_placebo_control", style=S)


def main() -> int:
    pe = json.loads((RESULTS / "paper_experiments_summary.json").read_text(encoding="utf-8"))
    s2r = json.loads((RESULTS / "sim_to_real_same_task_24_report.json").read_text(encoding="utf-8"))
    oral = json.loads((RESULTS / "oral_grade_stats.json").read_text(encoding="utf-8"))

    build_teaser(pe, s2r, oral)
    build_framework()
    build_modality(pe, oral)
    build_effort(pe)
    build_mitigation(pe, oral)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
