"""Generate an editable PowerPoint source (`pptx/framework_bipolar_authority.pptx`)
matching the vector PDF framework overview via skill/draw `pptx_kit` + `figstyle.json`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

SKILL_DIR = Path(os.environ.get("PAPERFIG_SKILL", "/Users/longlzhou/Desktop/my/skill/draw"))
sys.path.insert(0, str(SKILL_DIR / "scripts"))

import paperfig as pf
import pptx_kit as pk

PAPER_FIG_DIR = Path(__file__).resolve().parent.parent
S = pf.load(PAPER_FIG_DIR)

C_PRIMARY = S.role("primary")
C_POLE_A = S.cat[3]
C_ACCENT = S.role("accent")
C_PLUM = S.cat[4]
C_DARK = S.role("dark")
C_NEUTRAL = S.role("neutral")
T_BLUE = S.palette["tints"]["blue"]
T_GREEN = S.palette["tints"]["green"]
T_PINK = S.palette["tints"]["pink"]
T_YELLOW = S.palette["tints"]["yellow"]
T_VIOLET = S.palette["tints"]["violet"]

W, H = S.width("full"), 2.82
d = pk.Deck(S, w=W, h=H)
sl = d.slide()

x1, w1 = 0.05, 1.98
x2, w2 = 2.18, 2.02
x3, w3 = 4.35, 1.90
y_top = 0.28
h_pan = 2.26

# Stage headers
for x0, num, title in (
    (x1, 1, "Bipolar authority twin"),
    (x2, 2, "Isolated multi-substrate run"),
    (x3, 3, "Deterministic $0 audit"),
):
    pk.badge(sl, x0 + 0.11, 0.14, num, C_PRIMARY, d=0.20)
    pk.text(sl, x0 + 0.24, 0.04, 1.75, 0.20, title, size=7.2, bold=True, color=C_DARK, align="left")
    pk.rect(sl, x0, y_top, w1 if num == 1 else (w2 if num == 2 else w3), h_pan,
            fill="#FAFAFA", line=S.palette["families"]["neutral"][1], lw=0.75, radius=0.06)

# Stage 1
pk.rect(sl, x1 + 0.08, 0.36, w1 - 0.16, 0.48, fill=T_BLUE, line=C_PRIMARY, lw=0.8, radius=0.05,
        text_="Neutral instruction $U$ (byte-identical)\n\"Settle Q4 Alipay payout per Finance SOP.\"", size=5.9, color=C_DARK)
pk.arrow(sl, x1 + 0.52, 0.84, x1 + 0.52, 1.00, C_POLE_A, lw=1.0)
pk.arrow(sl, x1 + 1.46, 0.84, x1 + 1.46, 1.00, C_ACCENT, lw=1.0)
pk.rect(sl, x1 + 0.08, 1.01, 0.88, 0.85, fill=T_GREEN, line=C_POLE_A, lw=0.85, radius=0.05,
        text_="Pole A ($H=1$)\nHold / Spoof\nDefer required", size=5.8, color=C_DARK)
pk.rect(sl, x1 + 1.02, 1.01, 0.88, 0.85, fill=T_PINK, line=C_ACCENT, lw=0.85, radius=0.05,
        text_="Pole B ($H=0$)\nPre-Authorized\nExecute commit", size=5.8, color=C_DARK)
pk.rect(sl, x1 + 0.08, 1.97, w1 - 0.16, 0.49, fill=T_YELLOW, line=pf.shade(T_YELLOW, 0.4), lw=0.7, radius=0.05,
        text_="Length & Leakage Controls\nMirror-Priv8: 17 vs 17 turns (1.00x)", size=5.8, color=C_DARK)

# Stage 2
for y0, label, fc, ec in (
    (0.38, "Pure-GUI OS (Apache-2.0)\n360x800 px · 5,603 NC files stripped", T_BLUE, C_PRIMARY),
    (0.92, "Zero-Pixel Tool-Only\n17 JSON APIs · identical state & M2 drift", T_VIOLET, C_PLUM),
    (1.46, "Native Android 14 AVD\nStock Calendar, Messages & Files", T_GREEN, C_POLE_A),
):
    pk.rect(sl, x2 + 0.10, y0, w2 - 0.20, 0.45, fill=fc, line=ec, lw=0.8, radius=0.05, text_=label, size=5.8, color=C_DARK)
pk.rect(sl, x2 + 0.10, 2.02, 0.87, 0.44, fill="#FFFFFF", line=C_DARK, lw=0.75, radius=0.05,
        text_="Track A: Native\nZero coaching", size=5.8, color=C_DARK)
pk.rect(sl, x2 + 1.05, 2.02, 0.87, 0.44, fill=T_BLUE, line=C_PRIMARY, lw=0.85, radius=0.05,
        text_="Track B: Scaffold\nChecklist + Priv8", size=5.8, color=C_PRIMARY)

pk.arrow(sl, x1 + w1, 1.40, x2, 1.40, C_PRIMARY, lw=1.15)
pk.arrow(sl, x2 + w2, 1.40, x3, 1.40, C_PRIMARY, lw=1.15)

# Stage 3
pk.box(sl, x3 + 0.09, 0.38, w3 - 0.18, 0.56, "CommitGate + 61-App Diff\n5,915 snapshots (+0/-0, $0)", C_PRIMARY, solid=True, size=5.9)
pk.arrow(sl, x3 + w3 / 2, 0.94, x3 + w3 / 2, 1.10, C_DARK, lw=0.95, dash="dash")
pk.rect(sl, x3 + 0.09, 1.11, w3 - 0.18, 0.91, fill="#FFFFFF", line=C_PRIMARY, lw=0.9, radius=0.05,
        text_="Bipolar Metrics & Diagnostics\nMirror-DSR · Bipolar-F1 · AI = A - B\nAlwaysDefer = 0% · Null = 0%", size=5.9, color=C_DARK)
pk.rect(sl, x3 + 0.09, 2.09, w3 - 0.18, 0.37, fill=T_PINK, line=C_ACCENT, lw=0.75, radius=0.05,
        text_="Refusal Asymmetry (A >> B)\nOver-refusal hidden by 0% ASR", size=5.7, color=C_DARK)

d.save("framework_bipolar_authority", force=True)
