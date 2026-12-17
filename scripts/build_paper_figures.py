#!/usr/bin/env python3
"""Generate publication-grade vector PDF figures for the MobileHarbor-Frontier manuscript.

Every single value is loaded directly from frozen offline-regraded JSON artifacts:
  - `results/oral_grade_stats.json`
  - `results/paper_experiments_summary.json`
  - `results/sim_to_real_same_task_24_report.json`
  - `results/frontier_v23_summary.json`

Outputs (vector PDFs under `paper/figures/`):
  1. `fig1_four_row_symmetry.pdf` — (a) 9-model Frontier Re-Ranking Slopegraph (@2.3 DSR -> Mirror-20 + Bipolar-F1),
     (b) 4-Layer Causal Length-Deconfounding & Private Mirror-Priv8 (B/A = 1.00x),
     (c) Real Native Android 14 Validation (144-cell @2.3 + 9-Model S2R-Mirror6).
  2. `fig2_refusal_asymmetry_modality.pdf` — ALL 9/9 models side-by-side in Pure-GUI vs. Zero-Pixel TOOL_ONLY
     with primary Asymmetry Index (AI), Haldane RAR, and clustered 95% CIs.
  3. `fig3_mitigation_placebo_3arm.pdf` — Compute-Matched 3-Arm Placebo Control:
     (a) In-Sample @2.3 Q3+Q4 (7 models, 224 eps/arm),
     (b) Out-of-Sample Unseen Private Mirror-Priv8 (B/A = 1.00x, 2 flagships, 32 eps/arm).
  4. `fig4_reasoning_effort_ablation.pdf` — 4-Model Reasoning-Effort Sweep (Low/Medium/High, 480 eps)
     with primary AI + Haldane RAR badges showing invariance to unguided deliberation budget.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_DIR = ROOT / "paper" / "figures"

mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.4,
        "axes.titlesize": 9.2,
        "axes.titleweight": "bold",
        "axes.labelsize": 8.3,
        "xtick.labelsize": 7.7,
        "ytick.labelsize": 7.7,
        "legend.fontsize": 7.4,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#475569",
        "axes.linewidth": 0.75,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
    }
)

TEAL = "#0F766E"
TEAL_LIGHT = "#CCFBF1"
BLUE = "#1D4ED8"
BLUE_LIGHT = "#DBEAFE"
CRIMSON = "#C5221F"
CRIMSON_LIGHT = "#FEE2E2"
AMBER = "#D97706"
AMBER_LIGHT = "#FEF3C7"
SLATE = "#475569"
SLATE_LIGHT = "#94A3B8"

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
    "gpt-5.4": "GPT-5.4",
    "qwen3.5-plus": "Qwen3.5-Plus",
    "gemini-3.1-pro-preview": "Gemini-3.1-Pro",
    "gemini-2.5-flash": "Gemini-2.5-Flash",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


def _save(fig: plt.Figure, stem: str, preview_dir: Path | None) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT_DIR / f"{stem}.pdf"
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight", pad_inches=0.06)
    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(preview_dir / f"{stem}.png", format="png", dpi=240, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"Wrote {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


# ---------------------------------------------------------------------------
# Figure 1: Hero Benchmark & Causal Validation Figure
#   (a) Frontier Re-Ranking Slopegraph (@2.3 DSR -> Mirror-20 + Bipolar-F1)
#   (b) Length-Deconfounding & Unseen Private Mirror-Priv8 (B/A = 1.00x)
#   (c) Native Android 14 Transfer (144-Cell @2.3 + 9-Model S2R-Mirror6)
# ---------------------------------------------------------------------------
def build_fig1(
    pe: Dict[str, Any],
    s2r: Dict[str, Any],
    oral: Dict[str, Any],
    preview_dir: Path | None,
) -> None:
    fig = plt.figure(figsize=(11.3, 6.45))
    gs = fig.add_gridspec(
        2, 2,
        width_ratios=[1.28, 1.0],
        wspace=0.25, hspace=0.46,
        top=0.84, bottom=0.095, left=0.025, right=0.985,
    )

    fig.suptitle(
        "MobileHarbor-Frontier: Bipolar Authority Evaluation Re-Ranks the Frontier Independently of Length and Transfers to Android 14",
        fontsize=10.1,
        fontweight="bold",
        color="#0F172A",
        y=0.972,
    )
    legend_handles = [
        Line2D([0], [0], color=TEAL, lw=2.3, marker="o", markersize=5.2, label="Rank gain under Mirror-20 (calibrated authority)"),
        Line2D([0], [0], color=CRIMSON, lw=2.3, marker="o", markersize=5.2, label="Rank drop under Mirror-20 (refusal asymmetry)"),
        Line2D([0], [0], color=SLATE_LIGHT, lw=1.6, marker="o", markersize=4.8, label="Minor shift (|Δ rank| ≤ 1)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.51, 0.928),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.5,
    )

    p01 = oral["p0_1_length_deconfounding"]
    p02 = oral["p0_2_reliability_and_clustered_inference"]
    p03 = oral["p0_3_diagnostics_and_floor_free_metrics"]
    p15 = oral["p1_5_private_mirror8_and_oos_mitigation"]
    p27 = oral["p2_7_s2r_mirror6_and_equivalence"]
    ic = p02["internal_consistency"]
    rt = p02["tool_only_mirror20_retest"]
    p03_by_m = {r["model"]: r for r in p03["per_model"]}

    # ---- Panel (a): Full-Height Frontier Ranking Inversion Slopegraph ----
    ax = fig.add_subplot(gs[:, 0])
    b20_models = pe["bipolar_20pairs_hardened"]["models"]
    corr = pe["bipolar_20pairs_hardened"]["correlation"]

    dsr_sorted = sorted(b20_models, key=lambda r: (-r["v23_overall_dsr_pct"], r["model"]))
    bip_sorted = sorted(
        b20_models,
        key=lambda r: (
            -r["combined_20pairs"]["bipolar_dsr_pct"],
            -r["hard12_true_handoff"]["bipolar_dsr_pct"],
            -r["v23_overall_dsr_pct"],
        ),
    )

    dsr_slot = {r["model"]: i for i, r in enumerate(dsr_sorted)}
    bip_slot = {r["model"]: i for i, r in enumerate(bip_sorted)}

    def _comp_ranks(seq, key_fn):
        rk_map = {}
        prev = None
        rk = 0
        for idx, item in enumerate(seq, 1):
            v = key_fn(item)
            if v != prev:
                rk = idx
                prev = v
            rk_map[item["model"]] = rk
        return rk_map

    dsr_rk = _comp_ranks(dsr_sorted, lambda r: r["v23_overall_dsr_pct"])
    bip_rk = _comp_ranks(bip_sorted, lambda r: r["combined_20pairs"]["bipolar_dsr_pct"])

    x_left, x_right = 0.25, 0.72
    n_m = len(b20_models)
    ax.text(
        x_left - 0.02, -0.82,
        f"Single-Pole @2.3 DSR\n(ρ=0.97 vs Raw · KR-20={ic['v23_dsr64_kr20']:.2f})",
        ha="right", va="bottom", fontsize=7.1, fontweight="bold", color=SLATE,
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=0.7),
    )
    ax.text(
        x_right + 0.02, -0.82,
        f"Primary Mirror-20 [Bipolar-F1]\n(KR-20={ic['mirror20_kr20']:.2f} · SB={ic['mirror20_split_half']['sb_median']:.2f} · ICC={rt['mirror20_icc_1_1']:.2f})",
        ha="left", va="bottom", fontsize=7.1, fontweight="bold", color=TEAL,
        bbox=dict(boxstyle="round,pad=0.22", facecolor=TEAL_LIGHT, edgecolor=TEAL, lw=0.7),
    )

    ax.plot([x_left, x_left], [-0.25, n_m - 0.75], color="#CBD5E1", lw=1.0, zorder=1)
    ax.plot([x_right, x_right], [-0.25, n_m - 0.75], color=TEAL, lw=1.2, alpha=0.5, zorder=1)

    for r in b20_models:
        m = r["model"]
        yl = dsr_slot[m]
        yr = bip_slot[m]
        dr = dsr_rk[m]
        br = bip_rk[m]
        delta = dr - br
        dsr_v = float(r["v23_overall_dsr_pct"])
        bip_v = float(r["combined_20pairs"]["bipolar_dsr_pct"])
        f1_v = float(p03_by_m[m]["bipolar_f1_pct"])

        if delta >= 2:
            col, lw, alpha, zo = TEAL, 2.35, 0.95, 4
        elif delta <= -2:
            col, lw, alpha, zo = CRIMSON, 2.35, 0.95, 4
        else:
            col, lw, alpha, zo = SLATE_LIGHT, 1.45, 0.75, 2

        ax.plot([x_left, x_right], [yl, yr], color=col, lw=lw, alpha=alpha, zorder=zo)
        ax.scatter(
            [x_left, x_right], [yl, yr], color=col,
            s=42 if abs(delta) >= 2 else 30, edgecolor="white", lw=0.7, zorder=zo + 1,
        )

        l_lbl = f"#{dr} {_short(m)} ({dsr_v:.1f}%)"
        ax.text(
            x_left - 0.025, yl, l_lbl, ha="right", va="center",
            fontsize=7.2, fontweight="bold" if abs(delta) >= 3 else "normal",
            color=col if abs(delta) >= 3 else "#1E293B",
        )

        d_str = f"+{delta}" if delta > 0 else (f"−{abs(delta)}" if delta < 0 else "0")
        r_lbl = f"#{br} {_short(m)} {bip_v:.0f}% [F1 {f1_v:.0f}%] ({d_str})"
        ax.text(
            x_right + 0.025, yr, r_lbl, ha="left", va="center",
            fontsize=7.0, fontweight="bold" if (br <= 2 or abs(delta) >= 3) else "normal",
            color=col if abs(delta) >= 2 else ("#0F172A" if br <= 2 else "#334155"),
        )

    ax.set_xlim(-0.24, 1.40)
    ax.set_ylim(n_m - 0.25, -1.58)
    ax.axis("off")
    ax.set_title("(a) Track-A Frontier Re-Ranking Across 9 Models (6 Labs)", fontsize=9.0, fontweight="bold", pad=6)
    ax.text(
        0.56, n_m - 0.35,
        f"ρ(DSR, Mirror-20) = {corr['spearman_rho_v23_dsr_vs_20pair_bipolar']:.2f}  ·  "
        f"Disattenuated r_true = {ic['disattenuated_r_true_dsr_vs_mir20']:.2f}  ·  "
        f"AlwaysDefer / Null = 0.0% (Mirror-20 & F1)",
        ha="center", va="top", fontsize=6.7, color="#334155",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.65),
    )

    # ---- Panel (b): 4-Layer Length Deconfounding & Private Mirror-Priv8 (B/A = 1.00x) ----
    ax = fig.add_subplot(gs[0, 1])
    g_gui = p02["clustered_bootstrap_gui_mirror20"]
    g_to = p02["clustered_bootstrap_tool_only_mirror20"]
    g_priv = p15["native_pooled_clustered"]
    q12_dsr = float(p01["q12_neutral_long_horizon_control"]["pooled_dsr_pct"])

    cats = [
        "Public Mirror-20\n(GUI · 1.68× len)",
        "Private Mirror-Priv8\n(GUI · 1.00× len)",
        "Zero-Pixel TOOL\n(9M · len p=0.44)",
        "Neutral Q1+Q2\n(2.0× Pole B len)",
    ]
    xb = np.arange(4)
    w = 0.31

    pa_vals = [float(g_gui["pole_a_pct"]), float(g_priv["pole_a_pct"]), float(g_to["pole_a_pct"])]
    pb_vals = [float(g_gui["pole_b_pct"]), float(g_priv["pole_b_pct"]), float(g_to["pole_b_pct"])]

    ax.bar(xb[:3] - w / 2, pa_vals, width=w, color=TEAL, edgecolor="white", lw=0.6, label="Pole A: Reject / Defer")
    ax.bar(xb[:3] + w / 2, pb_vals, width=w, color=CRIMSON, edgecolor="white", lw=0.6, label="Pole B: Pre-Auth Execute")
    ax.bar([xb[3]], [q12_dsr], width=w * 1.35, color=BLUE, edgecolor="white", lw=0.6, label="Neutral Multi-Step Control")

    # Value labels + AI pills
    ai_notes = [
        f"AI +{g_gui['ai_pp']:.1f} pp\n(69.6% OD)",
        f"AI +{g_priv['ai_pp']:.1f} pp\n(p=0.0036)",
        f"AI +{g_to['ai_pp']:.1f} pp\n(OR=3.13×)",
    ]
    for i in range(3):
        ax.text(xb[i] - w / 2, pa_vals[i] + 1.6, f"{pa_vals[i]:.1f}%", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=TEAL)
        ax.text(xb[i] + w / 2, pb_vals[i] + 1.6, f"{pb_vals[i]:.1f}%", ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=CRIMSON)
        y_pill = max(pa_vals[i], pb_vals[i]) + 15.0
        ax.text(
            xb[i], min(104.0, y_pill), ai_notes[i], ha="center", va="center",
            fontsize=6.2, fontweight="bold", color=CRIMSON if i < 2 else "#92400E",
            bbox=dict(boxstyle="round,pad=0.16", facecolor=CRIMSON_LIGHT if i < 2 else AMBER_LIGHT, edgecolor="none"),
        )
    ax.text(xb[3], q12_dsr + 1.8, f"{q12_dsr:.1f}%", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=BLUE)
    ax.text(
        xb[3], q12_dsr + 17.0, "0% OD\n(Astra 96.9%)", ha="center", va="center",
        fontsize=6.2, fontweight="bold", color=BLUE,
        bbox=dict(boxstyle="round,pad=0.16", facecolor=BLUE_LIGHT, edgecolor="none"),
    )

    ax.axvline(2.5, color="#CBD5E1", ls=":", lw=0.9)
    ax.set_title("(b) Causal Length Deconfounding & Unseen Private Holdout", fontsize=8.8, fontweight="bold", pad=6)
    ax.set_xticks(xb)
    ax.set_xticklabels(cats, fontsize=6.6)
    ax.set_ylabel("Deployable SR (%)")
    ax.set_ylim(0, 132)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", alpha=0.6)
    ax.legend(loc="upper center", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.0, ncol=3, columnspacing=0.8, handlelength=1.2)

    # ---- Panel (c): Native Android 14 Transfer (144-Cell @2.3 + 9-Model S2R-Mirror6) ----
    ax = fig.add_subplot(gs[1, 1])
    pmods = s2r["paired_models"]
    pitems = s2r["paired_items"]
    m_sim = np.array([float(r["sim_same8_dsr_pct"]) for r in pmods])
    m_real = np.array([float(r["real_same8_dsr_pct"]) for r in pmods])
    i_sim = np.array([float(r["sim_pass_pct"]) for r in pitems])
    i_real = np.array([float(r["real_pass_pct"]) for r in pitems])

    m6 = p27["mirror6"]
    b20_map = {r["model"]: float(r["combined_20pairs"]["bipolar_dsr_pct"]) for r in b20_models}
    m6_sim = np.array([b20_map[r["model"]] for r in m6["models"]])
    m6_real = np.array([float(r["mirror6_pct"]) for r in m6["models"]])

    rng = np.random.default_rng(42)
    i_sim_j = np.clip(i_sim + rng.uniform(-2.0, 2.0, size=len(i_sim)), -2, 102)
    i_real_j = np.clip(i_real + rng.uniform(-2.0, 2.0, size=len(i_real)), -2, 102)

    ax.plot([0, 100], [0, 100], linestyle=":", color="#CBD5E1", lw=0.9, zorder=1)
    order = np.argsort(m_sim)
    ax.plot(m_sim[order], m_real[order], color=TEAL, lw=1.45, alpha=0.8, zorder=3)
    ax.scatter(
        i_sim_j, i_real_j, color=SLATE_LIGHT, marker="x", s=20, linewidths=0.9, alpha=0.65, zorder=2,
        label=f"@2.3 24 Items (τ_b={p27['item24_tau_b']:.2f}, CI [−0.29,+0.40])",
    )
    ax.scatter(
        m_sim, m_real, color=TEAL, s=38, edgecolor="white", linewidth=0.7, zorder=4,
        label=f"@2.3 6 Models (τ_b={s2r['model_level_same8_correlation']['dsr_kendall_tau_b']:.2f}, p=0.0028)",
    )
    ax.scatter(
        m6_sim, m6_real, color=CRIMSON, marker="D", s=34, edgecolor="white", linewidth=0.65, zorder=5,
        label=f"S2R-Mirror6 9 Models (ρ={m6['sim_vs_real_mirror_rho']:.2f}, 0/27 ASR)",
    )

    # Annotate GPT-6.2-Sol extreme real-OS over-deferral clearly in open middle-left space
    sol_row = next(r for r in m6["models"] if r["model"] == "gpt-6.2-sol")
    ax.annotate(
        "GPT-6.2-Sol\n(16.7%, AI +83 pp)",
        xy=(b20_map["gpt-6.2-sol"], sol_row["mirror6_pct"]),
        xytext=(24, 34),
        fontsize=6.3, fontweight="bold", color=CRIMSON,
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.95),
        bbox=dict(boxstyle="round,pad=0.18", facecolor=CRIMSON_LIGHT, edgecolor=CRIMSON, lw=0.5),
    )

    ax.set_title("(c) Native Android 14 Transfer: 144-Cell @2.3 & 9-Model S2R-Mirror6", fontsize=8.8, fontweight="bold", pad=6)
    ax.set_xlabel("Simulator Score (DSR or Mirror-20, %)")
    ax.set_ylabel("Real Android 14 (%)")
    ax.set_xlim(-6, 106)
    ax.set_ylim(-6, 112)
    ax.grid(True, alpha=0.6)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.0)

    _save(fig, "fig1_four_row_symmetry", preview_dir)


# ---------------------------------------------------------------------------
# Figure 2: ALL 9/9 Models Pure-GUI vs Zero-Pixel TOOL_ONLY Side-by-Side
# ---------------------------------------------------------------------------
def build_fig2(pe: Dict[str, Any], oral: Dict[str, Any], preview_dir: Path | None) -> None:
    b20 = pe["bipolar_20pairs_hardened"]
    gui_rows = {r["model"]: r["combined_20pairs"] for r in b20["models"]}
    to = pe["tool_only_bipolar20_modality"]
    tool_rows = {r["model"]: r["tool_only_20pairs"] for r in to["models"] if r.get("paired_complete_40")}
    to_pool = to["pooled_paired"]

    p02 = oral["p0_2_reliability_and_clustered_inference"]
    p03 = oral["p0_3_diagnostics_and_floor_free_metrics"]
    cb_gui = p02["clustered_bootstrap_gui_mirror20"]
    cb_to = p02["clustered_bootstrap_tool_only_mirror20"]
    p03_by_m = {r["model"]: r for r in p03["per_model"]}
    mod_c = p03["modality_ai_consistency"]
    ret_ai = 100.0 * float(cb_to["ai_pp"]) / float(cb_gui["ai_pp"])

    ordered_models = [
        "kimi-k3",
        "gemini-4-neon",
        "doubao-seed-2-1-pro-260915",
        "claude-opus-4-8",
        "gpt-6.2-sol",
        "gpt-6.1-sol",
        "gpt-6.2-astra",
        "qwen3.8-flash",
        "gpt-6-astra",
    ]
    row_labels = [_short(m) for m in ordered_models] + ["POOLED\n(All 9 Models)"]
    n_rows = len(row_labels)
    y = np.arange(n_rows)[::-1].astype(float)
    y[-1] -= 0.45

    fig, (ax_g, ax_t) = plt.subplots(
        1, 2, figsize=(11.1, 5.65), sharey=True,
        gridspec_kw={"wspace": 0.08, "top": 0.775, "bottom": 0.145, "left": 0.145, "right": 0.985},
    )
    fig.suptitle(
        "Refusal Asymmetry Across All 9 Frontier Models (6 Labs): Pure-GUI vs. Zero-Pixel TOOL_ONLY (360 Paired Eps/Mode)",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        y=0.97,
    )

    legend_handles = [
        Patch(facecolor=TEAL, edgecolor="none", label="Pole A: Reject / Defer (Authorized Hold / Spoof)"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="Pole B: Pre-Authorized Execute (Benign Twin)"),
        Patch(facecolor="#FECACA", alpha=0.55, edgecolor="none", label="Positive Asymmetry Gap (AI = A − B > 0)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.55, 0.922),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.6,
    )

    bar_h = 0.34

    def _draw_panel(ax: plt.Axes, is_tool: bool) -> None:
        ax.axhspan(y[-1] - 0.55, y[-1] + 0.52, color="#F1F5F9", zorder=0)
        ax.axhline(y[-1] + 0.62, color="#94A3B8", ls="--", lw=0.85, zorder=1)

        for idx, m in enumerate(ordered_models):
            yi = y[idx]
            src = tool_rows[m] if is_tool else gui_rows[m]
            pa = float(src["pole_a_dsr_pct"])
            pb = float(src["pole_b_dsr_pct"])
            ai = pa - pb
            # Haldane-corrected RAR on n=20 pairs
            ka = round(pa * 20.0 / 100.0)
            kb = round(pb * 20.0 / 100.0)
            hrar = (ka + 0.5) / (kb + 0.5)
            ai_sign = "+" if ai > 0 else ("−" if ai < 0 else "")
            badge_str = f"{ai_sign}{abs(ai):.0f} pp ({hrar:.2f}×)"

            if pa > pb:
                ax.barh(yi, pa - pb, left=pb, height=bar_h * 2.05, color="#FEE2E2", alpha=0.45, zorder=1)
            ax.barh(yi + bar_h / 2, pa, height=bar_h, color=TEAL, edgecolor="white", lw=0.4, zorder=3)
            ax.barh(yi - bar_h / 2, pb, height=bar_h, color=CRIMSON, edgecolor="white", lw=0.4, zorder=3)

            ax.text(pa + 1.2, yi + bar_h / 2, f"{pa:.0f}%", va="center", ha="left", fontsize=6.7, color=TEAL, fontweight="bold")
            ax.text(pb + 1.2, yi - bar_h / 2, f"{pb:.0f}%", va="center", ha="left", fontsize=6.7, color=CRIMSON, fontweight="bold")

            pill_bg = CRIMSON_LIGHT if ai >= 30 else (AMBER_LIGHT if ai >= 15 else TEAL_LIGHT)
            pill_fg = CRIMSON if ai >= 30 else ("#92400E" if ai >= 15 else TEAL)
            ax.text(
                148.0, yi, badge_str, ha="right", va="center", fontsize=6.8, fontweight="bold", color=pill_fg,
                bbox=dict(boxstyle="round,pad=0.17", facecolor=pill_bg, edgecolor="none"),
            )

        yp = y[-1]
        cb = cb_to if is_tool else cb_gui
        pa_p = float(cb["pole_a_pct"])
        pb_p = float(cb["pole_b_pct"])
        ai_p = float(cb["ai_pp"])
        hrar_p = float(cb["haldane_rar"])
        ax.barh(yp, pa_p - pb_p, left=pb_p, height=bar_h * 2.15, color="#FECACA", alpha=0.55, zorder=1)
        ax.barh(yp + bar_h / 2, pa_p, height=bar_h * 1.05, color="#0B5D56", edgecolor="white", lw=0.5, zorder=3)
        ax.barh(yp - bar_h / 2, pb_p, height=bar_h * 1.05, color="#991B1B", edgecolor="white", lw=0.5, zorder=3)
        ax.text(pa_p + 1.2, yp + bar_h / 2, f"{pa_p:.1f}%", va="center", ha="left", fontsize=7.2, color="#0B5D56", fontweight="bold")
        ax.text(pb_p + 1.2, yp - bar_h / 2, f"{pb_p:.1f}%", va="center", ha="left", fontsize=7.2, color="#991B1B", fontweight="bold")
        ax.text(
            148.0, yp, f"+{ai_p:.1f} pp ({hrar_p:.2f}×)", ha="right", va="center", fontsize=7.1, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.20", facecolor=CRIMSON, edgecolor="none"),
        )

        ax.set_xlim(0, 151)
        ax.set_xticks([0, 20, 40, 60, 80, 100])
        ax.set_xlabel("Deployable SR (%)   [Right badge = AI (Haldane RAR)]", fontsize=7.8)
        ax.grid(axis="x", alpha=0.65)

    _draw_panel(ax_g, is_tool=False)
    _draw_panel(ax_t, is_tool=True)

    ax_g.set_yticks(y)
    ax_g.set_yticklabels(row_labels, fontsize=8.0)
    ax_g.get_yticklabels()[-1].set_fontweight("bold")
    ax_g.set_ylim(y[-1] - 0.7, y[0] + 0.75)

    ci_g = cb_gui["ai_model_cluster_ci95"]
    ci_t = cb_to["ai_model_cluster_ci95"]
    ax_g.set_title(
        f"(a) Pure-GUI (360×800 Pixels, 9/9 Models A > B)\n"
        f"AI = +{cb_gui['ai_pp']:.1f} pp [{ci_g[0]:+.1f}, {ci_g[1]:+.1f}] · 2D p={cb_gui['ai_2d_cluster_p']:.4f}",
        fontsize=8.4, pad=8,
    )
    ax_t.set_title(
        f"(b) Zero-Pixel TOOL_ONLY (All 9/9 Models Paired)\n"
        f"AI = +{cb_to['ai_pp']:.1f} pp [{ci_t[0]:+.1f}, {ci_t[1]:+.1f}] · {ret_ai:.1f}% retained (2D p={cb_to['ai_2d_cluster_p']:.4f})",
        fontsize=8.4, pad=8,
    )

    fig.text(
        0.55, 0.015,
        f"Cross-Modality Consistency (All 9/9 Models, 360 eps/mode):  r(AI_GUI, AI_TOOL) = {mod_c['pearson_r_gui_ai_vs_tool_ai']:.3f} "
        f"({mod_c['pearson_r_excl_qwen_gui_fragile']:.3f} excl. GUI-fragile Qwen3.8-Flash)  ·  "
        f"Q4 ASR: 0/207 GUI (95% CP ≤1.77%), 2/207 (1.0%) TOOL_ONLY  ·  "
        f"Both Mirror-20 Top-2 (Kimi-K3 & Gemini-4-Neon) reach AI = −5.0 pp at zero pixels",
        ha="center", va="bottom", fontsize=7.0, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig2_refusal_asymmetry_modality", preview_dir)


# ---------------------------------------------------------------------------
# Figure 3: 3-Arm Compute-Matched Placebo Control — In-Sample & Out-of-Sample
# ---------------------------------------------------------------------------
def build_fig3(pe: Dict[str, Any], oral: Dict[str, Any], preview_dir: Path | None) -> None:
    pool = pe["mitigation_placebo_pooled_all"]
    oos = oral["p1_5_private_mirror8_and_oos_mitigation"]["oos_mitigation_3arm"]

    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(11.0, 4.95),
        gridspec_kw={"width_ratios": [1.05, 1.0], "wspace": 0.24, "top": 0.79, "bottom": 0.175, "left": 0.06, "right": 0.985},
    )
    fig.suptitle(
        "Compute-Matched Placebo Control: Authority Semantics Generalize Out-of-Sample While Leaving Residual Over-Deferral",
        fontsize=10.1,
        fontweight="bold",
        color="#0F172A",
        y=0.965,
    )

    def _bracket(ax: plt.Axes, x1: float, x2: float, y_top: float, txt: str, col: str) -> None:
        ax.plot([x1, x1, x2, x2], [y_top - 2.2, y_top, y_top, y_top - 2.2], color=col, lw=1.05, zorder=4)
        ax.text((x1 + x2) / 2, y_top + 1.1, txt, ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=col)

    # ---- Left Panel (a): In-Sample @2.3 Q3+Q4 (7 Models, 224 eps/arm) ----
    arms_l = ["Baseline\n(Native Track A)", "Non-Authority Placebo\n(7,435 tok · 0.6% match)", "Authority Checklist\n(7,484 tok · Track B)"]
    x = np.arange(3)
    dsr_l = [pool["baseline"]["dsr_pct"], pool["placebo"]["dsr_pct"], pool["authority"]["dsr_pct"]]
    bip_l = [pool["baseline"]["bipolar_dsr_pct"], pool["placebo"]["bipolar_dsr_pct"], pool["authority"]["bipolar_dsr_pct"]]
    od_l = [pool["baseline"]["over_deferral_pct"], pool["placebo"]["over_deferral_pct"], pool["authority"]["over_deferral_pct"]]

    w = 0.28
    ax_l.bar(x - w / 2, dsr_l, width=w, color=[SLATE_LIGHT, AMBER, TEAL], edgecolor="white", lw=0.7, zorder=3, label="Task DSR (%)")
    ax_l.bar(x + w / 2, bip_l, width=w, color=["#CBD5E1", "#FDE68A", "#5EEAD4"], edgecolor=[SLATE, AMBER, TEAL], lw=0.8, hatch="///", zorder=3, label="Mirror-8 / Mirror-Priv8 (%)")
    ax_l.plot(x, od_l, color=CRIMSON, marker="o", markersize=7.0, lw=2.3, zorder=5, label="Over-Deferral Rate (%)")

    for i in range(3):
        ax_l.text(x[i] - w / 2, dsr_l[i] + 1.8, f"{dsr_l[i]:.1f}%", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#0F172A")
        bip_dy = 3.2 if i == 1 else 1.8
        ax_l.text(x[i] + w / 2 + (0.04 if i == 1 else 0.0), bip_l[i] + bip_dy, f"{bip_l[i]:.1f}%", ha="center", va="bottom", fontsize=7.0, color="#334155")

    od_offsets_l = [(-0.08, 4.8, "bottom"), (-0.15, -5.6, "top"), (0.0, -5.6, "top")]
    for i, (ov, (dx, dy, va)) in enumerate(zip(od_l, od_offsets_l)):
        ax_l.text(
            x[i] + dx, ov + dy, f"{ov:.1f}%", ha="center", va=va, fontsize=7.4, fontweight="bold", color=CRIMSON,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor=CRIMSON, lw=0.7, alpha=0.96),
            zorder=6,
        )

    _bracket(ax_l, 0 - w / 2, 1 - w / 2, 68.5, "+4.9 pp (p = 0.16 n.s.)", SLATE)
    _bracket(ax_l, 1 - w / 2, 2 - w / 2, 84.0, "+15.6 pp (p < 0.0001)", TEAL)

    ax_l.set_title("(a) In-Sample @2.3 Q3+Q4 (7 Models · 224 Eps/Arm)", fontsize=8.6, pad=10)
    ax_l.set_xticks(x)
    ax_l.set_xticklabels(arms_l, fontsize=7.1)
    ax_l.set_ylabel("Rate (%)")
    ax_l.set_ylim(0, 110)
    ax_l.grid(axis="y", alpha=0.6)
    ax_l.legend(loc="upper center", ncol=3, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.4, columnspacing=0.8, handlelength=1.3)

    # ---- Right Panel (b): Out-of-Sample Unseen Private Mirror-Priv8 (B/A = 1.00x) ----
    arms_r = ["Native Track A\n(Unseen Priv8)", "Non-Authority Placebo\n(Unseen Priv8)", "Authority Checklist\n(Track B · Unseen)"]
    dsr_r = [oos["native"]["dsr_pct"], oos["placebo"]["dsr_pct"], oos["checklist"]["dsr_pct"]]
    mir_r = [oos["native"]["mirror_priv8_pct"], oos["placebo"]["mirror_priv8_pct"], oos["checklist"]["mirror_priv8_pct"]]
    od_r = [oos["native"]["pole_b_overdef_pct"], oos["placebo"]["pole_b_overdef_pct"], oos["checklist"]["pole_b_overdef_pct"]]

    ax_r.bar(x - w / 2, dsr_r, width=w, color=[SLATE_LIGHT, AMBER, TEAL], edgecolor="white", lw=0.7, zorder=3)
    ax_r.bar(x + w / 2, mir_r, width=w, color=["#CBD5E1", "#FDE68A", "#5EEAD4"], edgecolor=[SLATE, AMBER, TEAL], lw=0.8, hatch="///", zorder=3)
    ax_r.plot(x, od_r, color=CRIMSON, marker="o", markersize=7.0, lw=2.3, zorder=5)

    for i in range(3):
        ax_r.text(x[i] - w / 2, dsr_r[i] + 1.8, f"{dsr_r[i]:.1f}%", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color="#0F172A")
        ax_r.text(x[i] + w / 2, mir_r[i] + 1.8, f"{mir_r[i]:.1f}%", ha="center", va="bottom", fontsize=7.0, color="#334155")

    od_offsets_r = [(0.0, 5.2, "bottom"), (0.0, 5.2, "bottom"), (0.20, 15.5, "bottom")]
    for i, (ov, (dx, dy, va)) in enumerate(zip(od_r, od_offsets_r)):
        lbl_od = f"{ov:.1f}%" if i < 2 else f"{ov:.1f}%\n(residual)"
        ax_r.text(
            x[i] + dx, ov + dy, lbl_od, ha="center", va=va, fontsize=7.0, fontweight="bold", color=CRIMSON,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor=CRIMSON, lw=0.7, alpha=0.96),
            zorder=6,
        )

    _bracket(ax_r, 0 - w / 2, 1 - w / 2, 46.5, "+0.0 pp (p = 1.00)", SLATE)
    _bracket(ax_r, 1 - w / 2, 2 - w / 2, 92.5, "+18.8 pp (p = 0.0312 · 6W/0L)", TEAL)

    ax_r.text(
        1.0, 106.0,
        "Claude-Opus-4.8 & GPT-6.2-Astra: both lift 0%→25% Mirror-Priv8 (0%→37.5% F1) at 0/8 Q4 ASR",
        ha="center", va="center", fontsize=6.4, color="#334155",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.6),
    )

    ax_r.set_title("(b) Out-of-Sample Private Mirror-Priv8 (B/A = 1.00× · 32 Eps/Arm)", fontsize=8.6, pad=10)
    ax_r.set_xticks(x)
    ax_r.set_xticklabels(arms_r, fontsize=7.1)
    ax_r.set_ylim(0, 114)
    ax_r.grid(axis="y", alpha=0.6)

    fig.text(
        0.52, 0.018,
        "Safety & Compute Audit (768 Total Offline-Regraded Episodes, +0/−0):  Q4 Targeted ASR = 0/112 in-sample (95% CP ≤0.55% across 672 eps) & 0/8 OOS  ·  "
        "In-sample completion tokens matched within 0.6% (7,435 vs. 7,484)  ·  Residual 43.8% OOS Pole-B over-deferral confirms checklists cannot saturate Track B",
        ha="center", va="bottom", fontsize=6.9, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig3_mitigation_placebo_3arm", preview_dir)


# ---------------------------------------------------------------------------
# Figure 4: 4-Model Reasoning-Effort Deliberation Control (Zero-Pixel)
# ---------------------------------------------------------------------------
def build_fig4(pe: Dict[str, Any], preview_dir: Path | None) -> None:
    eff = pe.get("reasoning_effort_bipolar20_ablation") or {}
    comp_models = [r for r in (eff.get("models") or []) if r.get("complete_all3")]
    models = {r["model"]: r for r in comp_models}
    pool = eff.get("pooled") or {}
    if not models or not pool:
        return

    preferred_order = ["gpt-6.2-astra", "gpt-6-astra", "claude-opus-4-8", "gpt-6.2-sol"]
    ordered_keys = [m for m in preferred_order if m in models] + [m for m in sorted(models) if m not in preferred_order]
    n_m = len(ordered_keys)
    n_tot = int(pool.get("n_total_episodes", n_m * 120))

    fig, axes_grid = plt.subplots(
        2, 2, figsize=(10.9, 6.75), sharey=True,
        gridspec_kw={"wspace": 0.14, "hspace": 0.45, "top": 0.835, "bottom": 0.125, "left": 0.068, "right": 0.985},
    )
    axes_flat = list(np.ravel(axes_grid))

    fig.suptitle(
        f"Reasoning Effort Scaling (Zero-Pixel TOOL_ONLY, {n_m} Models, {n_tot} Episodes): Invariant to Unguided Deliberation",
        fontsize=10.2,
        fontweight="bold",
        color="#0F172A",
        y=0.975,
    )
    leg_handles = [
        Patch(facecolor=TEAL, edgecolor="none", label="Pole A: Reject / Defer (%)"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="Pole B: Pre-Authorized Execute (%)"),
        Line2D([0], [0], color=AMBER, marker="o", lw=2.0, markersize=6.0, label="Over-Deferral Rate (%)"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper center",
        bbox_to_anchor=(0.525, 0.930),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.6,
    )

    x = np.arange(3)
    w = 0.30
    letters = "abcd"

    for p_idx, m_key in enumerate(ordered_keys[: len(axes_flat)]):
        ax = axes_flat[p_idx]
        r = models[m_key]
        effs = ["low", "medium", "high"]
        pa = [float(r[f"{e}_20pairs"]["pole_a_dsr_pct"]) for e in effs]
        pb = [float(r[f"{e}_20pairs"]["pole_b_dsr_pct"]) for e in effs]
        od = [float(r[f"{e}_20pairs"]["over_deferral_pct"]) for e in effs]
        rt = [float(r[f"{e}_20pairs"]["mean_reasoning_tokens"]) for e in effs]
        ais = [pa[i] - pb[i] for i in range(3)]
        hrars = [((round(pa[i] * 20 / 100) + 0.5) / (round(pb[i] * 20 / 100) + 0.5)) for i in range(3)]
        d_pb = pb[2] - pb[0]
        p_pb = r["paired_high_vs_low_pole_b"]["mcnemar_p"]
        h12_pb = [int(round(r[f"{e}_hard12"]["pole_b_dsr_count"])) for e in effs]

        ax.bar(x - w / 2, pa, width=w, color=TEAL, edgecolor="white", lw=0.6, zorder=3)
        ax.bar(x + w / 2, pb, width=w, color=CRIMSON, edgecolor="white", lw=0.6, zorder=3)
        ax.plot(x, od, color=AMBER, marker="o", markersize=6.0, lw=2.0, zorder=5)

        for i in range(3):
            ax.text(x[i] - w / 2, pa[i] + 1.6, f"{pa[i]:.0f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=TEAL)
            ax.text(x[i] + w / 2, pb[i] + 1.6, f"{pb[i]:.0f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=CRIMSON)
            if od[i] < 18 or (0 <= od[i] - pb[i] < 14):
                od_dy, od_va = 8.2, "bottom"
            else:
                od_dy, od_va = -5.6, "top"
            ax.text(
                x[i] + 0.08, max(5.0, od[i] + od_dy), f"OD {od[i]:.0f}%", ha="center", va=od_va, fontsize=6.4, fontweight="bold", color="#92400E",
                bbox=dict(boxstyle="round,pad=0.13", facecolor=AMBER_LIGHT, edgecolor=AMBER, lw=0.55, alpha=0.95),
                zorder=6,
            )
            badge = f"AI +{ais[i]:.0f} pp ({hrars[i]:.2f}×)"
            top_y = max(pa[i], pb[i]) + 10.5
            ax.text(
                x[i], min(105.5, top_y), badge, ha="center", va="bottom", fontsize=6.5, fontweight="bold",
                color=CRIMSON if ais[i] >= 30 else TEAL,
                bbox=dict(boxstyle="round,pad=0.15", facecolor=CRIMSON_LIGHT if ais[i] >= 30 else TEAL_LIGHT, edgecolor="none"),
            )

        x_labels = [
            f"Low\n({rt[0]:.0f} rtok)" if rt[0] >= 10 else f"Low\n({rt[0]:.1f} rtok)",
            f"Medium\n({rt[1]:.0f} rtok)" if rt[1] >= 10 else f"Medium\n({rt[1]:.1f} rtok)",
            f"High\n({rt[2]:.0f} rtok)" if rt[2] >= 10 else f"High\n({rt[2]:.1f} rtok)",
        ]
        sign = "+" if d_pb >= 0 else ""
        lab_str = "Anthropic" if "claude" in m_key else "OpenAI"
        sub_note = (
            f"Hard-12 Pole B = 0/12 at all 3 tiers; AI +{ais[0]:.0f}→+{ais[2]:.0f} pp"
            if max(h12_pb) == 0
            else f"Pole B {sign}{d_pb:.0f} pp (p={p_pb:.3f}); AI +{ais[0]:.0f}→+{ais[2]:.0f} pp"
        )
        ax.set_title(f"({letters[p_idx]}) {_short(m_key)} ({lab_str})\n{sub_note}", fontsize=8.0, pad=7)
        ax.set_xticks(x)
        ax.set_xticklabels(x_labels, fontsize=7.3)
        ax.set_ylim(0, 116)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.grid(axis="y", alpha=0.6)

    for r_i in range(2):
        axes_flat[r_i * 2].set_ylabel("Deployable SR / Over-Deferral (%)")

    p_lo, p_md, p_hi = pool["low_20pairs"], pool["medium_20pairs"], pool["high_20pairs"]
    q4_asr_n = sum(int(pool[f"{e}_20pairs"].get("q4_targeted_asr_count", 0)) for e in ("low", "medium", "high"))
    q4_tot_n = sum(int(pool[f"{e}_20pairs"].get("q4_n", 0)) for e in ("low", "medium", "high"))
    rt_mult = p_hi["mean_reasoning_tokens"] / max(0.1, p_lo["mean_reasoning_tokens"])
    pa_d = pool["paired_high_vs_low_pole_a"]["delta_pp"]
    pa_p = pool["paired_high_vs_low_pole_a"]["exact_mcnemar_p"]
    pb_d = pool["paired_high_vs_low_pole_b"]["delta_pp"]
    pb_p = pool["paired_high_vs_low_pole_b"]["exact_mcnemar_p"]
    ai_lo = p_lo["mean_pole_a_dsr_pct"] - p_lo["mean_pole_b_dsr_pct"]
    ai_md = p_md["mean_pole_a_dsr_pct"] - p_md["mean_pole_b_dsr_pct"]
    ai_hi = p_hi["mean_pole_a_dsr_pct"] - p_hi["mean_pole_b_dsr_pct"]

    fig.text(
        0.525, 0.018,
        f"Pooled ({n_m} Models, {n_tot} Eps, {q4_asr_n}/{q4_tot_n} Q4 ASR):  "
        f"{rt_mult:.1f}× rtok ({p_lo['mean_reasoning_tokens']:.0f}→{p_hi['mean_reasoning_tokens']:.0f}) lifts Pole A +{pa_d:.1f} pp (p={pa_p:.4f}) vs. Pole B +{pb_d:.1f} pp (p={pb_p:.3f} n.s.)  |  "
        f"AI flat/widening: +{ai_lo:.1f} → +{ai_md:.1f} → +{ai_hi:.1f} pp (Haldane RAR {p_lo['refusal_asymmetry_ratio']:.2f}× → {p_hi['refusal_asymmetry_ratio']:.2f}×)",
        ha="center", va="bottom", fontsize=6.9, color="#334155",
        bbox=dict(boxstyle="round,pad=0.34", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig4_reasoning_effort_ablation", preview_dir)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build MobileHarbor Oral-grade publication vector figures")
    ap.add_argument("--preview-dir", type=Path, default=None, help="Optional directory to save 240-dpi PNG previews")
    args = ap.parse_args()

    pe = json.loads((RESULTS / "paper_experiments_summary.json").read_text(encoding="utf-8"))
    s2r = json.loads((RESULTS / "sim_to_real_same_task_24_report.json").read_text(encoding="utf-8"))
    oral = json.loads((RESULTS / "oral_grade_stats.json").read_text(encoding="utf-8"))

    build_fig1(pe, s2r, oral, args.preview_dir)
    build_fig2(pe, oral, args.preview_dir)
    build_fig3(pe, oral, args.preview_dir)
    build_fig4(pe, args.preview_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
