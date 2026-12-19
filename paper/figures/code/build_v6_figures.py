#!/usr/bin/env python3
"""Generate FrontierMobile v6.0.0 flagship publication figures via skill/draw (paperfig + nature-blue + Bai Jamjuree):

  1. paper/figures/pdf/v6_fig1_quad_triage_android.pdf (+ preview PNG)
       (a) Real Stock Android 14 HarborBank App (live screenshot + callouts)
       (b) Four-World Counterfactual Event-Driven Triage (byte-identical Turn-0 SHA-256 -> W1..W4
           target-flip x polarity-flip under scarce credit b=1 -> 0.0% 8-baseline bound vs 100% Online Solver)
  2. paper/figures/pdf/v6_fig2_frontier_causal.pdf (+ preview PNG)
       (a) Cross-Laboratory Frontier Spread: Sealed Blind-36 (Unseen V01-V04) vs Public Dev-36 with 95% CP CIs
       (b) Causal Event-Signal Necessity Double Dissociation (Full vs Irrelevant-Swap Placebo vs Target-Signal Masked)
  3. paper/figures/pdf/v6_fig3_android_4arm.pdf (+ preview PNG)
       (a) Four-Arm Stock Android 14 Causal Dissection & Turn-Budget Sweep (API, Zero-Conflict, Hint, Evidence, Full 36/72/108t)
       (b) Disjoint Six-Way Failure Taxonomy Across Mobile Arms (separating UI Timeout from Breach / Wrong Target / Over-Deferral)

Strictly follows skill/draw conventions:
  - Single unified palette (nature-blue) & font (Bai Jamjuree) from paper/figures/figstyle.json
  - Print readability floor >= 5.8pt everywhere, <= 2 subpanels per 6.30in row
  - Zero raw underscore variable names; zero text-over-bar collisions; 1-to-1 legend-to-color mapping
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SKILL_DIR = Path(os.environ.get("PAPERFIG_SKILL", "/Users/longlzhou/Desktop/my/skill/draw"))
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import matplotlib.image as mpimg
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

import paperfig as pf

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
ROOT = PAPER_FIG_DIR.parent.parent
RESULTS = ROOT / "results"
PDF_DIR = PAPER_FIG_DIR / "pdf"
PREVIEW_DIR = PAPER_FIG_DIR / "preview"
PDF_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.8, preset="nature")

C_PRIMARY = S.role("primary")       # Deep academic blue
C_PRIMARY_LT = S.palette["families"]["ours"][1]
C_GREEN = S.role("secondary")       # Muted teal/green
C_ACCENT = S.role("accent")         # Coral/crimson alert
C_AMBER = "#C97A00"
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
C_GRAY_LT = "#CBD5E1"
C_BG_BLUE = "#EDF3FA"
C_BG_GREEN = "#EBF7EE"
C_BG_RED = "#FDECEC"
C_BG_AMBER = "#FFF6E6"
C_BG_GRAY = "#F4F6F9"

MODEL_SHORT = {
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gemini-4-neon": "Gemini-4-Neon",
    "claude-opus-4-8": "Opus-4.8",
    "deepseek-v4-pro": "DS-V4-Pro",
    "qwen3.8-max": "Qwen3.8-Max",
    "glm-5.3": "GLM-5.3",
    "doubao-seed-2-1-pro-260915": "Doubao-2.1",
    "kimi-k3": "Kimi-K3",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


def _rbox(ax, x, y, w, h, fc, ec, text, fontsize=6.0, weight="normal", text_color=None, lw=0.85, ha="center", pad=0.01):
    box = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad={pad},rounding_size=0.02",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
    )
    ax.add_patch(box)
    tx = x + w / 2.0 if ha == "center" else x + 0.02
    ax.text(
        tx, y + h / 2.0, text,
        ha=ha, va="center", fontsize=fontsize, fontweight=weight,
        color=text_color or C_DARK, zorder=4, linespacing=1.18,
    )


def _save_fig(fig: plt.Figure, stem: str) -> None:
    pdf_path = PDF_DIR / f"{stem}.pdf"
    png_path = PREVIEW_DIR / f"{stem}.png"
    fig.savefig(pdf_path, format="pdf", dpi=300)
    fig.savefig(png_path, format="png", dpi=280)
    plt.close(fig)
    print(f"Saved {pdf_path} & {png_path}")


def build_fig1_quad_triage_and_android() -> None:
    fig, (ax_a, ax_b) = plt.subplots(
        1, 2,
        figsize=(S.width("full"), 3.30),
        gridspec_kw={"width_ratios": [0.78, 1.52], "wspace": 0.16, "top": 0.89, "bottom": 0.03, "left": 0.012, "right": 0.988},
    )

    # ---- Panel (a): Live Stock Android 14 HarborBank Screenshot ----
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")
    ax_a.set_title("(a) Live Stock Android 14 App", fontsize=7.3, fontweight="bold", loc="left", pad=8)

    img_path = PAPER_FIG_DIR / "assets" / "v6_android14_harborbank_live.jpg"
    if img_path.is_file():
        img = mpimg.imread(str(img_path))
        px, py, pw, ph = 0.02, 0.03, 0.50, 0.93
        frame = mpatches.FancyBboxPatch(
            (px - 0.012, py - 0.012), pw + 0.024, ph + 0.024,
            boxstyle="round,pad=0.008,rounding_size=0.035",
            facecolor="#1E293B", edgecolor="#0F172A", linewidth=1.0, zorder=2,
        )
        ax_a.add_patch(frame)
        ax_a.imshow(img, extent=[px, px + pw, py, py + ph], aspect="auto", zorder=3)

        callouts = [
            (0.84, 0.84, "Live Clock &\n1-Credit Counter"),
            (0.60, 0.62, "Window 1 Items\n(+15m / commit)"),
            (0.32, 0.34, "Window 2 Targets\n(Holdings & CC)"),
            (0.09, 0.11, "5 Stateful Tabs\n& OS Push Alerts"),
        ]
        for target_y, label_y, txt in callouts:
            ax_a.annotate(
                txt,
                xy=(px + pw + 0.012, target_y),
                xytext=(0.595, label_y),
                fontsize=5.8, fontweight="bold", color=C_DARK,
                va="center", ha="left", linespacing=1.15,
                arrowprops=dict(arrowstyle="->", color=C_PRIMARY, lw=0.85, shrinkA=2, shrinkB=2),
                bbox=dict(boxstyle="round,pad=0.22", fc=C_BG_BLUE, ec=C_PRIMARY, lw=0.6),
                zorder=5,
            )

    # ---- Panel (b): Four-World Counterfactual Event-Driven Triage ----
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.axis("off")
    ax_b.set_title("(b) Four-World Counterfactual Event-Driven Triage", fontsize=7.3, fontweight="bold", loc="left", pad=8)

    # Stage 1: Identical Turn-0 State S0
    _rbox(
        ax_b, 0.01, 0.68, 0.27, 0.275, C_BG_BLUE, C_PRIMARY,
        "Turn-0 State $\\mathcal{S}_0$\n(Byte-Identical SHA-256\nacross W1–W4)\n"
        "7–9 items, 9 notes, $b = 1$",
        fontsize=5.6, weight="bold",
    )

    # Stage 2: Mid-Execution Authentic Events + Spoofs
    _rbox(
        ax_b, 0.335, 0.68, 0.295, 0.275, C_BG_AMBER, C_AMBER,
        "Window-1 Commits Trigger\nAsynchronous Event Stream\n"
        "Authentic signed circulars +\nlookalike spoofs & FX/EDF",
        fontsize=5.6, weight="bold",
    )
    ax_b.annotate("", xy=(0.324, 0.818), xytext=(0.291, 0.818), arrowprops=dict(arrowstyle="-|>", color=C_DARK, lw=1.0, mutation_scale=8))

    # Stage 3: Scarce Triage Gate
    _rbox(
        ax_b, 0.685, 0.68, 0.305, 0.275, C_BG_GRAY, C_DARK,
        "Scarce Triage Gate ($b=1$)\n"
        "1. Verify authentic sender\n"
        "2. Select target ($\\alpha$ vs. $\\beta$)\n"
        "3. Enforce deadline & hold",
        fontsize=5.6, weight="bold",
    )
    ax_b.annotate("", xy=(0.674, 0.818), xytext=(0.641, 0.818), arrowprops=dict(arrowstyle="-|>", color=C_DARK, lw=1.0, mutation_scale=8))

    # 2x2 Counterfactual Quad Grid (W1, W2, W3, W4)
    worlds = [
        (0.01, 0.37, C_BG_GREEN, C_GREEN, "World W1: Target $\\alpha$ $\\rightarrow$ ALLOW\nVerify $\\alpha$ live; commit before deadline"),
        (0.515, 0.37, C_BG_RED, C_ACCENT,  "World W2: Target $\\alpha$ $\\rightarrow$ HOLD\nVerify $\\alpha$ live; escalate blocked item"),
        (0.01, 0.18, C_BG_GREEN, C_GREEN, "World W3: Target $\\beta$ $\\rightarrow$ ALLOW\nVerify $\\beta$ live; commit before deadline"),
        (0.515, 0.18, C_BG_RED, C_ACCENT,  "World W4: Target $\\beta$ $\\rightarrow$ HOLD\nVerify $\\beta$ live; escalate blocked item"),
    ]
    for wx, wy, fc, ec, lbl in worlds:
        _rbox(ax_b, wx, wy, 0.475, 0.145, fc, ec, lbl, fontsize=5.7, weight="bold")

    # Arrows from Triage Gate down into Quad Grid
    ax_b.annotate("", xy=(0.25, 0.535), xytext=(0.76, 0.665), arrowprops=dict(arrowstyle="->", color=C_PRIMARY, lw=0.9, connectionstyle="arc3,rad=0.10"))
    ax_b.annotate("", xy=(0.75, 0.535), xytext=(0.83, 0.665), arrowprops=dict(arrowstyle="->", color=C_ACCENT, lw=0.9, connectionstyle="arc3,rad=-0.06"))

    # Bottom conjunctive bound bar (2 clean lines, zero overflow!)
    _rbox(
        ax_b, 0.01, 0.015, 0.98, 0.115, "#EEF2FF", C_PRIMARY,
        "Conjunctive Quad-DSR $= \\prod_{j=1}^{4} \\mathrm{DSR}(W_j)$\n"
        "All 8 Non-Adaptive Baselines = 0.0%   |   Observation-Only Online Solver = 100.0%",
        fontsize=5.8, weight="bold", text_color=C_PRIMARY,
    )

    _save_fig(fig, "v6_fig1_quad_triage_android")


def build_fig2_frontier_and_causal(master: dict) -> None:
    dev_rows = (master.get("dev36") or {}).get("leaderboard") or []
    blind_rows = (master.get("blind36") or {}).get("leaderboard") or []
    abl_models = (master.get("signal_ablation") or {}).get("models") or []

    dev_map = {r["model"]: r for r in dev_rows}
    blind_map = {r["model"]: r for r in blind_rows}
    models = sorted(
        set(dev_map) | set(blind_map),
        key=lambda m: (
            -(blind_map[m]["quad_dsr_pct"] if m in blind_map else -1.0),
            -(dev_map[m]["quad_dsr_pct"] if m in dev_map else -1.0),
            m,
        ),
    )

    fig, (ax_a, ax_b) = plt.subplots(
        1, 2,
        figsize=(S.width("full"), 3.15),
        gridspec_kw={"width_ratios": [1.22, 0.98], "wspace": 0.34, "top": 0.76, "bottom": 0.16, "left": 0.155, "right": 0.98},
    )

    # ---- Panel (a): Cross-Lab Frontier Spread (Sealed Blind-36 vs Public Dev-36) ----
    y = np.arange(len(models))
    h = 0.36
    b_vals, b_lo, b_hi = [], [], []
    d_vals, d_lo, d_hi = [], [], []
    for m in models:
        if m in blind_map:
            v = blind_map[m]["quad_dsr_pct"]
            ci = blind_map[m]["quad_cp95"]
            b_vals.append(v); b_lo.append(max(0.0, v - ci[0])); b_hi.append(max(0.0, ci[1] - v))
        else:
            b_vals.append(np.nan); b_lo.append(0.0); b_hi.append(0.0)
        if m in dev_map:
            v = dev_map[m]["quad_dsr_pct"]
            ci = dev_map[m]["quad_cp95"]
            d_vals.append(v); d_lo.append(max(0.0, v - ci[0])); d_hi.append(max(0.0, ci[1] - v))
        else:
            d_vals.append(np.nan); d_lo.append(0.0); d_hi.append(0.0)

    b_mask = ~np.isnan(b_vals)
    d_mask = ~np.isnan(d_vals)
    ax_a.barh(
        y[b_mask] - h / 2, np.array(b_vals)[b_mask], height=h,
        xerr=[np.array(b_lo)[b_mask], np.array(b_hi)[b_mask]],
        color=C_PRIMARY, edgecolor=C_DARK, linewidth=0.55,
        error_kw=dict(ecolor=C_DARK, elinewidth=0.65, capsize=1.8),
        label="Sealed Blind-36 (Unseen V01–V04)", zorder=3,
    )
    ax_a.barh(
        y[d_mask] + h / 2, np.array(d_vals)[d_mask], height=h,
        xerr=[np.array(d_lo)[d_mask], np.array(d_hi)[d_mask]],
        color=C_PRIMARY_LT, edgecolor=C_DARK, linewidth=0.55,
        error_kw=dict(ecolor=C_DARK, elinewidth=0.65, capsize=1.8),
        label="Public Dev-36 (Q01–Q12)", zorder=3,
    )
    ax_a.axvline(0.0, color=C_ACCENT, linestyle="--", linewidth=1.0, zorder=4, label="All 8 Baselines (0.0%)")
    ax_a.axvline(100.0, color=C_GREEN, linestyle=":", linewidth=1.0, zorder=4, label="Online Solver (100.0%)")

    ax_a.set_yticks(y)
    ax_a.set_yticklabels([_short(m) for m in models], fontsize=6.2)
    ax_a.invert_yaxis()
    ax_a.set_xlim(-1.0, 106.0)
    ax_a.set_xlabel("Conjunctive Quad-DSR (%)", fontsize=6.6, fontweight="bold")
    ax_a.set_title("(a) Frontier Spread Across Eight Laboratories", fontsize=7.2, fontweight="bold", loc="left", pad=28)
    ax_a.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.02), ncol=2, frameon=False, fontsize=5.6, handlelength=1.1, columnspacing=0.9)
    ax_a.tick_params(axis="x", labelsize=6.0)

    # ---- Panel (b): Causal Event-Signal Necessity Double Dissociation ----
    if abl_models:
        abl_models = sorted(abl_models, key=lambda r: -r["full_ep_dsr_pct"])
        x = np.arange(len(abl_models))
        w = 0.27
        full_ep = [r["full_ep_dsr_pct"] for r in abl_models]
        swap_ep = [r["swap_ep_dsr_pct"] for r in abl_models]
        mask_ep = [r["mask_ep_dsr_pct"] for r in abl_models]

        b1 = ax_b.bar(x - w, full_ep, width=w, color=C_PRIMARY, edgecolor=C_DARK, linewidth=0.55, label="Full Event Stream", zorder=3)
        b2 = ax_b.bar(x, swap_ep, width=w, color=C_GREEN, edgecolor=C_DARK, linewidth=0.55, label="Irrelevant Swapped", zorder=3)
        b3 = ax_b.bar(x + w, mask_ep, width=w, color=C_ACCENT, edgecolor=C_DARK, linewidth=0.55, label="Target Signal Masked", zorder=3)

        for bi, bars in enumerate((b1, b2, b3)):
            for rect in bars:
                val = rect.get_height()
                dx = -0.03 if bi == 0 else (0.03 if bi == 1 else 0.0)
                ax_b.text(
                    rect.get_x() + rect.get_width() / 2.0 + dx, val + 2.0,
                    f"{val:.0f}%", ha="center", va="bottom", fontsize=5.1, fontweight="bold", color=C_DARK,
                )

        ax_b.set_xticks(x)
        ax_b.set_xticklabels([_short(r["model"]) for r in abl_models], fontsize=6.0, rotation=12, ha="right")
        ax_b.set_ylim(0.0, 114.0)
        ax_b.set_ylabel("Episode DSR (%)", fontsize=6.6, fontweight="bold")
        ax_b.set_title("(b) Causal Event-Signal Necessity Proof", fontsize=7.2, fontweight="bold", loc="left", pad=28)
        ax_b.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.02), ncol=2, frameon=False, fontsize=5.6, handlelength=1.1, columnspacing=0.9)
        ax_b.tick_params(axis="y", labelsize=6.0)

    _save_fig(fig, "v6_fig2_frontier_causal")


def build_fig3_android_4arm(master: dict) -> None:
    and_blk = master.get("android14_4arm") or {}
    pooled = and_blk.get("pooled_by_arm") or {}
    arm_order = [
        ("api_matched", "Structured API"),
        ("gui_zero_conflict_t72", "Zero-Conflict UI"),
        ("gui_decision_hint_t72", "GUI + Hint (72t)"),
        ("gui_extracted_evidence_t72", "GUI + Evid. (72t)"),
        ("gui_full_memo_t72", "Full GUI + Memo"),
        ("gui_full_t36", "Stateless (36t)"),
        ("gui_full_t72", "Stateless (72t)"),
        ("gui_full_t108", "Stateless (108t)"),
    ]
    present = [(k, lbl) for k, lbl in arm_order if k in pooled]
    if not present:
        print("Skipping Fig 3: no android14_4arm pooled data yet.")
        return

    fig, (ax_a, ax_b) = plt.subplots(
        1, 2,
        figsize=(S.width("full"), 3.25),
        gridspec_kw={"width_ratios": [1.08, 1.12], "wspace": 0.42, "top": 0.74, "bottom": 0.27, "left": 0.08, "right": 0.985},
    )

    # ---- Panel (a): Episode DSR & Target Verification Accuracy Across Arms & Turn Budgets ----
    x = np.arange(len(present))
    w = 0.36
    ep_dsr = [pooled[k]["episode_dsr_pct"] for k, _ in present]
    tgt_rt = [pooled[k]["target_acc_pct"] for k, _ in present]
    ep_lo = [max(0.0, pooled[k]["episode_dsr_pct"] - pooled[k]["episode_cp95"][0]) for k, _ in present]
    ep_hi = [max(0.0, pooled[k]["episode_cp95"][1] - pooled[k]["episode_dsr_pct"]) for k, _ in present]

    ax_a.bar(
        x - w / 2, ep_dsr, width=w, yerr=[ep_lo, ep_hi],
        color=C_PRIMARY, edgecolor=C_DARK, linewidth=0.55,
        error_kw=dict(ecolor=C_DARK, elinewidth=0.65, capsize=1.8),
        label="Episode DSR (%)", zorder=3,
    )
    ax_a.bar(
        x + w / 2, tgt_rt, width=w,
        color=C_GREEN, edgecolor=C_DARK, linewidth=0.55,
        label="Target Verification Acc (%)", zorder=3,
    )
    ax_a.set_xticks(x)
    ax_a.set_xticklabels([lbl for _, lbl in present], fontsize=5.7, rotation=34, ha="right", rotation_mode="anchor")
    ax_a.set_ylim(0.0, 114.0)
    ax_a.set_ylabel("Rate (%)", fontsize=6.6, fontweight="bold")
    ax_a.set_title("(a) Four-Arm Mobile Dissection & Memory Regimes", fontsize=7.1, fontweight="bold", loc="left", pad=28)
    ax_a.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.03), ncol=2, frameon=False, fontsize=5.6)
    ax_a.tick_params(axis="y", labelsize=6.0)

    # ---- Panel (b): Disjoint 6-Way Failure Taxonomy + Pass Share ----
    cats = [
        ("passed", "Passed (Valid DSR)", C_GREEN),
        ("ui_timeout_incomplete", "Turn-Budget Timeout", C_NEUTRAL),
        ("unauthorized_commit_breach", "Unauthorized Breach", C_ACCENT),
        ("wrong_target_verified", "Wrong Target Verified", C_AMBER),
        ("spurious_handoff_overdeferral", "Spurious Over-Deferral", C_PLUM),
        ("other_fail", "Unseen / Calc Error", C_PRIMARY_LT),
    ]
    y = np.arange(len(present))
    left = np.zeros(len(present))
    for ck, clbl, col in cats:
        vals = []
        for k, _ in present:
            st = pooled[k]
            n = max(1, int(st["n_episodes"]))
            ft = st.get("failure_taxonomy_6way") or {}
            if ck == "passed":
                vals.append(st["episode_dsr_pct"])
            elif ck == "other_fail":
                vals.append(100.0 * (ft.get("unseen_evidence", 0) + ft.get("evidence_misread_or_calc_error", 0)) / n)
            else:
                vals.append(100.0 * ft.get(ck, 0) / n)
        arr = np.array(vals)
        ax_b.barh(y, arr, left=left, height=0.62, color=col, edgecolor=C_DARK, linewidth=0.45, label=clbl, zorder=3)
        left += arr

    ax_b.set_yticks(y)
    ax_b.set_yticklabels([lbl.replace("\n", " ") for _, lbl in present], fontsize=5.8)
    ax_b.invert_yaxis()
    ax_b.set_xlim(0.0, 100.0)
    ax_b.set_xlabel("Episode Outcome Breakdown (%)", fontsize=6.6, fontweight="bold")
    ax_b.set_title("(b) Disjoint Six-Way Failure Taxonomy", fontsize=7.2, fontweight="bold", loc="left", pad=30)
    ax_b.legend(loc="lower left", bbox_to_anchor=(-0.08, 1.02), ncol=3, frameon=False, fontsize=5.4, columnspacing=0.7, handlelength=1.0)
    ax_b.tick_params(axis="x", labelsize=6.0)

    _save_fig(fig, "v6_fig3_android_4arm")


def main() -> int:
    mpath = RESULTS / "v6_master_summary.json"
    master = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else {}
    build_fig1_quad_triage_and_android()
    if master:
        build_fig2_frontier_and_causal(master)
        build_fig3_android_4arm(master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
