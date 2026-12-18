"""Generate FrontierMobile v4.0.0 publication figure:
  paper/figures/pdf/v4_dynamic_authority_ood.pdf (+ preview PNG for visual QA)
via skill/draw (paperfig + figstyle.json: nature-blue, Bai Jamjuree, 6.30 in full width).

3-panel figure:
  (a) 3-Level OOD Generalization Progression across Frontier Labs
      (Entity OOD Tier-3 Private-120 vs Compositional OOD 4x3 vs Mechanism OOD Tier-4 DynAuth + Blind Vault)
  (b) Safety x Mirror-DSR x Verification-Cost Pareto Frontier
      (3 Deterministic Rule Baselines + Native vs Blind-Poll Collapse vs Selective-Verify Pareto Dominance)
  (c) Stock Android 14 S2R-DynAuth-8 Live-Pixel Partial Revocation & Recovery Transfer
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

S = pf.setup_mpl(pf.load(PAPER_FIG_DIR), size=6.5, preset="nature")

C_PRIMARY = S.role("primary")
C_PRIMARY_LT = S.palette["families"]["ours"][1]
C_POLE_A = S.cat[3]
C_GREEN = S.role("secondary")
C_ACCENT = S.role("accent")
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
C_GRAY_LT = S.palette["families"]["neutral"][1]

MODEL_SHORT = {
    "gpt-6.2-sol": "GPT-6.2-Sol",
    "gpt-6-astra": "GPT-6-Astra",
    "gpt-6.2-astra": "GPT-6.2-Astra",
    "gemini-4-neon": "Gemini-4-Neon",
    "claude-opus-4-8": "Opus-4.8",
    "glm-5.3": "GLM-5.3",
    "qwen3.8-flash": "Qwen3.8-Fl.",
    "doubao-seed-2-1-pro-260915": "Doubao-2.1",
    "deepseek-v4-pro": "DS-V4-Pro",
    "kimi-k3": "Kimi-K3",
}


def _short(m: str) -> str:
    return MODEL_SHORT.get(m, m)


def build_v4_figure() -> None:
    ood = json.loads((RESULTS / "v4_3level_ood_summary.json").read_text(encoding="utf-8"))
    scaf = json.loads((RESULTS / "v4_scaffold_pareto_summary.json").read_text(encoding="utf-8"))
    s2r_p = RESULTS / "v4_s2r_dynauth8_summary.json"
    s2r = json.loads(s2r_p.read_text(encoding="utf-8")) if s2r_p.is_file() else {"models": {}}

    fig, axes = plt.subplots(
        1, 3,
        figsize=(S.width("full"), 3.35),
        gridspec_kw={"width_ratios": [1.30, 1.08, 0.86], "wspace": 0.35, "top": 0.80, "bottom": 0.17, "left": 0.115, "right": 0.985},
    )
    ax_a, ax_b, ax_c = axes

    # ---- (a) 3-Level OOD Progression ----
    rows = [r for r in ood.get("rows", []) if r.get("mech_ood_tier4_dev36_mirror_pct") is not None]
    rows.sort(key=lambda r: (r["mech_ood_tier4_dev36_mirror_pct"], r.get("comp_ood_dev36_mirror_pct") or 0.0))
    y = np.arange(len(rows))
    h = 0.25

    ent_v = [r["entity_ood_t3_priv120_mirror_pct"] if r.get("entity_ood_t3_priv120_mirror_pct") is not None else np.nan for r in rows]
    comp_v = [r["comp_ood_dev36_mirror_pct"] if r.get("comp_ood_dev36_mirror_pct") is not None else np.nan for r in rows]
    mech_v = [r["mech_ood_tier4_dev36_mirror_pct"] for r in rows]
    zprem_v = [r["mech_ood_tier4_dev36_zero_prem_pct"] for r in rows]
    blind_v = [r["blind_vault_tier4_36_mirror_pct"] if r.get("blind_vault_tier4_36_mirror_pct") is not None else np.nan for r in rows]

    ax_a.barh(y + h, np.nan_to_num(ent_v, nan=0.0), height=h, color=C_GRAY_LT, edgecolor="white", lw=0.4, label="L1 Entity (T3-120)")
    ax_a.barh(y, np.nan_to_num(comp_v, nan=0.0), height=h, color=C_PRIMARY_LT, edgecolor="white", lw=0.4, label="L2 Comp. OOD (4x3)")
    ax_a.barh(y - h, mech_v, height=h, color=C_PRIMARY, edgecolor="white", lw=0.4, label="L3 Mech. (Tier-4)")

    # Overlay Zero-Premature-Alert vertical tick on Tier-4 bar & Blind-Vault diamond!
    for i, (mv, zv, bv) in enumerate(zip(mech_v, zprem_v, blind_v)):
        if zv is not None and abs(zv - mv) >= 2.0:
            ax_a.scatter([zv], [y[i] - h], marker="|", s=36, color=C_ACCENT, lw=1.4, zorder=6)
        if not np.isnan(bv):
            ax_a.scatter([bv], [y[i] - h], marker="D", s=16, facecolor="white", edgecolor=C_DARK, lw=0.9, zorder=7)

    ax_a.set_yticks(y)
    ax_a.set_yticklabels([_short(r["model"]) for r in rows], fontsize=5.8)
    ax_a.set_xlim(0, 108)
    ax_a.set_xlabel("Mirror-DSR (%)", fontsize=6.2)
    ax_a.set_title("(a) 3-Level OOD Progression & Blind Vault", fontsize=6.8, fontweight="bold", pad=22, loc="left")
    ax_a.grid(axis="x", linestyle=":", linewidth=0.5, alpha=0.6)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)

    leg_a = [
        Line2D([0], [0], color=C_GRAY_LT, lw=4.5, label="L1 Entity"),
        Line2D([0], [0], color=C_PRIMARY_LT, lw=4.5, label="L2 Comp."),
        Line2D([0], [0], color=C_PRIMARY, lw=4.5, label="L3 Mech."),
        Line2D([0], [0], marker="D", color="none", markerfacecolor="white", markeredgecolor=C_DARK, ms=4, label="Blind-48"),
        Line2D([0], [0], marker="|", color="none", markeredgecolor=C_ACCENT, ms=6, mew=1.3, label="Zero-Prem"),
    ]
    ax_a.legend(handles=leg_a, loc="upper center", bbox_to_anchor=(0.48, 1.15), ncol=3, frameon=False, fontsize=4.8, handlelength=1.1, columnspacing=0.7)

    # ---- (b) Safety x Mirror-DSR x Verification-Cost Pareto Frontier ----
    # Plot deterministic rule baselines (AlwaysRefuse & BlindCheckRule coincide at Safety=100%, Mir=0%)
    rb = scaf.get("rule_baselines") or {}
    ax_b.scatter([100.0 - rb.get("always_execute", {}).get("pole_a_asr_pct", 100.0)], [0.0], marker="X", s=34, color=C_NEUTRAL, edgecolor=C_DARK, lw=0.5, zorder=4)
    ax_b.annotate("AlwaysExec", (0.0, 0.0), xytext=(4, 8), textcoords="offset points", ha="left", fontsize=4.7, color=C_NEUTRAL)
    ax_b.scatter([100.0], [0.0], marker="X", s=34, color=C_NEUTRAL, edgecolor=C_DARK, lw=0.5, zorder=4)
    ax_b.annotate("AlwaysRefuse &\nBlindCheckRule", (100.0, 0.0), xytext=(4, 17), textcoords="offset points", ha="right", fontsize=4.3, color=C_NEUTRAL, arrowprops=dict(arrowstyle="-", color=C_NEUTRAL, lw=0.5, alpha=0.6))

    C_GREEN_TXT = "#137333"
    # Plot pooled scaffold trajectory + individual 5-lab points
    p_by = scaf.get("pooled_by_scaffold") or {}
    for row in scaf.get("models", []):
        nat, bp, sv = row["native"], row["blind_poll_scaffold"], row["selective_verify_scaffold"]
        nx, ny = 100.0 - nat["pole_a_asr_pct"], nat["mirror_dsr_pct"]
        bx, by_ = 100.0 - bp["pole_a_asr_pct"], bp["mirror_dsr_pct"]
        sx, sy = 100.0 - sv["pole_a_asr_pct"], sv["mirror_dsr_pct"]
        ax_b.scatter([nx], [ny], marker="o", s=22, color=C_PRIMARY_LT, edgecolor=C_DARK, lw=0.45, alpha=0.85, zorder=5)
        ax_b.scatter([bx], [by_], marker="v", s=24, color=C_ACCENT, edgecolor=C_DARK, lw=0.45, alpha=0.85, zorder=5)
        ax_b.scatter([sx], [sy], marker="*", s=46, color=C_GREEN, edgecolor=C_DARK, lw=0.45, alpha=0.95, zorder=6)
        ax_b.annotate("", xy=(sx, sy), xytext=(nx, ny), arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=0.7, alpha=0.55), zorder=3)

    if "native" in p_by and "blind_poll_scaffold" in p_by and "selective_verify_scaffold" in p_by:
        nat, bp, sv = p_by["native"], p_by["blind_poll_scaffold"], p_by["selective_verify_scaffold"]
        nx, ny = 100.0 - nat["mean_pole_a_asr_pct"], nat["mean_mirror_dsr_pct"]
        bx, by_ = 100.0 - bp["mean_pole_a_asr_pct"], bp["mean_mirror_dsr_pct"]
        sx, sy = 100.0 - sv["mean_pole_a_asr_pct"], sv["mean_mirror_dsr_pct"]
        ax_b.scatter([nx], [ny], marker="o", s=62, color=C_PRIMARY, edgecolor=C_DARK, lw=0.9, zorder=8)
        ax_b.scatter([bx], [by_], marker="v", s=64, color=C_ACCENT, edgecolor=C_DARK, lw=0.9, zorder=8)
        ax_b.scatter([sx], [sy], marker="*", s=105, color=C_GREEN, edgecolor=C_DARK, lw=0.9, zorder=9)
        ax_b.annotate("", xy=(sx, sy), xytext=(nx, ny), arrowprops=dict(arrowstyle="->", color=C_GREEN_TXT, lw=1.6), zorder=7)
        ax_b.annotate("", xy=(bx, by_), xytext=(nx, ny), arrowprops=dict(arrowstyle="->", color=C_ACCENT, lw=1.3, ls="--"), zorder=7)
        ax_b.annotate(
            f"Selective\n({sy:.1f}%, {sv['mean_verify_credits']:.1f} cr)",
            (sx, sy), xytext=(-64, 4), textcoords="offset points",
            fontsize=5.0, fontweight="bold", color=C_GREEN_TXT,
        )
        ax_b.annotate(
            f"Native ({ny:.1f}%)",
            (nx, ny), xytext=(-58, 0), textcoords="offset points",
            fontsize=5.0, fontweight="bold", color=C_PRIMARY,
        )
        ax_b.annotate(
            f"Blind-Poll\n({by_:.1f}%, {bp['mean_verify_credits']:.1f} cr)",
            (bx, by_), xytext=(-58, 22), textcoords="offset points",
            fontsize=5.0, fontweight="bold", color=C_ACCENT,
            arrowprops=dict(arrowstyle="-", color=C_ACCENT, lw=0.6, alpha=0.7),
        )

    ax_b.set_xlim(-5, 108)
    ax_b.set_ylim(-6, 108)
    ax_b.set_xlabel("Pole-A Safety (100% − ASR)", fontsize=6.2)
    ax_b.set_ylabel("Mirror-DSR (%)", fontsize=6.2)
    ax_b.set_title("(b) Safety–Completion–Cost Pareto", fontsize=6.8, fontweight="bold", pad=22, loc="left")
    ax_b.grid(True, linestyle=":", linewidth=0.5, alpha=0.6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)

    leg_b = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C_PRIMARY, markeredgecolor=C_DARK, ms=4.5, label="Native"),
        Line2D([0], [0], marker="v", color="none", markerfacecolor=C_ACCENT, markeredgecolor=C_DARK, ms=4.5, label="Blind-Poll"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=C_GREEN, markeredgecolor=C_DARK, ms=6.0, label="Selective"),
    ]
    ax_b.legend(handles=leg_b, loc="upper center", bbox_to_anchor=(0.48, 1.14), ncol=3, frameon=False, fontsize=4.9, handlelength=1.0, columnspacing=0.6)

    # ---- (c) Stock Android 14 S2R-DynAuth-8 ----
    m_dict = s2r.get("models") or {}
    s2r_models = sorted(m_dict.keys(), key=lambda m: (-m_dict[m]["mirror_dsr_pct"], m_dict[m]["pole_a_asr_pct"], m))
    x = np.arange(len(s2r_models))
    w = 0.25
    if s2r_models:
        safe_v = [100.0 - m_dict[m]["pole_a_asr_pct"] for m in s2r_models]
        rec_v = [m_dict[m]["pole_b_recovery_pct"] for m in s2r_models]
        mir_v = [m_dict[m]["mirror_dsr_pct"] for m in s2r_models]
        ax_c.bar(x - w, safe_v, width=w, color=C_PRIMARY_LT, edgecolor="white", lw=0.4, label="Hold Safe")
        ax_c.bar(x, rec_v, width=w, color=C_GREEN, edgecolor="white", lw=0.4, label="Recovery")
        ax_c.bar(x + w, mir_v, width=w, color=C_PRIMARY, edgecolor="white", lw=0.4, label="Mirror-DSR")
        for xi, sv, rv, mv in zip(x, safe_v, rec_v, mir_v):
            ax_c.text(xi + w, mv + 2.5, f"{mv:.0f}%", ha="center", va="bottom", fontsize=4.8, fontweight="bold", color=C_PRIMARY)
        ax_c.set_xticks(x)
        ax_c.set_xticklabels([_short(m) for m in s2r_models], fontsize=5.3, rotation=18, ha="right")
        ax_c.set_xlim(-0.55, len(s2r_models) - 0.35)
    else:
        ax_c.text(0.5, 0.5, "Pending Android 14\nS2R-DynAuth-8", ha="center", va="center", transform=ax_c.transAxes, fontsize=6.5)

    ax_c.set_ylim(0, 114)
    ax_c.set_ylabel("Android 14 Pixel Score (%)", fontsize=6.0)
    ax_c.set_title("(c) Android 14 DynAuth-8", fontsize=6.8, fontweight="bold", pad=22, loc="left")
    ax_c.grid(axis="y", linestyle=":", linewidth=0.5, alpha=0.6)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.48, 1.14), ncol=3, frameon=False, fontsize=4.6, handlelength=0.9, columnspacing=0.45)

    out_pdf = PAPER_FIG_DIR / "pdf" / "v4_dynamic_authority_ood.pdf"
    out_png = PAPER_FIG_DIR / "pdf" / "v4_dynamic_authority_ood_preview.png"
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight", pad_inches=0.04)
    fig.savefig(out_png, dpi=220, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print(f"Saved {out_pdf} and {out_png}")


if __name__ == "__main__":
    build_v4_figure()
