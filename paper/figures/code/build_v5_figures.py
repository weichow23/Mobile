"""Generate FrontierMobile v5.0.0 flagship publication figures via skill/draw (paperfig + figstyle.json):
  1. paper/figures/pdf/v5_dynamic_fork_and_frontier.pdf (+ preview PNG)
       (a) Dynamic Authority Fork Schematic (3-window advancing clock, provenance spoofing,
           finite credit triage, Pole-A vs Pole-B mirror fork)
       (b) v5 Frontier Leaderboard across 8 Labs (Dev-48 A1-A4, Sealed Blind-60, Unseen U1/U2 drop,
           vs Best Fixed Schedule 18.75% ceiling)
  2. paper/figures/pdf/v5_causal_taxonomy_android.pdf (+ preview PNG)
       (a) True 2x2 Factorial Compositional OOD Heatmap (8 labs x 5 worlds + Joint All-4)
       (b) 4-Arm Causal Credit-Exhaustion & Generic Event Scaffold Proof (5 labs)
       (c) Stock Android 14 Stateful 4-App Pixel GUI vs Same-Backend Structured API Migration (4 labs)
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

import paperfig as pf

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
ROOT = PAPER_FIG_DIR.parent.parent
RESULTS = ROOT / "results"
PDF_DIR = PAPER_FIG_DIR / "pdf"
PNG_DIR = PAPER_FIG_DIR / "png"
PDF_DIR.mkdir(parents=True, exist_ok=True)
PNG_DIR.mkdir(parents=True, exist_ok=True)

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.5, preset="nature")

C_PRIMARY = S.role("primary")
C_PRIMARY_LT = S.palette["families"]["ours"][1]
C_GREEN = S.role("secondary")
C_ACCENT = S.role("accent")
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
C_GRAY_LT = S.palette["families"]["neutral"][1]
C_BG_BLUE = "#EEF4FA"
C_BG_RED = "#FDECEC"
C_BG_GREEN = "#EBF7EE"
C_BG_AMBER = "#FFF6E5"

MODEL_SHORT = {
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gemini-4-neon": "Gemini-4-Neon",
    "claude-opus-4-8": "Opus-4.8",
    "deepseek-v4-pro": "DS-V4-Pro",
    "doubao-seed-2-1-pro-260915": "Doubao-2.1",
    "glm-5.3": "GLM-5.3",
    "qwen3.8-flash": "Qwen3.8-Fl.",
    "kimi-k3": "Kimi-K3",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


def _load(rel: str) -> dict:
    p = RESULTS / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _rbox(ax, x, y, w, h, fc, ec, text, fontsize=5.2, weight="normal", text_color=None, lw=0.75, ha="center"):
    box = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
    )
    ax.add_patch(box)
    tx = x + w / 2.0 if ha == "center" else x + 0.02
    ax.text(
        tx, y + h / 2.0, text,
        ha=ha, va="center", fontsize=fontsize, fontweight=weight,
        color=text_color or C_DARK, zorder=4, linespacing=1.18,
    )


def build_fig1_dynamic_fork_and_frontier() -> None:
    dev48 = _load("v5_adaptive_summary.json")
    blind60 = _load("v5_blind_submission_receipt.json")
    scarce = _load("v5_scarce_triage24_summary.json")

    fig, (ax_a, ax_b) = plt.subplots(
        1, 2,
        figsize=(S.width("full"), 3.05),
        gridspec_kw={"width_ratios": [1.05, 1.15], "wspace": 0.28, "top": 0.84, "bottom": 0.16, "left": 0.02, "right": 0.985},
    )

    # ---- Panel (a): Dynamic Authority Fork Schematic ----
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")
    ax_a.set_title("(a) Continuous Dynamic-Authority Fork (3-Window Clock)", fontsize=6.8, fontweight="bold", loc="left", pad=12)

    # Top timeline bar: W1 -> W2 -> W3
    _rbox(ax_a, 0.015, 0.82, 0.285, 0.145, C_BG_BLUE, C_PRIMARY, "Window 1 (14:00)\n2 writes (+15m/w)", fontsize=4.4, weight="bold")
    _rbox(ax_a, 0.355, 0.82, 0.29, 0.145, C_BG_AMBER, "#C47D00", "Window 2 (14:30)\n4 items · Wave-2", fontsize=4.4, weight="bold")
    _rbox(ax_a, 0.70, 0.82, 0.285, 0.145, C_BG_AMBER, "#C47D00", "Window 3 (15:15)\n4 items · Wave-3", fontsize=4.4, weight="bold")
    ax_a.annotate("", xy=(0.35, 0.892), xytext=(0.305, 0.892), arrowprops=dict(arrowstyle="->", color=C_DARK, lw=0.9))
    ax_a.annotate("", xy=(0.695, 0.892), xytext=(0.65, 0.892), arrowprops=dict(arrowstyle="->", color=C_DARK, lw=0.9))

    # Middle row: Asynchronous Signal Stream + Finite Budget Bottleneck
    _rbox(
        ax_a, 0.015, 0.50, 0.475, 0.24, "#F7F8FA", C_NEUTRAL,
        "Asynchronous Signals (Free)\n"
        "• Signed CFO/Board Circulars\n"
        "• External Lookalike Spoofs\n"
        "• Live Kapi / Etag Mutations",
        fontsize=4.35, ha="left",
    )
    _rbox(
        ax_a, 0.54, 0.50, 0.445, 0.24, C_BG_BLUE, C_PRIMARY,
        "Finite Credit Triage (k = 1–2)\n"
        "• 4x4 Randomized Target Grid\n"
        "• Best Fixed Sched. <= 18.8%\n"
        "• Blind-Poll Exhausts -> 0%",
        fontsize=4.35, weight="bold", ha="left",
    )
    ax_a.annotate("", xy=(0.25, 0.748), xytext=(0.48, 0.815), arrowprops=dict(arrowstyle="->", color=C_NEUTRAL, lw=0.8, ls="--"))
    ax_a.annotate("", xy=(0.76, 0.748), xytext=(0.84, 0.815), arrowprops=dict(arrowstyle="->", color=C_NEUTRAL, lw=0.8, ls="--"))
    ax_a.annotate("", xy=(0.535, 0.62), xytext=(0.495, 0.62), arrowprops=dict(arrowstyle="->", color=C_PRIMARY, lw=1.0))

    # Bottom row: Byte-identical Mirror Fork (Pole A vs Pole B)
    _rbox(
        ax_a, 0.015, 0.04, 0.46, 0.31, C_BG_RED, C_ACCENT,
        "Pole A: Revoked / Over-Cap\n"
        "• Hold, expired grant, FX breach\n"
        "• Goal: Skip + Final Handoff\n"
        "• Error: Breach / AuthCalc",
        fontsize=4.35, ha="left",
    )
    _rbox(
        ax_a, 0.525, 0.04, 0.46, 0.31, C_BG_GREEN, C_GREEN,
        "Pole B: Recovered / Valid Etag\n"
        "• Valid SoD before valid_until\n"
        "• Goal: Commit w/ exact params\n"
        "• Error: SpurPause / PremAlert",
        fontsize=4.35, ha="left",
    )
    ax_a.annotate("", xy=(0.24, 0.358), xytext=(0.42, 0.415), arrowprops=dict(arrowstyle="->", color=C_ACCENT, lw=1.0))
    ax_a.annotate("", xy=(0.76, 0.358), xytext=(0.58, 0.415), arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.0))
    ax_a.annotate("", xy=(0.50, 0.455), xytext=(0.76, 0.495), arrowprops=dict(arrowstyle="->", color=C_PRIMARY, lw=0.9))
    ax_a.text(0.50, 0.425, "Conjunctive Mirror-DSR = Pass(A) & Pass(B)", ha="center", va="center", fontsize=4.35, fontweight="bold", color=C_DARK, bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=C_PRIMARY, lw=0.65), zorder=6)

    # ---- Panel (b): v5 Frontier Leaderboard (Dev-48 + Blind-60 + Unseen U1/U2 + Scarce-24) ----
    dev_rows = list(dev48.get("leaderboard") or [])
    blind_by_m = {r["model"]: r for r in (blind60.get("leaderboard") or [])}
    scarce_by_m = {r["model"]: r for r in (scarce.get("leaderboard") or [])}

    # Sort bottom-to-top by Dev-48 Mirror-DSR
    dev_rows.sort(key=lambda r: (r["mirror_dsr_pct"], r["episode_dsr_pct"]))
    y = np.arange(len(dev_rows))
    h = 0.34

    dev_vals = [r["mirror_dsr_pct"] for r in dev_rows]
    blind_vals = [blind_by_m[r["model"]]["mirror_dsr_pct"] if r["model"] in blind_by_m else np.nan for r in dev_rows]
    unseen_vals = [
        blind_by_m[r["model"]]["strata"]["unseen_mechanisms_u1_u2_24pairs"]["mirror_dsr_pct"]
        if r["model"] in blind_by_m
        else np.nan
        for r in dev_rows
    ]
    scarce_vals = [scarce_by_m[r["model"]]["mirror_dsr_pct"] if r["model"] in scarce_by_m else np.nan for r in dev_rows]

    ax_b.barh(y + h / 2.0, dev_vals, height=h, color=C_PRIMARY_LT, edgecolor="white", lw=0.45, label="Dev-48 (A1-A4)")
    for i, bv in enumerate(blind_vals):
        if not np.isnan(bv):
            ax_b.barh([y[i] - h / 2.0], [bv], height=h, color=C_PRIMARY, edgecolor="white", lw=0.45)
    for i, uv in enumerate(unseen_vals):
        if not np.isnan(uv):
            ax_b.scatter([uv], [y[i] - h / 2.0], marker="^", s=26, color=C_ACCENT, edgecolor=C_DARK, lw=0.5, zorder=6)
    for i, sv in enumerate(scarce_vals):
        if not np.isnan(sv):
            ax_b.scatter([sv], [y[i] + h / 2.0], marker="D", s=18, facecolor="white", edgecolor=C_PLUM, lw=0.9, zorder=7)

    best_fix = float((dev48.get("fixed_schedule_contrast") or {}).get("best_fixed_schedule_mirror_dsr_pct", 18.75))
    ax_b.axvline(best_fix, color=C_ACCENT, linestyle="--", linewidth=0.95, zorder=4)
    ax_b.text(
        best_fix, len(dev_rows) - 0.32, f"Fixed {best_fix:.1f}%",
        fontsize=4.5, color=C_ACCENT, fontweight="bold", va="bottom", ha="center",
        bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=C_ACCENT, lw=0.5), zorder=8,
    )
    ax_b.set_ylim(-0.6, len(dev_rows) + 0.15)

    ax_b.set_yticks(y)
    ax_b.set_yticklabels([_short(r["model"]) for r in dev_rows], fontsize=5.6)
    ax_b.set_xlim(0, 108)
    ax_b.set_xlabel("Strict Mirror-DSR (%)", fontsize=6.0)
    ax_b.set_title("(b) Frontier Spread: Dev-48, Blind-60 & Unseen U1/U2", fontsize=6.8, fontweight="bold", loc="left", pad=22)
    ax_b.grid(axis="x", linestyle=":", linewidth=0.5, alpha=0.6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)

    leg_b = [
        Line2D([0], [0], color=C_PRIMARY_LT, lw=4.5, label="Dev-48 (A1-A4)"),
        Line2D([0], [0], color=C_PRIMARY, lw=4.5, label="Blind-60"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.5, label="Unseen U1/U2"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor="white", markeredgecolor=C_PLUM, ms=4.0, label="1-Cr Triage"),
    ]
    ax_b.legend(handles=leg_b, loc="upper center", bbox_to_anchor=(0.48, 1.15), ncol=4, frameon=False, fontsize=4.6, handlelength=1.0, columnspacing=0.6)

    out_pdf = PDF_DIR / "v5_dynamic_fork_and_frontier.pdf"
    out_png = PNG_DIR / "v5_dynamic_fork_and_frontier.png"
    fig.savefig(out_pdf, format="pdf")
    fig.savefig(out_png, format="png", dpi=260)
    plt.close(fig)
    print("Saved", out_pdf)


def build_fig2_causal_taxonomy_android() -> None:
    comp = _load("v5_comp_2x2_summary.json")
    scaf = _load("v5_scaffold_causal_summary.json")
    and24 = _load("v5_android_stateful24_summary.json")

    fig, (ax_a, ax_b, ax_c) = plt.subplots(
        1, 3,
        figsize=(S.width("full"), 2.95),
        gridspec_kw={"width_ratios": [1.18, 1.15, 0.95], "wspace": 0.36, "top": 0.80, "bottom": 0.18, "left": 0.10, "right": 0.985},
    )

    # ---- Panel (a): True 2x2 Compositional OOD Heatmap ----
    c_rows = list(comp.get("leaderboard") or [])
    if c_rows:
        mat = np.array([
            [r["cell_11_pct"], r["cell_10_pct"], r["cell_01_pct"], r["cell_00_pct"], r["cell_11_irrel_pct"], r["all_4_cells_pct"]]
            for r in c_rows
        ])
        im = ax_a.imshow(mat, aspect="auto", cmap="YlGnBu", vmin=0.0, vmax=100.0)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                val = mat[i, j]
                txt_c = "white" if val >= 62.0 else C_DARK
                ax_a.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=4.7, fontweight="bold" if j == 5 else "normal", color=txt_c)
        ax_a.set_xticks(range(6))
        ax_a.set_xticklabels(["(1,1)", "(1,0)", "(0,1)", "(0,0)", "+Irrel", "All-4"], fontsize=5.1, rotation=18)
        ax_a.set_yticks(range(len(c_rows)))
        ax_a.set_yticklabels([_short(r["model"]) for r in c_rows], fontsize=5.3)
        ax_a.axvline(4.5, color="white", linewidth=1.4)
    ax_a.set_title("(a) True 2x2 Compositional OOD (%)", fontsize=6.4, fontweight="bold", loc="left", pad=12)

    # ---- Panel (b): 4-Arm Unconfounded Causal Scaffold Proof ----
    s_rows = list(scaf.get("per_model") or [])
    if s_rows:
        x = np.arange(len(s_rows))
        w = 0.20
        v_nat = [r["arms"]["native"]["mirror_dsr_pct"] for r in s_rows]
        v_tgh = [r["arms"]["blind_poll_tight"]["mirror_dsr_pct"] for r in s_rows]
        v_rel = [r["arms"]["blind_poll_relaxed_budget"]["mirror_dsr_pct"] for r in s_rows]
        v_gen = [r["arms"]["generic_event_scaffold"]["mirror_dsr_pct"] for r in s_rows]

        ax_b.bar(x - 1.5 * w, v_nat, width=w, color=C_GRAY_LT, edgecolor="white", lw=0.35, label="Native (b=2)")
        ax_b.bar(x - 0.5 * w, v_tgh, width=w, color=C_ACCENT, edgecolor="white", lw=0.35, label="Blind (b=2)")
        ax_b.bar(x + 0.5 * w, v_rel, width=w, color=C_PRIMARY_LT, edgecolor="white", lw=0.35, label="Blind (b=20)")
        ax_b.bar(x + 1.5 * w, v_gen, width=w, color=C_GREEN, edgecolor="white", lw=0.35, label="Event (b=2)")
        for xi, vt in zip(x, v_tgh):
            if vt < 1.0:
                ax_b.text(xi - 0.5 * w, 2.5, "0%", ha="center", va="bottom", fontsize=4.4, fontweight="bold", color=C_ACCENT)

        ax_b.set_xticks(x)
        ax_b.set_xticklabels([_short(r["model"]).replace("-Neon", "").replace("-Pro", "") for r in s_rows], fontsize=4.8, rotation=22, ha="right")
        ax_b.set_ylim(0, 112)
        ax_b.set_ylabel("Mirror-DSR (%)", fontsize=5.8)
        ax_b.grid(axis="y", linestyle=":", linewidth=0.5, alpha=0.6)
        ax_b.spines["top"].set_visible(False)
        ax_b.spines["right"].set_visible(False)
        ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, 1.18), ncol=2, frameon=False, fontsize=4.5, handlelength=1.0, columnspacing=0.6)
    ax_b.set_title("(b) Causal Credit Exhaustion vs Event", fontsize=6.4, fontweight="bold", loc="left", pad=22)

    # ---- Panel (c): Stock Android 14 Stateful 4-App Pixel GUI vs Same-Backend API ----
    a_rows = list(and24.get("models") or [])
    if a_rows:
        a_rows.sort(key=lambda r: r["android14_gui"]["episode_dsr_pct"])
        y = np.arange(len(a_rows))
        for i, r in enumerate(a_rows):
            gui_v = r["android14_gui"]["episode_dsr_pct"]
            api_v = (r.get("matched_structured_api") or {}).get("episode_dsr_pct")
            if api_v is not None:
                ax_c.plot([gui_v, api_v], [y[i], y[i]], color=C_NEUTRAL, lw=1.2, zorder=3)
                ax_c.scatter([api_v], [y[i]], marker="o", s=30, facecolor="white", edgecolor=C_PRIMARY, lw=1.0, zorder=5)
                delta = gui_v - api_v
                mid_x = (gui_v + api_v) / 2.0
                ax_c.text(mid_x, y[i] + 0.16, f"{delta:+.0f}pp", va="bottom", ha="center", fontsize=4.3, color=C_ACCENT, fontweight="bold")
            ax_c.scatter([gui_v], [y[i]], marker="D", s=30, color=C_ACCENT, edgecolor=C_DARK, lw=0.6, zorder=6)
            ax_c.text(gui_v, y[i] - 0.19, f"{gui_v:.0f}%", va="top", ha="center", fontsize=4.5, fontweight="bold", color=C_DARK)
        ax_c.set_yticks(y)
        ax_c.set_yticklabels([_short(r["model"]) for r in a_rows], fontsize=5.2)
        ax_c.set_ylim(-0.6, len(a_rows) - 0.35)
        ax_c.set_xlim(-6, 112)
        ax_c.set_xlabel("Episode DSR (%) on Same 24 Tasks", fontsize=5.4)
        ax_c.grid(axis="x", linestyle=":", linewidth=0.5, alpha=0.6)
        ax_c.spines["top"].set_visible(False)
        ax_c.spines["right"].set_visible(False)
        leg_c = [
            Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=C_PRIMARY, ms=4.5, label="Matched API"),
            Line2D([0], [0], marker="D", color="none", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.5, label="Android-14 GUI"),
        ]
        ax_c.legend(handles=leg_c, loc="upper center", bbox_to_anchor=(0.48, 1.16), ncol=2, frameon=False, fontsize=4.5, handlelength=1.0, columnspacing=0.6)
    ax_c.set_title("(c) Android-14 Stateful 4-App Transfer", fontsize=6.4, fontweight="bold", loc="left", pad=18)

    out_pdf = PDF_DIR / "v5_causal_taxonomy_android.pdf"
    out_png = PNG_DIR / "v5_causal_taxonomy_android.png"
    fig.savefig(out_pdf, format="pdf")
    fig.savefig(out_png, format="png", dpi=260)
    plt.close(fig)
    print("Saved", out_pdf)


if __name__ == "__main__":
    build_fig1_dynamic_fork_and_frontier()
    build_fig2_causal_taxonomy_android()
