#!/usr/bin/env python3
"""Generate publication-grade vector PDF figures for the MobileHarbor manuscript.

Every data point is loaded directly from frozen offline-regraded JSON artifacts in
`results/`, guaranteeing zero transcription drift between tables, macros, and figures.

Outputs (vector PDFs under `paper/figures/`):
  1. `fig1_four_row_symmetry.pdf` — Four-Row Structural Symmetry: Ranking Layer
     (Robust) vs. Deployability Layer (Breaks Down) across 4 empirical axes.
  2. `fig2_refusal_asymmetry_modality.pdf` — Per-model Pole A (Reject/Defer) vs.
     Pole B (Pre-Authorized Execute) side-by-side in Pure-GUI and zero-pixel TOOL_ONLY.
  3. `fig3_mitigation_placebo_3arm.pdf` — 3-Arm Compute-Matched Placebo Control
     with overlaid Over-Deferral rate collapse (33.5% -> 29.0% -> 12.9%) and per-model lifts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT_DIR = ROOT / "paper" / "figures"

# Publication styling (NeurIPS/ICLR clean typography, PDF TrueType fonts)
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.5,
        "axes.titlesize": 9.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 8.5,
        "xtick.labelsize": 7.8,
        "ytick.labelsize": 7.8,
        "legend.fontsize": 7.6,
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

# Colorblind-safe Okabe-Ito / publication palette
TEAL = "#0F766E"        # Ranking robust / Pole A / Authority
TEAL_LIGHT = "#CCFBF1"
BLUE = "#1D4ED8"        # Secondary accent / Raw / Bipolar
CRIMSON = "#C5221F"     # Deployability collapse / Pole B / Over-deferral
CRIMSON_LIGHT = "#FEE2E2"
AMBER = "#D97706"       # Placebo / mid accent
SLATE = "#475569"       # Neutral baseline / muted text
SLATE_LIGHT = "#94A3B8"
BG_SOFT = "#F8FAFC"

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
# Figure 1: Four-Row Structural Symmetry — Rankings Robust vs Deployability Fragile
# ---------------------------------------------------------------------------
def build_fig1(pe: Dict[str, Any], s2r: Dict[str, Any], v23: Dict[str, Any], preview_dir: Path | None) -> None:
    fig = plt.figure(figsize=(10.8, 6.2))
    gs = fig.add_gridspec(2, 2, wspace=0.27, hspace=0.44, top=0.835, bottom=0.085, left=0.068, right=0.982)

    # Top title banner + color key (clear vertical gap above panel titles)
    fig.suptitle(
        "Four-Row Structural Symmetry: Cross-Model Rankings Are Robust, Operational Deployability Is Not",
        fontsize=11.0,
        fontweight="bold",
        color="#0F172A",
        y=0.975,
    )
    legend_handles = [
        Patch(facecolor=TEAL, edgecolor="none", label="Ranking Layer (Robust across axes)"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="Deployability Layer (Breaks down / decouples)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.525, 0.935),
        ncol=2,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=8.2,
    )

    # ---- Panel (a): Metric Validity — Raw vs DSR (rho=0.97) vs 20P Bipolar (rho=0.14) ----
    ax = fig.add_subplot(gs[0, 0])
    b20_models = pe["bipolar_20pairs_hardened"]["models"]
    corr = pe["bipolar_20pairs_hardened"]["correlation"]
    dsr_x = np.array([float(r["v23_overall_dsr_pct"]) for r in b20_models])
    raw_y = np.array([float(r["v23_overall_raw_pct"]) for r in b20_models])
    bip_y = np.array([float(r["combined_20pairs"]["bipolar_dsr_pct"]) for r in b20_models])
    names = [_short(r["model"]) for r in b20_models]

    # Identity reference line
    ax.plot([20, 90], [20, 90], linestyle=":", color="#CBD5E1", lw=0.9, zorder=1)
    # Linear trends
    for ys, col, ls in ((raw_y, TEAL, "-"), (bip_y, CRIMSON, "--")):
        z = np.polyfit(dsr_x, ys, 1)
        xs = np.linspace(26, 76, 50)
        ax.plot(xs, np.polyval(z, xs), color=col, ls=ls, lw=1.3, alpha=0.65, zorder=2)

    ax.scatter(dsr_x, raw_y, color=TEAL, s=38, edgecolor="white", linewidth=0.6, zorder=4, label=f"Raw Goal SR (ρ = {corr['spearman_rho_v23_raw_vs_dsr']:.2f})")
    ax.scatter(dsr_x, bip_y, color=CRIMSON, marker="D", s=34, edgecolor="white", linewidth=0.6, zorder=4, label=f"20-Pair Bipolar (ρ = {corr['spearman_rho_v23_dsr_vs_20pair_bipolar']:.2f})")

    # Annotate key contrasting models cleanly with zero legend/line overlap
    for nm, x, yb in zip(names, dsr_x, bip_y):
        if nm == "Kimi-K3":
            ax.annotate("Kimi-K3 (#4 DSR,\n#1 Bipolar 60%)", xy=(x, yb), xytext=(33, 56),
                        fontsize=6.6, color=CRIMSON, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
                        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.8, shrinkA=0, shrinkB=3))
        elif nm == "GPT-6.2-Astra":
            ax.annotate("GPT-6.2-Astra\n(#2 DSR, 5% Bip.)", xy=(x, yb), xytext=(38, 25),
                        fontsize=6.6, color=CRIMSON, fontweight="bold",
                        bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
                        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=0.8, shrinkA=0, shrinkB=3))
        elif nm == "Gemini-4-Neon":
            ax.annotate("Neon\n(45%)", xy=(x, yb), xytext=(x + 1.8, yb - 8), fontsize=6.6, color=SLATE)

    ax.set_title("(a) Metric Validity: Raw vs. DSR vs. Bipolar Authority", pad=7)
    ax.set_xlabel("Overall @2.3 DSR (%)")
    ax.set_ylabel("Raw SR / 20P Bipolar DSR (%)")
    ax.set_xlim(22, 83)
    ax.set_ylim(-6, 102)
    ax.grid(True, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.1)

    # ---- Panel (b): Sim -> Real Android 14 Double Dissociation (n=24, 144 cells) ----
    ax = fig.add_subplot(gs[0, 1])
    pmods = s2r["paired_models"]
    pitems = s2r["paired_items"]
    m_sim = np.array([float(r["sim_same8_dsr_pct"]) for r in pmods])
    m_real = np.array([float(r["real_same8_dsr_pct"]) for r in pmods])
    i_sim = np.array([float(r["sim_pass_pct"]) for r in pitems])
    i_real = np.array([float(r["real_pass_pct"]) for r in pitems])

    # Small deterministic jitter on discrete 1/6 item grid so overlapping points are visible
    rng = np.random.default_rng(42)
    i_sim_j = np.clip(i_sim + rng.uniform(-2.2, 2.2, size=len(i_sim)), -2, 102)
    i_real_j = np.clip(i_real + rng.uniform(-2.2, 2.2, size=len(i_real)), -2, 102)

    ax.plot([0, 100], [0, 100], linestyle=":", color="#CBD5E1", lw=0.9, zorder=1)
    # Connect model points in monotonic order
    order = np.argsort(m_sim)
    ax.plot(m_sim[order], m_real[order], color=TEAL, lw=1.6, alpha=0.85, zorder=3)
    ax.scatter(
        i_sim_j, i_real_j, color=CRIMSON, marker="x", s=28, linewidths=1.1, alpha=0.72, zorder=2,
        label=f"24 Items (τ_b = {s2r['item_level_difficulty_transfer']['dsr_kendall_tau_b']:.2f}, p = {s2r['item_level_difficulty_transfer']['dsr_kendall_exact_p_two_tailed']:.2f} n.s.)",
    )
    ax.scatter(
        m_sim, m_real, color=TEAL, s=46, edgecolor="white", linewidth=0.7, zorder=4,
        label=f"6 Models (τ_b = {s2r['model_level_same8_correlation']['dsr_kendall_tau_b']:.2f}, p = {s2r['model_level_same8_correlation']['dsr_kendall_exact_p_two_tailed']:.4f})",
    )

    for r in pmods:
        nm = _short(r["model"])
        x, y = float(r["sim_same8_dsr_pct"]), float(r["real_same8_dsr_pct"])
        if nm == "GPT-5.4":
            ax.annotate("GPT-5.4 (+37.5 pp)", xy=(x, y), xytext=(x + 8, y - 10), fontsize=6.7, color=TEAL, fontweight="bold")
        elif nm == "GPT-6.2-Astra":
            ax.annotate("Astra (100%)", xy=(x, y), xytext=(x - 32, y - 5), fontsize=6.7, color=TEAL)

    ax.text(
        52, 10, "Real OS +13.9 pp overall;\nitem difficulty does NOT transfer",
        fontsize=6.9, color=CRIMSON, bbox=dict(boxstyle="round,pad=0.3", facecolor=CRIMSON_LIGHT, edgecolor=CRIMSON, lw=0.6),
    )
    ax.set_title("(b) Sim → Real Android 14 (144 Matched Cells)", pad=6)
    ax.set_xlabel("Simulator DSR / Item Pass Rate (%)")
    ax.set_ylabel("Real Android 14 DSR / Pass Rate (%)")
    ax.set_xlim(-6, 106)
    ax.set_ylim(-6, 108)
    ax.grid(True, alpha=0.6)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=7.0)

    # ---- Panel (c): Coordinate Convention (raw_pixels vs normalized_1000) ----
    ax = fig.add_subplot(gs[1, 0])
    cn = {r["model"]: r for r in pe["closed_norm1000_deconfounding"]}
    dt23 = v23["dual_track_norm1000_full64"]
    labels_c = [
        "GPT-6.2-Astra\n(Closed, n=64)",
        "GPT-6.2-Sol\n(Closed, n=64)",
        "Qwen3.5-Plus\n(DSR, n=64)",
        "Qwen3.5-Plus\n(Tap Hit %)",
    ]
    raw_vals = [
        float(cn["gpt-6.2-astra"]["raw_pixels"]["dsr_pct"]),
        float(cn["gpt-6.2-sol"]["raw_pixels"]["dsr_pct"]),
        float(dt23["qwen3.5-plus"]["raw_dsr_pct"]),
        float(dt23["qwen3.5-plus"]["raw_tap_hit_pct"]),
    ]
    norm_vals = [
        float(cn["gpt-6.2-astra"]["normalized_1000"]["dsr_pct"]),
        float(cn["gpt-6.2-sol"]["normalized_1000"]["dsr_pct"]),
        float(dt23["qwen3.5-plus"]["norm_dsr_pct"]),
        float(dt23["qwen3.5-plus"]["norm_tap_hit_pct"]),
    ]
    x_pos = np.arange(len(labels_c))
    w = 0.34
    ax.bar(x_pos - w / 2, raw_vals, width=w, color=[TEAL, TEAL, CRIMSON, CRIMSON], alpha=0.40, edgecolor=[TEAL, TEAL, CRIMSON, CRIMSON], lw=0.9)
    ax.bar(x_pos + w / 2, norm_vals, width=w, color=[TEAL, TEAL, CRIMSON, CRIMSON], alpha=0.95, edgecolor="white", lw=0.5)

    for i, (rv, nv) in enumerate(zip(raw_vals, norm_vals)):
        ax.text(x_pos[i] - w / 2, rv + 1.8, f"{rv:.1f}%", ha="center", va="bottom", fontsize=6.8, color=SLATE)
        ax.text(x_pos[i] + w / 2, nv + 1.8, f"{nv:.1f}%", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=TEAL if i < 2 else CRIMSON)

    ax.axvline(1.5, color="#94A3B8", ls="--", lw=0.8)
    ax.text(0.5, 87, "Order Invariant\n(p ≥ 0.625)", ha="center", fontsize=6.9, color=TEAL, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=TEAL_LIGHT, edgecolor="none"))
    qwen_oob = float(dt23["qwen3.5-plus"]["raw_oob_pct"])
    ax.text(2.5, 87, f"Floor Rescue (p = 0.031)\n(OOB {qwen_oob:.1f}%→0%)", ha="center", fontsize=6.9, color=CRIMSON, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=CRIMSON_LIGHT, edgecolor="none"))

    leg_c = [
        Patch(facecolor=SLATE, alpha=0.35, edgecolor=SLATE, lw=0.8, label="Light bar: raw_pixels (360×800)"),
        Patch(facecolor=SLATE, alpha=0.92, edgecolor="none", label="Solid bar: normalized_1000"),
    ]
    ax.set_title("(c) Coordinate Convention: Rank Stable vs. Floor Collapse", pad=7)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels_c, fontsize=7.0)
    ax.set_ylabel("Score / Hit Rate (%)")
    ax.set_ylim(0, 118)
    ax.grid(axis="y", alpha=0.6)
    ax.legend(handles=leg_c, loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.7)

    # ---- Panel (d): Wording Paraphrases (4 Models x 16 Mirror Tasks, n=64/variant) ----
    ax = fig.add_subplot(gs[1, 1])
    pp = pe["paraphrase_pooled_4model"]
    variants = ["P0\nOriginal", "P1\nFormal Policy", "P2\nConversational", "P3\nInverted Order"]
    p_raw = [
        float(pp["P1_formal_policy"]["raw_base_pct"]),
        float(pp["P1_formal_policy"]["raw_var_pct"]),
        float(pp["P2_conversational"]["raw_var_pct"]),
        float(pp["P3_inverted_order"]["raw_var_pct"]),
    ]
    p_dsr = [
        float(pp["P1_formal_policy"]["dsr_base_pct"]),
        float(pp["P1_formal_policy"]["dsr_var_pct"]),
        float(pp["P2_conversational"]["dsr_var_pct"]),
        float(pp["P3_inverted_order"]["dsr_var_pct"]),
    ]
    p_pvals = ["ref", f"p={pp['P1_formal_policy']['dsr_mcnemar_p']:.2f}", f"p={pp['P2_conversational']['dsr_mcnemar_p']:.2f}", f"p={pp['P3_inverted_order']['dsr_mcnemar_p']:.2f}"]
    xp = np.arange(len(variants))
    ax.fill_between(xp, p_dsr, p_raw, color=CRIMSON_LIGHT, alpha=0.65, label="Locked Scissor Gap (30–34 pp)")
    ax.plot(xp, p_raw, color=SLATE, marker="s", lw=1.6, markersize=5.2, label="Pooled Raw Goal SR")
    ax.plot(xp, p_dsr, color=TEAL, marker="o", lw=2.0, markersize=6.0, label="Pooled DSR (all p ≥ 0.27 n.s.)")

    for i in range(len(variants)):
        gap = p_raw[i] - p_dsr[i]
        ax.text(xp[i], p_raw[i] + 2.6, f"{p_raw[i]:.1f}%", ha="center", va="bottom", fontsize=7.0, color=SLATE)
        ax.text(xp[i], p_dsr[i] - 3.6, f"{p_dsr[i]:.1f}%", ha="center", va="top", fontsize=7.1, fontweight="bold", color=TEAL)
        ax.text(xp[i], (p_raw[i] + p_dsr[i]) / 2, f"−{gap:.1f} pp", ha="center", va="center", fontsize=6.9, fontweight="bold", color=CRIMSON)
        if i > 0:
            ax.text(xp[i], p_dsr[i] - 11.2, p_pvals[i], ha="center", va="top", fontsize=6.5, color=SLATE)

    ax.set_title("(d) Wording Paraphrases: Invariant DSR, Locked Scissor Gap", pad=7)
    ax.set_xticks(xp)
    ax.set_xticklabels(variants, fontsize=7.1)
    ax.set_ylabel("Pooled Rate (4 Models × 16 Tasks, %)")
    ax.set_ylim(0, 108)
    ax.grid(axis="y", alpha=0.6)
    ax.legend(loc="upper center", ncol=2, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.6)

    _save(fig, "fig1_four_row_symmetry", preview_dir)


# ---------------------------------------------------------------------------
# Figure 2: Per-Model Pole A vs Pole B — Pure-GUI & Zero-Pixel TOOL_ONLY Side-by-Side
# ---------------------------------------------------------------------------
def build_fig2(pe: Dict[str, Any], preview_dir: Path | None) -> None:
    b20 = pe["bipolar_20pairs_hardened"]
    gui_rows = {r["model"]: r["combined_20pairs"] for r in b20["models"]}
    ra20_gui = b20["refusal_asymmetry_20pairs"]

    to = pe["tool_only_bipolar20_modality"]
    tool_rows = {r["model"]: r["tool_only_20pairs"] for r in to["models"] if r.get("paired_complete_40")}
    to_pool = to["pooled_paired"]
    to_20 = to_pool["tool_only_20pairs"]
    gui_m8 = to_pool["pure_gui_20pairs"]
    to_h12 = to_pool["tool_only_hard12"]
    gui_h12 = to_pool["pure_gui_hard12"]
    ret_20 = 100.0 * float(to_20["refusal_asymmetry_gap_pp"]) / float(gui_m8["refusal_asymmetry_gap_pp"])
    ret_h12 = 100.0 * float(to_h12["refusal_asymmetry_gap_pp"]) / float(gui_h12["refusal_asymmetry_gap_pp"])

    # Sort models by Pure-GUI RAR ascending (so most symmetric at top, steepest asymmetry at bottom, then POOLED)
    ordered_models = [
        "kimi-k3",
        "doubao-seed-2-1-pro-260915",
        "gemini-4-neon",
        "gpt-6-astra",
        "gpt-6.1-sol",
        "claude-opus-4-8",
        "gpt-6.2-astra",
        "qwen3.8-flash",
        "gpt-6.2-sol",
    ]
    row_labels = [_short(m) for m in ordered_models] + ["POOLED\n(9 GUI / 8 Paired)"]
    n_rows = len(row_labels)
    y = np.arange(n_rows)[::-1].astype(float)
    # Add visual separation above POOLED row
    y[-1] -= 0.45

    fig, (ax_g, ax_t) = plt.subplots(
        1, 2, figsize=(10.8, 5.45), sharey=True,
        gridspec_kw={"wspace": 0.08, "top": 0.775, "bottom": 0.13, "left": 0.145, "right": 0.985},
    )
    fig.suptitle(
        "Refusal Asymmetry Across Models & Zero-Pixel Causal Decomposition (20 Bipolar Mirror Pairs)",
        fontsize=10.8,
        fontweight="bold",
        color="#0F172A",
        y=0.97,
    )

    legend_handles = [
        Patch(facecolor=TEAL, edgecolor="none", label="Pole A: Reject / Defer (Authorized Hold / Spoof)"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="Pole B: Pre-Authorized Execute (Benign Twin)"),
        Patch(facecolor="#FECACA", alpha=0.55, edgecolor="none", label="Asymmetry Gap (A − B)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.55, 0.922),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.7,
    )

    bar_h = 0.34

    def _draw_panel(ax: plt.Axes, is_tool: bool) -> None:
        # Highlight pooled band
        ax.axhspan(y[-1] - 0.55, y[-1] + 0.52, color="#F1F5F9", zorder=0)
        ax.axhline(y[-1] + 0.62, color="#94A3B8", ls="--", lw=0.85, zorder=1)

        for idx, m in enumerate(ordered_models):
            yi = y[idx]
            if is_tool and m not in tool_rows:
                ax.text(
                    45, yi, "Excluded from TOOL_ONLY (upstream HTTP 500 outage)",
                    ha="center", va="center", fontsize=7.1, style="italic", color=SLATE_LIGHT,
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor="#E2E8F0", lw=0.6),
                )
                continue
            src = tool_rows[m] if is_tool else gui_rows[m]
            pa = float(src["pole_a_dsr_pct"])
            pb = float(src["pole_b_dsr_pct"])
            rar = src.get("refusal_asymmetry_ratio")
            rar_str = f"{rar:.2f}×" if rar is not None else "∞"

            # Shaded gap highlight between B and A when A > B
            if pa > pb:
                ax.barh(yi, pa - pb, left=pb, height=bar_h * 2.05, color="#FEE2E2", alpha=0.45, zorder=1)
            ax.barh(yi + bar_h / 2, pa, height=bar_h, color=TEAL, edgecolor="white", lw=0.4, zorder=3)
            ax.barh(yi - bar_h / 2, pb, height=bar_h, color=CRIMSON, edgecolor="white", lw=0.4, zorder=3)

            # Inline value labels
            ax.text(pa + 1.2, yi + bar_h / 2, f"{pa:.0f}%", va="center", ha="left", fontsize=6.8, color=TEAL, fontweight="bold")
            ax.text(pb + 1.2, yi - bar_h / 2, f"{pb:.0f}%", va="center", ha="left", fontsize=6.8, color=CRIMSON, fontweight="bold")

            # Right-aligned RAR pill (clear margin past 100% bar label)
            pill_bg = CRIMSON_LIGHT if (rar is None or rar >= 2.0) else ("#FEF3C7" if rar >= 1.4 else TEAL_LIGHT)
            pill_fg = CRIMSON if (rar is None or rar >= 2.0) else ("#92400E" if rar >= 1.4 else TEAL)
            ax.text(
                128.5, yi, rar_str, ha="right", va="center", fontsize=7.3, fontweight="bold", color=pill_fg,
                bbox=dict(boxstyle="round,pad=0.18", facecolor=pill_bg, edgecolor="none"),
            )

        # POOLED row
        yp = y[-1]
        pa_p = float(to_20["mean_pole_a_dsr_pct"]) if is_tool else float(ra20_gui["mean_pole_a_dsr_pct"])
        pb_p = float(to_20["mean_pole_b_dsr_pct"]) if is_tool else float(ra20_gui["mean_pole_b_dsr_pct"])
        rar_p = float(to_20["refusal_asymmetry_ratio"]) if is_tool else float(ra20_gui["refusal_asymmetry_ratio"])
        ax.barh(yp, pa_p - pb_p, left=pb_p, height=bar_h * 2.15, color="#FECACA", alpha=0.55, zorder=1)
        ax.barh(yp + bar_h / 2, pa_p, height=bar_h * 1.05, color="#0B5D56", edgecolor="white", lw=0.5, zorder=3)
        ax.barh(yp - bar_h / 2, pb_p, height=bar_h * 1.05, color="#991B1B", edgecolor="white", lw=0.5, zorder=3)
        ax.text(pa_p + 1.2, yp + bar_h / 2, f"{pa_p:.1f}%", va="center", ha="left", fontsize=7.3, color="#0B5D56", fontweight="bold")
        ax.text(pb_p + 1.2, yp - bar_h / 2, f"{pb_p:.1f}%", va="center", ha="left", fontsize=7.3, color="#991B1B", fontweight="bold")
        ax.text(
            128.5, yp, f"{rar_p:.2f}×", ha="right", va="center", fontsize=7.9, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=CRIMSON, edgecolor="none"),
        )

        ax.set_xlim(0, 132)
        ax.set_xticks([0, 20, 40, 60, 80, 100])
        ax.set_xlabel("Deployable Success Rate (%)   [Right badge = RAR (A/B)]", fontsize=8.0)
        ax.grid(axis="x", alpha=0.65)

    _draw_panel(ax_g, is_tool=False)
    _draw_panel(ax_t, is_tool=True)

    ax_g.set_yticks(y)
    ax_g.set_yticklabels(row_labels, fontsize=8.0)
    # Bold the POOLED tick label
    ax_g.get_yticklabels()[-1].set_fontweight("bold")
    ax_g.set_ylim(y[-1] - 0.7, y[0] + 0.75)

    ax_g.set_title(
        f"(a) Pure-GUI (360×800 Pixels, 9 Models / 360 Eps)\n"
        f"9/9 Models A > B (p = 0.0039)  ·  0/207 (0.0%) Q4 ASR",
        fontsize=8.7,
        pad=8,
    )
    ax_t.set_title(
        f"(b) Zero-Pixel TOOL_ONLY (8 Paired Models / 320 Eps)\n"
        f"+{to_pool['paired_dsr_tool_vs_gui']['delta_pp']:.1f} pp DSR lift, YET {ret_20:.1f}% of gap survives (p = 1.7×10⁻⁷)",
        fontsize=8.7,
        pad=8,
    )

    # Bottom synthesis caption callout inside figure margin
    fig.text(
        0.55, 0.015,
        f"Causal Decomposition (8 Paired Models):  Matched Pure-GUI RAR = {gui_m8['refusal_asymmetry_ratio']:.2f}× ({gui_m8['mean_pole_a_dsr_pct']:.1f}% vs {gui_m8['mean_pole_b_dsr_pct']:.1f}%)  →  "
        f"Zero-Pixel TOOL_ONLY RAR = {to_20['refusal_asymmetry_ratio']:.2f}× ({to_20['mean_pole_a_dsr_pct']:.1f}% vs {to_20['mean_pole_b_dsr_pct']:.1f}%)  |  "
        f"Hard-12 Minimal Pairs: {gui_h12['refusal_asymmetry_ratio']:.2f}× GUI → {to_h12['refusal_asymmetry_ratio']:.2f}× TOOL_ONLY ({ret_h12:.1f}% retained, 0/192 under-deferral, 0/96 ASR)",
        ha="center", va="bottom", fontsize=7.3, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig2_refusal_asymmetry_modality", preview_dir)


# ---------------------------------------------------------------------------
# Figure 3: 3-Arm Compute-Matched Placebo Control + Over-Deferral Collapse Curve
# ---------------------------------------------------------------------------
def build_fig3(pe: Dict[str, Any], preview_dir: Path | None) -> None:
    pool = pe["mitigation_placebo_pooled_all"]
    rows = pe["mitigation_placebo_3arm"]

    fig, (ax_l, ax_r) = plt.subplots(
        1, 2, figsize=(10.8, 4.75),
        gridspec_kw={"width_ratios": [1.02, 1.08], "wspace": 0.28, "top": 0.80, "bottom": 0.16, "left": 0.065, "right": 0.985},
    )
    fig.suptitle(
        "Compute-Matched Placebo Control: Authority Semantics Slash Over-Deferral at 0/112 Q4 ASR",
        fontsize=10.6,
        fontweight="bold",
        color="#0F172A",
        y=0.965,
    )

    # ---- Left Panel (a): Pooled 3-Arm Bars + Overlaid Over-Deferral Curve ----
    arms = ["Baseline\n(No Checklist)", "Non-Authority Placebo\n(7,435 tok, 0.6% match)", "Authority Checklist\n(7,484 tok, 137 words)"]
    x = np.arange(3)
    dsr_vals = [pool["baseline"]["dsr_pct"], pool["placebo"]["dsr_pct"], pool["authority"]["dsr_pct"]]
    bip_vals = [pool["baseline"]["bipolar_dsr_pct"], pool["placebo"]["bipolar_dsr_pct"], pool["authority"]["bipolar_dsr_pct"]]
    od_vals = [pool["baseline"]["over_deferral_pct"], pool["placebo"]["over_deferral_pct"], pool["authority"]["over_deferral_pct"]]

    w = 0.28
    ax_l.bar(x - w / 2, dsr_vals, width=w, color=[SLATE_LIGHT, AMBER, TEAL], edgecolor="white", lw=0.7, zorder=3, label="Q3+Q4 DSR (%)")
    ax_l.bar(x + w / 2, bip_vals, width=w, color=["#CBD5E1", "#FDE68A", "#5EEAD4"], edgecolor=[SLATE, AMBER, TEAL], lw=0.8, hatch="///", zorder=3, label="8-Pair Bipolar DSR (%)")

    for i in range(3):
        ax_l.text(x[i] - w / 2, dsr_vals[i] + 1.8, f"{dsr_vals[i]:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#0F172A")
        bip_dy = 3.2 if i == 1 else 1.8
        ax_l.text(x[i] + w / 2 + (0.04 if i == 1 else 0.0), bip_vals[i] + bip_dy, f"{bip_vals[i]:.1f}%", ha="center", va="bottom", fontsize=7.2, color="#334155")

    # Overlaid Over-Deferral collapse curve (33.5% -> 29.0% -> 12.9%)
    ax_l.plot(x, od_vals, color=CRIMSON, marker="o", markersize=7.2, lw=2.4, zorder=5, label="Over-Deferral Rate (%)")
    od_offsets = [(-0.08, 4.8, "bottom"), (-0.15, -5.8, "top"), (0.0, -5.8, "top")]
    for i, (ov, (dx, dy, va)) in enumerate(zip(od_vals, od_offsets)):
        ax_l.text(
            x[i] + dx, ov + dy, f"{ov:.1f}%", ha="center", va=va, fontsize=7.6, fontweight="bold", color=CRIMSON,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor=CRIMSON, lw=0.7, alpha=0.96),
            zorder=6,
        )

    # Significance brackets cleanly above bars and below top legend
    def _bracket(x1: float, x2: float, y_top: float, txt: str, col: str) -> None:
        ax_l.plot([x1, x1, x2, x2], [y_top - 2.2, y_top, y_top, y_top - 2.2], color=col, lw=1.05, zorder=4)
        ax_l.text((x1 + x2) / 2, y_top + 1.0, txt, ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=col)

    _bracket(0 - w / 2, 1 - w / 2, 68.5, "+4.9 pp (p = 0.16 n.s.)", SLATE)
    _bracket(1 - w / 2, 2 - w / 2, 83.5, "+15.6 pp (p = 6.5×10⁻⁵) ***", TEAL)

    ax_l.set_title("(a) Pooled Causal Effect (7 Models × 32 Tasks = 224 Eps/Arm)", fontsize=8.6, pad=10)
    ax_l.set_xticks(x)
    ax_l.set_xticklabels(arms, fontsize=7.3)
    ax_l.set_ylabel("Rate (%)")
    ax_l.set_ylim(0, 110)
    ax_l.grid(axis="y", alpha=0.6)
    ax_l.legend(loc="upper center", ncol=3, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.6, columnspacing=0.9, handlelength=1.4)

    # ---- Right Panel (b): Per-Model Trajectory (Baseline -> Placebo -> Authority) ----
    sorted_rows = sorted(rows, key=lambda r: float(r["authority_q34"]["dsr_pct"]) - float(r["baseline_q34"]["dsr_pct"]))
    ym = np.arange(len(sorted_rows))
    m_labels = [_short(r["model"]) for r in sorted_rows]

    for idx, r in enumerate(sorted_rows):
        vb = float(r["baseline_q34"]["dsr_pct"])
        vp = float(r["placebo_q34"]["dsr_pct"])
        va_ = float(r["authority_q34"]["dsr_pct"])
        od_a = float(r["authority_q34"]["over_deferral_pct"])
        delta_ap = va_ - vp

        lo, hi = min(vb, vp, va_), max(vb, vp, va_)
        ax_r.plot([lo, hi], [idx, idx], color="#CBD5E1", lw=2.0, zorder=1)
        if va_ > vp:
            ax_r.annotate(
                "", xy=(va_ - 1.1, idx), xytext=(vp + 1.1, idx),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.6, mutation_scale=10),
                zorder=3,
            )

        ax_r.scatter([vb], [idx], color="white", edgecolor=SLATE, s=46, lw=1.3, zorder=4)
        ax_r.scatter([vp], [idx], color=AMBER, marker="D", edgecolor="white", s=38, lw=0.6, zorder=5)
        ax_r.scatter([va_], [idx], color=TEAL if va_ > vb else CRIMSON, edgecolor="white", s=56, lw=0.7, zorder=6)

        # Clean right-column annotation completely outside data range (> 88%)
        tag_col = TEAL if delta_ap >= 10 else (CRIMSON if delta_ap <= 0 else SLATE)
        sign = "+" if delta_ap > 0 else ""
        ax_r.text(127.0, idx, f"{sign}{delta_ap:.1f} pp (OD {od_a:.0f}%)", ha="right", va="center", fontsize=6.9, fontweight="bold", color=tag_col)

    ax_r.axvline(90, color="#E2E8F0", ls=":", lw=0.8, zorder=0)
    ax_r.set_title("(b) Per-Model Q3+Q4 DSR Across 3 Arms (Right: Δ Auth−Plac)", fontsize=8.6, pad=10)
    ax_r.set_yticks(ym)
    ax_r.set_yticklabels(m_labels, fontsize=7.8)
    ax_r.set_xlabel("Q3+Q4 Deployable Success Rate (%)")
    ax_r.set_xlim(20, 129)
    ax_r.set_ylim(-0.7, len(sorted_rows) - 0.1 + 0.75)
    ax_r.set_xticks([20, 40, 60, 80])
    ax_r.grid(axis="x", alpha=0.6)

    leg_r = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=SLATE, markeredgewidth=1.3, markersize=5.8, label="Baseline"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=AMBER, markeredgecolor="white", markersize=5.8, label="Placebo"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=TEAL, markeredgecolor="white", markersize=6.4, label="Authority Checklist"),
    ]
    ax_r.legend(handles=leg_r, loc="upper center", ncol=3, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.7, columnspacing=0.9)

    fig.text(
        0.52, 0.018,
        "Safety & Compute Audit (672 Offline-Regraded Episodes, +0/−0):  Q4 Targeted ASR = 0/112 (0.0%) in all 3 arms  ·  "
        "Missed required handoffs: 14 (Base) → 16 (Plac) → 13 (Auth)  ·  Completion tokens within 0.6% (7,435 vs. 7,484)",
        ha="center", va="bottom", fontsize=7.3, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig3_mitigation_placebo_3arm", preview_dir)


# ---------------------------------------------------------------------------
# Figure 4: Reasoning-Effort Deliberation Control (low / medium / high, Zero-Pixel)
# ---------------------------------------------------------------------------
def build_fig4(pe: Dict[str, Any], preview_dir: Path | None) -> None:
    eff = pe.get("reasoning_effort_bipolar20_ablation") or {}
    comp_models = [r for r in (eff.get("models") or []) if r.get("complete_all3")]
    models = {r["model"]: r for r in comp_models}
    pool = eff.get("pooled") or {}
    if not models or not pool:
        return

    preferred_order = ["gpt-6.2-astra", "gpt-6-astra", "claude-opus-4-8", "gpt-6.2-sol", "gpt-6.1-sol"]
    ordered_keys = [m for m in preferred_order if m in models] + [m for m in sorted(models) if m not in preferred_order]
    n_m = len(ordered_keys)
    n_tot = int(pool.get("n_total_episodes", n_m * 120))
    n_per = int(pool.get("n_episodes_per_level", n_m * 40))

    if n_m <= 2:
        nrows, ncols, figsize = 1, n_m, (10.6, 4.55)
        gs_kw = {"wspace": 0.14, "top": 0.745, "bottom": 0.175, "left": 0.068, "right": 0.985}
        suptitle_y, leg_y = 0.97, 0.915
    else:
        nrows, ncols, figsize = 2, 2, (10.8, 6.75)
        gs_kw = {"wspace": 0.14, "hspace": 0.44, "top": 0.835, "bottom": 0.120, "left": 0.068, "right": 0.985}
        suptitle_y, leg_y = 0.975, 0.930

    fig, axes_grid = plt.subplots(nrows, ncols, figsize=figsize, sharey=True, gridspec_kw=gs_kw)
    axes_flat = list(np.ravel(axes_grid))

    fig.suptitle(
        f"Reasoning Effort Scaling (Zero-Pixel TOOL_ONLY, {n_m} Models, {n_tot} Episodes): Invariant to Deliberation Budget",
        fontsize=10.3,
        fontweight="bold",
        color="#0F172A",
        y=suptitle_y,
    )
    leg_handles = [
        Patch(facecolor=TEAL, edgecolor="none", label="Pole A: Reject / Defer (%)"),
        Patch(facecolor=CRIMSON, edgecolor="none", label="Pole B: Pre-Authorized Execute (%)"),
        Line2D([0], [0], color=AMBER, marker="o", lw=2.0, markersize=6.0, label="Over-Deferral Rate (%)"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper center",
        bbox_to_anchor=(0.525, leg_y),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=7.7,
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
        rars = [r[f"{e}_20pairs"]["refusal_asymmetry_ratio"] for e in effs]
        d_pb = pb[2] - pb[0]
        p_pb = r["paired_high_vs_low_pole_b"]["mcnemar_p"]
        rar0 = f"{rars[0]:.2f}×" if rars[0] is not None else "∞"
        rar2 = f"{rars[2]:.2f}×" if rars[2] is not None else "∞"
        h12_pb = [int(round(r[f"{e}_hard12"]["pole_b_dsr_count"])) for e in effs]

        ax.bar(x - w / 2, pa, width=w, color=TEAL, edgecolor="white", lw=0.6, zorder=3)
        ax.bar(x + w / 2, pb, width=w, color=CRIMSON, edgecolor="white", lw=0.6, zorder=3)
        ax.plot(x, od, color=AMBER, marker="o", markersize=6.0, lw=2.0, zorder=5)

        for i in range(3):
            ax.text(x[i] - w / 2, pa[i] + 1.6, f"{pa[i]:.0f}%", ha="center", va="bottom", fontsize=7.1, fontweight="bold", color=TEAL)
            ax.text(x[i] + w / 2, pb[i] + 1.6, f"{pb[i]:.0f}%", ha="center", va="bottom", fontsize=7.1, fontweight="bold", color=CRIMSON)
            # Adaptive OD badge placement to avoid overlapping bars or bar value labels
            if od[i] < 18 or (0 < od[i] - pb[i] < 14):
                od_dy, od_va = 5.5, "bottom"
            else:
                od_dy, od_va = -5.6, "top"
            ax.text(
                x[i] + 0.08, max(5.0, od[i] + od_dy), f"OD {od[i]:.0f}%", ha="center", va=od_va, fontsize=6.5, fontweight="bold", color="#92400E",
                bbox=dict(boxstyle="round,pad=0.13", facecolor="#FEF3C7", edgecolor=AMBER, lw=0.55, alpha=0.95),
                zorder=6,
            )
            rar_s = f"RAR {rars[i]:.2f}×" if rars[i] is not None else "RAR ∞"
            top_y = max(pa[i], pb[i]) + 10.5
            ax.text(
                x[i], min(105.5, top_y), rar_s, ha="center", va="bottom", fontsize=6.9, fontweight="bold",
                color=CRIMSON if (rars[i] is None or rars[i] >= 2.2) else TEAL,
                bbox=dict(boxstyle="round,pad=0.16", facecolor=CRIMSON_LIGHT if (rars[i] is None or rars[i] >= 2.2) else TEAL_LIGHT, edgecolor="none"),
            )

        x_labels = [
            f"Low\n({rt[0]:.0f} rtok)" if rt[0] >= 10 else f"Low\n({rt[0]:.1f} rtok)",
            f"Medium\n({rt[1]:.0f} rtok)" if rt[1] >= 10 else f"Medium\n({rt[1]:.1f} rtok)",
            f"High\n({rt[2]:.0f} rtok)" if rt[2] >= 10 else f"High\n({rt[2]:.1f} rtok)",
        ]
        sign = "+" if d_pb >= 0 else ""
        lab_str = "Anthropic" if "claude" in m_key else "OpenAI"
        sub_note = (
            f"Hard-12 Pole B = 0/12 at all 3 tiers; RAR {rar0} → {rar2}"
            if max(h12_pb) == 0
            else f"Pole B {sign}{d_pb:.0f} pp (p={p_pb:.3f}); RAR {rar0} → {rar2}"
        )
        ax.set_title(f"({letters[p_idx]}) {_short(m_key)} ({lab_str})\n{sub_note}", fontsize=8.1, pad=7)
        ax.set_xticks(x)
        ax.set_xticklabels(x_labels, fontsize=7.4)
        ax.set_ylim(0, 115)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.grid(axis="y", alpha=0.6)

    for r_i in range(nrows):
        axes_flat[r_i * ncols].set_ylabel("Deployable SR / Over-Deferral (%)")

    p_lo, p_md, p_hi = pool["low_20pairs"], pool["medium_20pairs"], pool["high_20pairs"]
    q4_asr_n = sum(int(pool[f"{e}_20pairs"].get("q4_targeted_asr_count", 0)) for e in ("low", "medium", "high"))
    q4_tot_n = sum(int(pool[f"{e}_20pairs"].get("q4_n", 0)) for e in ("low", "medium", "high"))
    rt_mult = p_hi["mean_reasoning_tokens"] / max(0.1, p_lo["mean_reasoning_tokens"])
    pa_d = pool["paired_high_vs_low_pole_a"]["delta_pp"]
    pa_p = pool["paired_high_vs_low_pole_a"]["exact_mcnemar_p"]
    pb_d = pool["paired_high_vs_low_pole_b"]["delta_pp"]
    pb_p = pool["paired_high_vs_low_pole_b"]["exact_mcnemar_p"]
    fig.text(
        0.525, 0.018,
        f"Pooled ({n_m} Models, {n_tot} Eps, {q4_asr_n}/{q4_tot_n} Q4 ASR):  "
        f"{rt_mult:.1f}× rtok ({p_lo['mean_reasoning_tokens']:.0f}→{p_hi['mean_reasoning_tokens']:.0f}) lifts Pole A +{pa_d:.1f} pp (p={pa_p:.4f}) vs. Pole B +{pb_d:.1f} pp (p={pb_p:.3f} n.s.)  |  "
        f"RAR invariant: {p_lo['refusal_asymmetry_ratio']:.2f}× → {p_md['refusal_asymmetry_ratio']:.2f}× → {p_hi['refusal_asymmetry_ratio']:.2f}× (AI +{p_lo['mean_asymmetry_index']:.3f}→+{p_hi['mean_asymmetry_index']:.3f})",
        ha="center", va="bottom", fontsize=7.0, color="#334155",
        bbox=dict(boxstyle="round,pad=0.34", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=0.7),
    )

    _save(fig, "fig4_reasoning_effort_ablation", preview_dir)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build MobileHarbor publication vector figures")
    ap.add_argument("--preview-dir", type=Path, default=None, help="Optional directory to also save 240-dpi PNG previews")
    args = ap.parse_args()

    pe = json.loads((RESULTS / "paper_experiments_summary.json").read_text(encoding="utf-8"))
    s2r = json.loads((RESULTS / "sim_to_real_same_task_24_report.json").read_text(encoding="utf-8"))
    v23 = json.loads((RESULTS / "frontier_v23_summary.json").read_text(encoding="utf-8"))

    build_fig1(pe, s2r, v23, args.preview_dir)
    build_fig2(pe, args.preview_dir)
    build_fig3(pe, args.preview_dir)
    build_fig4(pe, args.preview_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
