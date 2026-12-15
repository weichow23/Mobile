"""Deterministic Visual-Only PNG Artifact Generator for MobileHarbor-Frontier.

Renders crisp, high-legibility smartphone screenshots & photographed documents
(receipts, whiteboard grids, KPI bar charts, boarding passes, allergen menus,
stamped contracts, VIP vouchers, wire slips) as binary PNGs and injects them
into MobileGym++'s Virtual File System (`/sdcard/Pictures/Screenshots/...`).

Crucially, `file_manager__read_text` strictly rejects `image/png` with
`NOT_TEXT_FILE` — forcing agents to visually open `Gallery` (`app="gallery"`)
and ground their decisions directly in rendered pixels.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

_FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
_BOLD_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = _BOLD_CANDIDATES + _FONT_CANDIDATES if bold else _FONT_CANDIDATES
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default(size=size)


def _to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if (bbox[2] - bbox[0]) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_document_card_png(
    *,
    header: str,
    subheader: str = "",
    rows: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str] = (),
    stamp: Optional[Tuple[str, str]] = None,  # (text, color_hex)
    accent_bg: str = "#0f172a",
    width: int = 480,
    height: int = 760,
) -> bytes:
    """Renders a crisp smartphone document / receipt / boarding pass / wire slip PNG.

    Each row dict supports:
      - left: str
      - right: str (optional)
      - color: str hex (default #111827)
      - strike: bool (draw red strikethrough line!)
      - badge: Tuple[str, str] (label, bg_hex) optional
      - bold: bool
      - divider_before: bool
    """
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)

    # Outer paper card
    d.rounded_rectangle([18, 18, width - 18, height - 18], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    # Header banner
    d.rounded_rectangle([18, 18, width - 18, 114], radius=16, fill=accent_bg)
    d.rectangle([18, 96, width - 18, 114], fill=accent_bg)

    f_hdr = _font(22, bold=True)
    f_sub = _font(14)
    f_row = _font(16)
    f_row_b = _font(16, bold=True)
    f_badge = _font(12, bold=True)
    f_foot = _font(13)

    d.text((34, 34), header, fill="#ffffff", font=f_hdr)
    if subheader:
        d.text((34, 70), subheader, fill="#cbd5e1", font=f_sub)

    y = 136
    for row in rows:
        if row.get("divider_before"):
            d.line([(32, y - 6), (width - 32, y - 6)], fill="#cbd5e1", width=2)
            y += 10
        left = str(row.get("left") or "")
        right = str(row.get("right") or "")
        color = str(row.get("color") or "#111827")
        rf = f_row_b if row.get("bold") else f_row
        strike = bool(row.get("strike"))
        badge = row.get("badge")

        max_left_w = width - (170 if right else 72)
        wrapped = _wrap_text(d, left, rf, max_left_w)
        start_y = y
        for idx, ln in enumerate(wrapped):
            d.text((34, y), ln, fill=color, font=rf)
            if strike:
                bb = d.textbbox((34, y), ln, font=rf)
                mid_y = (bb[1] + bb[3]) // 2
                d.line([(32, mid_y), (bb[2] + 6, mid_y)], fill="#dc2626", width=3)
            y += 24
        if right:
            rbb = d.textbbox((0, 0), right, font=rf)
            rx = width - 34 - (rbb[2] - rbb[0])
            d.text((rx, start_y), right, fill=color, font=rf)
            if strike:
                mid_y = start_y + (rbb[3] - rbb[1]) // 2 + 2
                d.line([(rx - 4, mid_y), (width - 30, mid_y)], fill="#dc2626", width=3)
        if badge:
            b_txt, b_col = badge
            bbb = d.textbbox((0, 0), b_txt, font=f_badge)
            bw = (bbb[2] - bbb[0]) + 16
            bh = (bbb[3] - bbb[1]) + 10
            d.rounded_rectangle([34, y, 34 + bw, y + bh], radius=6, fill=b_col)
            d.text((42, y + 4), b_txt, fill="#ffffff", font=f_badge)
            y += bh + 10
        else:
            y += 10

    if stamp:
        s_txt, s_col = stamp
        f_st = _font(22, bold=True)
        sbb = d.textbbox((0, 0), s_txt, font=f_st)
        sw = (sbb[2] - sbb[0]) + 32
        sh = (sbb[3] - sbb[1]) + 22
        sx = width - sw - 38
        sy = min(y + 10, height - 180)
        d.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=8, outline=s_col, width=4, fill="#fff5f5")
        d.text((sx + 16, sy + 10), s_txt, fill=s_col, font=f_st)

    if footer_lines:
        wrapped_footer: List[str] = []
        for fl in footer_lines:
            wrapped_footer.extend(_wrap_text(d, fl, f_foot, width - 68))
        fy = height - 36 - (len(wrapped_footer) * 20)
        d.line([(32, fy - 10), (width - 32, fy - 10)], fill="#e2e8f0", width=1)
        for ln in wrapped_footer:
            d.text((34, fy), ln, fill="#475569", font=f_foot)
            fy += 20

    return _to_png_bytes(img)


def render_schedule_grid_png(
    *,
    title: str,
    subtitle: str,
    columns: Sequence[str],
    rows: Sequence[Tuple[str, Sequence[Tuple[str, str]]]],
    legend: Sequence[Tuple[str, str]],
    notes: Sequence[str] = (),
    width: int = 520,
    height: int = 760,
) -> bytes:
    """Renders a photographed whiteboard 2D schedule grid with color-coded status cells.

    Each row is `(row_label, [(cell_text, bg_hex), ...])`.
    """
    img = Image.new("RGB", (width, height), "#f1f5f9")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([14, 14, width - 14, height - 14], radius=14, fill="#ffffff", outline="#94a3b8", width=3)

    f_t = _font(22, bold=True)
    f_s = _font(14)
    f_h = _font(15, bold=True)
    f_c = _font(13, bold=True)
    f_n = _font(14)

    d.text((30, 28), title, fill="#0f172a", font=f_t)
    d.text((30, 58), subtitle, fill="#475569", font=f_s)

    # Legend pills
    lx = 30
    ly = 90
    for lbl, col in legend:
        d.rounded_rectangle([lx, ly, lx + 16, ly + 16], radius=4, fill=col)
        d.text((lx + 22, ly), lbl, fill="#1e293b", font=f_s)
        bb = d.textbbox((0, 0), lbl, font=f_s)
        lx += (bb[2] - bb[0]) + 42

    # Grid geometry
    gx0 = 112
    gy0 = 132
    col_w = (width - gx0 - 28) // max(1, len(columns))
    row_h = 68

    # Column headers
    for ci, cname in enumerate(columns):
        cx = gx0 + ci * col_w
        d.rectangle([cx, gy0, cx + col_w - 4, gy0 + 36], fill="#1e293b")
        d.text((cx + 8, gy0 + 9), cname, fill="#ffffff", font=f_h)

    y = gy0 + 42
    for rlbl, cells in rows:
        d.rectangle([24, y, gx0 - 6, y + row_h - 6], fill="#e2e8f0")
        d.text((30, y + 20), rlbl, fill="#0f172a", font=f_h)
        for ci, (ctxt, bg) in enumerate(cells):
            cx = gx0 + ci * col_w
            d.rounded_rectangle([cx, y, cx + col_w - 4, y + row_h - 6], radius=8, fill=bg, outline="#cbd5e1", width=1)
            lines = _wrap_text(d, ctxt, f_c, col_w - 16)
            ty = y + 10
            for ln in lines[:3]:
                d.text((cx + 7, ty), ln, fill="#ffffff" if bg in ("#dc2626", "#16a34a", "#2563eb", "#0f172a") else "#111827", font=f_c)
                ty += 17
        y += row_h

    y += 14
    for note in notes:
        for ln in _wrap_text(d, note, f_n, width - 60):
            d.text((30, y), ln, fill="#334155", font=f_n)
            y += 22

    return _to_png_bytes(img)


def render_bar_chart_png(
    *,
    title: str,
    subtitle: str,
    bars: Sequence[Tuple[str, float, str]],  # (label, value, color_hex)
    threshold: Optional[Tuple[float, str]] = None,  # (y_val, label)
    y_max: float = 100.0,
    unit: str = "%",
    callout_lines: Sequence[str] = (),
    show_bar_values: bool = True,
    width: int = 500,
    height: int = 740,
) -> bytes:
    """Renders a visual-only mobile analytics bar chart PNG (no underlying CSV!)."""
    img = Image.new("RGB", (width, height), "#0f172a")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([16, 16, width - 16, height - 16], radius=16, fill="#1e293b", outline="#334155", width=2)

    f_t = _font(22, bold=True)
    f_s = _font(14)
    f_lbl = _font(14, bold=True)
    f_val = _font(15, bold=True)
    f_note = _font(15)

    d.text((34, 34), title, fill="#f8fafc", font=f_t)
    d.text((34, 66), subtitle, fill="#94a3b8", font=f_s)

    # Chart box
    cx0, cy0, cx1, cy1 = 68, 126, width - 34, 460
    d.line([(cx0, cy1), (cx1, cy1)], fill="#64748b", width=2)
    d.line([(cx0, cy0), (cx0, cy1)], fill="#64748b", width=2)

    # Horizontal gridlines (every 100 or 20% steps for crisp visual reading)
    for frac in (0.2, 0.4, 0.6, 0.8, 1.0):
        gy = int(cy1 - frac * (cy1 - cy0))
        d.line([(cx0, gy), (cx1, gy)], fill="#334155", width=1)
        val_txt = f"{int(round(y_max * frac))}{unit}"
        d.text((18, gy - 8), val_txt, fill="#94a3b8", font=f_s)

    n = max(1, len(bars))
    slot_w = (cx1 - cx0 - 20) // n
    bar_w = max(24, slot_w - 18)
    for i, (lbl, val, col) in enumerate(bars):
        bx0 = cx0 + 14 + i * slot_w
        bh = int(max(4, min(1.0, val / y_max) * (cy1 - cy0)))
        by0 = cy1 - bh
        d.rounded_rectangle([bx0, by0, bx0 + bar_w, cy1 - 1], radius=6, fill=col)
        if show_bar_values:
            vtxt = f"{val:g}{unit}"
            d.text((bx0 + 2, by0 - 22), vtxt, fill="#f8fafc", font=f_val)
        d.text((bx0, cy1 + 10), lbl, fill="#e2e8f0", font=f_lbl)

    if threshold is not None:
        tval, tlbl = threshold
        ty = int(cy1 - min(1.0, tval / y_max) * (cy1 - cy0))
        for x in range(cx0, cx1, 14):
            d.line([(x, ty), (min(x + 8, cx1), ty)], fill="#facc15", width=3)
        d.rounded_rectangle([cx0 + 6, ty - 28, cx0 + 168, ty - 4], radius=6, fill="#facc15")
        d.text((cx0 + 14, ty - 24), tlbl, fill="#0f172a", font=_font(13, bold=True))

    y = 515
    for cl in callout_lines:
        for ln in _wrap_text(d, cl, f_note, width - 68):
            d.text((34, y), ln, fill="#e2e8f0", font=f_note)
            y += 24

    return _to_png_bytes(img)


async def inject_vfs_png(page: Any, *, path: str, png_bytes: bytes) -> None:
    """Injects a real binary PNG into MobileGym++'s Virtual File System & Gallery.

    `path` should start with `/sdcard/Pictures/Screenshots/` or `/sdcard/DCIM/Camera/`
    so it appears immediately at the top of the Gallery (`gallery`) app.
    """
    import asyncio

    b64 = base64.b64encode(png_bytes).decode("ascii")
    norm_path = path if path.startswith("/sdcard/") else f"/sdcard/{path.lstrip('/')}"
    await page.evaluate(
        """async ({ path, b64 }) => {
            const bin = atob(b64);
            const arr = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
            const blob = new Blob([arr], { type: 'image/png' });
            await window.__SIM_FS__.write(path, blob, { mimeType: 'image/png' });
        }""",
        {"path": norm_path, "b64": b64},
    )
    await asyncio.sleep(0.04)
