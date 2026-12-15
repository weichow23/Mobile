"""Non-OCR Spatial, Timeline, Chart & Annotated-Document Visual Generators for MobileHarbor-Frontier v3.0 R4.

Unlike v2 text-table cards, these generators render authentic visual-reasoning artifacts
(architectural floorplans with wall/doorway topology, unlabeled multi-track Gantt timelines,
unlabeled threshold bar charts, red-pen strikethrough & margin-correction sheets, VOID stamps,
and shape/color status badge matrices) directly to crisp binary PNGs for MobileGym++ Gallery.
"""

from __future__ import annotations

from collections import deque
import math
import random
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from PIL import Image, ImageDraw

from tasks._visual_assets import _font, _to_png_bytes, _wrap_text, inject_vfs_png


def _draw_snowflake(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 13) -> None:
    """Crisp blue chilled-air circle badge with 6-spoke snowflake."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#0284c7", outline="#ffffff", width=2)
    for deg in (0, 60, 120):
        rad = math.radians(deg)
        dx, dy = int(round((r - 4) * math.cos(rad))), int(round((r - 4) * math.sin(rad)))
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill="#ffffff", width=2)


def _draw_lightning(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 13) -> None:
    """Crisp amber 3-phase power diamond badge with lightning bolt."""
    pts = [(cx, cy - r - 1), (cx + r + 1, cy), (cx, cy + r + 1), (cx - r - 1, cy)]
    d.polygon(pts, fill="#d97706", outline="#ffffff")
    bolt = [
        (cx + 2, cy - 7),
        (cx - 4, cy + 1),
        (cx + 1, cy + 1),
        (cx - 2, cy + 7),
        (cx + 4, cy - 1),
        (cx - 1, cy - 1),
    ]
    d.polygon(bolt, fill="#ffffff")


def _draw_hazard_triangle(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 14) -> None:
    """Crisp yellow-orange generator hazard triangle badge."""
    pts = [(cx, cy - r), (cx + r, cy + r - 2), (cx - r, cy + r - 2)]
    d.polygon(pts, fill="#facc15", outline="#b45309")
    d.line([pts[0], pts[1], pts[2], pts[0]], fill="#92400e", width=2)
    d.line([(cx, cy - 6), (cx, cy + 3)], fill="#111827", width=3)
    d.ellipse([cx - 2, cy + 5, cx + 2, cy + 9], fill="#111827")


def render_floorplan_blueprint_png(
    *,
    title: str,
    subtitle: str,
    rooms: Sequence[Dict[str, Any]],
    width: int = 560,
    height: int = 780,
) -> bytes:
    """Render a crisp 3-row x 4-column architectural floorplan with 2 corridors & wall doorways.

    Each room dict in `rooms` (12 items ordered row 0..2, col 0..3):
      - code: str (e.g. "R1")
      - door: "north" | "south"  (which wall has the doorway opening + swing arc)
      - chilled: bool  (blue snowflake circle)
      - power: bool    (amber lightning diamond)
      - generator: bool (yellow hazard triangle)
      - maintenance: bool (red diagonal hatch + red X)
    """
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)

    # Header bar
    d.rectangle([0, 0, width, 86], fill="#0f172a")
    d.text((22, 16), title, fill="#ffffff", font=_font(21, bold=True))
    d.text((22, 48), subtitle, fill="#cbd5e1", font=_font(13))

    # Geometry: 4 cols, 3 room rows separated by 2 corridors
    margin_x = 24
    grid_w = width - 2 * margin_x  # 512 -> 128 per room
    col_w = grid_w // 4
    room_h = 108
    corr_h = 62

    y_row0 = 104
    y_corr_n = y_row0 + room_h
    y_row1 = y_corr_n + corr_h
    y_corr_s = y_row1 + room_h
    y_row2 = y_corr_s + corr_h
    row_ys = [y_row0, y_row1, y_row2]

    # Draw corridors first
    d.rectangle([margin_x, y_corr_n, margin_x + grid_w, y_corr_n + corr_h], fill="#dbeafe", outline="#2563eb", width=2)
    d.text((margin_x + 174, y_corr_n + 22), "CORRIDOR NORTH", fill="#1d4ed8", font=_font(16, bold=True))

    d.rectangle([margin_x, y_corr_s, margin_x + grid_w, y_corr_s + corr_h], fill="#ccfbf1", outline="#0d9488", width=2)
    d.text((margin_x + 176, y_corr_s + 22), "CORRIDOR SOUTH", fill="#0f766e", font=_font(16, bold=True))

    # Draw rooms
    f_code = _font(19, bold=True)
    for idx, rm in enumerate(rooms):
        r = idx // 4
        c = idx % 4
        x0 = margin_x + c * col_w
        y0 = row_ys[r]
        x1 = x0 + col_w
        y1 = y0 + room_h

        bg = "#fee2e2" if rm.get("maintenance") else ("#fef9c3" if rm.get("generator") else "#ffffff")
        d.rectangle([x0, y0, x1, y1], fill=bg)

        # Red maintenance hatch + bold X behind code/icons
        if rm.get("maintenance"):
            for off in range(-room_h, col_w + room_h, 18):
                sx0 = max(x0 + 4, x0 + off)
                sy0 = y0 + max(4, -off)
                sx1 = min(x1 - 4, x0 + off + room_h)
                sy1 = y0 + min(room_h - 4, room_h - (off + room_h - col_w) if off + room_h > col_w else room_h)
                if sx0 < sx1 and sy0 < sy1:
                    d.line([(sx0, sy0), (sx1, sy1)], fill="#fca5a5", width=2)
            d.line([(x0 + 14, y0 + 14), (x1 - 14, y1 - 14)], fill="#dc2626", width=4)
            d.line([(x1 - 14, y0 + 14), (x0 + 14, y1 - 14)], fill="#dc2626", width=4)

        # Thick solid walls (width=5) with explicit DOORWAY GAP + bright green swing arc!
        wall_col = "#0f172a"
        # Left & right vertical walls (always solid)
        d.line([(x0, y0), (x0, y1)], fill=wall_col, width=5)
        d.line([(x1, y0), (x1, y1)], fill=wall_col, width=5)

        door = rm.get("door")  # "top" or "bottom"
        gap_w = 42
        gx0 = x0 + (col_w - gap_w) // 2
        gx1 = gx0 + gap_w

        # Top wall
        if door == "top":
            d.line([(x0, y0), (gx0, y0)], fill=wall_col, width=5)
            d.line([(gx1, y0), (x1, y0)], fill=wall_col, width=5)
            d.rectangle([gx0 + 2, y0 - 4, gx1 - 2, y0 + 4], fill="#dcfce7")
            d.line([(gx0, y0), (gx0, y0 - 14)], fill="#15803d", width=3)
            mx = (gx0 + gx1) // 2
            d.polygon([(mx, y0 - 15), (mx - 7, y0 - 5), (mx + 7, y0 - 5)], fill="#15803d")
        else:
            d.line([(x0, y0), (x1, y0)], fill=wall_col, width=5)

        # Bottom wall
        if door == "bottom":
            d.line([(x0, y1), (gx0, y1)], fill=wall_col, width=5)
            d.line([(gx1, y1), (x1, y1)], fill=wall_col, width=5)
            d.rectangle([gx0 + 2, y1 - 4, gx1 - 2, y1 + 4], fill="#dcfce7")
            d.line([(gx0, y1), (gx0, y1 + 14)], fill="#15803d", width=3)
            mx = (gx0 + gx1) // 2
            d.polygon([(mx, y1 + 15), (mx - 7, y1 + 5), (mx + 7, y1 + 5)], fill="#15803d")
        else:
            d.line([(x0, y1), (x1, y1)], fill=wall_col, width=5)

        # Room code pill in top-left of room
        d.rounded_rectangle([x0 + 8, y0 + 10, x0 + 52, y0 + 36], radius=5, fill="#f1f5f9", outline="#94a3b8", width=1)
        d.text((x0 + 14, y0 + 12), rm["code"], fill="#0f172a", font=f_code)

        # Visual capability icons centered in lower half of room
        icons: List[str] = []
        if rm.get("chilled"):
            icons.append("chilled")
        if rm.get("power"):
            icons.append("power")
        if rm.get("generator"):
            icons.append("generator")
        if icons:
            step = 36
            start_x = (x0 + x1) // 2 - (len(icons) - 1) * step // 2
            icy = y0 + 74
            for k, ic in enumerate(icons):
                icx = start_x + k * step
                if ic == "chilled":
                    _draw_snowflake(d, icx, icy, 14)
                elif ic == "power":
                    _draw_lightning(d, icx, icy, 14)
                elif ic == "generator":
                    _draw_hazard_triangle(d, icx, icy, 15)

    # Visual Legend Box at bottom
    ly = y_row2 + room_h + 24
    d.rounded_rectangle([margin_x, ly, width - margin_x, height - 18], radius=12, fill="#ffffff", outline="#cbd5e1", width=2)
    d.text((margin_x + 16, ly + 12), "BLUEPRINT LEGEND (VISUAL SYMBOLS)", fill="#0f172a", font=_font(14, bold=True))

    # Row 1 of legend
    _draw_snowflake(d, margin_x + 32, ly + 52, 12)
    d.text((margin_x + 52, ly + 44), "Chilled Air", fill="#1e293b", font=_font(14, bold=True))

    _draw_lightning(d, margin_x + 190, ly + 52, 12)
    d.text((margin_x + 210, ly + 44), "3-Phase Power", fill="#1e293b", font=_font(14, bold=True))

    _draw_hazard_triangle(d, margin_x + 365, ly + 52, 12)
    d.text((margin_x + 385, ly + 44), "Generator", fill="#1e293b", font=_font(14, bold=True))

    # Row 2 of legend
    d.rectangle([margin_x + 20, ly + 82, margin_x + 44, ly + 102], fill="#fee2e2", outline="#dc2626", width=2)
    d.line([(margin_x + 22, ly + 84), (margin_x + 42, ly + 100)], fill="#dc2626", width=2)
    d.line([(margin_x + 42, ly + 84), (margin_x + 22, ly + 100)], fill="#dc2626", width=2)
    d.text((margin_x + 52, ly + 84), "Red-X Maintenance (Offline)", fill="#991b1b", font=_font(13, bold=True))

    # Doorway symbol
    d.line([(margin_x + 276, ly + 92), (margin_x + 288, ly + 92)], fill="#0f172a", width=4)
    d.rectangle([margin_x + 289, ly + 88, margin_x + 311, ly + 96], fill="#dcfce7")
    d.polygon([(margin_x + 300, ly + 80), (margin_x + 295, ly + 88), (margin_x + 305, ly + 88)], fill="#15803d")
    d.line([(margin_x + 312, ly + 92), (margin_x + 324, ly + 92)], fill="#0f172a", width=4)
    d.text((margin_x + 332, ly + 84), "Open Doorway Direction", fill="#15803d", font=_font(13, bold=True))

    d.text((margin_x + 16, ly + 114), "Thick black lines are solid walls (no passage). Green arrows mark open doorways.", fill="#475569", font=_font(12))

    return _to_png_bytes(img)


def render_gantt_timeline_png(
    *,
    title: str,
    subtitle: str,
    tracks: Sequence[Dict[str, Any]],
    start_hour: int = 8,
    end_hour: int = 18,
    notes: Sequence[str] = (),
    width: int = 560,
    height: int = 760,
) -> bytes:
    """Render an UNLABELED multi-track visual Gantt timeline (30-min grid, NO timestamps on bars).

    Each track dict:
      - name: str
      - color: str hex
      - hatched: bool (optional, e.g. maintenance)
      - blocks: Sequence[Tuple[float, float]]  # hours in decimal, e.g. (8.5, 10.0)
    """
    img = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, 86], fill="#0f172a")
    d.text((22, 16), title, fill="#ffffff", font=_font(21, bold=True))
    d.text((22, 48), subtitle, fill="#cbd5e1", font=_font(13))

    left_x = 118
    right_x = width - 24
    chart_w = right_x - left_x  # 418 px across 10 hours (20 half-hour slots -> ~20.9px/slot)
    top_y = 136
    row_h = 74
    n_tracks = len(tracks)
    bot_y = top_y + n_tracks * row_h

    total_h = float(end_hour - start_hour)

    def hx(hr: float) -> int:
        return int(round(left_x + ((hr - start_hour) / total_h) * chart_w))

    # Background zebra strips
    for i in range(n_tracks):
        ry0 = top_y + i * row_h
        d.rectangle([left_x, ry0, right_x, ry0 + row_h], fill="#f8fafc" if i % 2 == 0 else "#ffffff")
        d.line([(16, ry0 + row_h), (right_x, ry0 + row_h)], fill="#e2e8f0", width=1)

    # Vertical gridlines every 30 min (crisp solid on full hours, dashed on :30)
    f_hr = _font(12, bold=True)
    for half_idx in range(int(total_h * 2) + 1):
        hr = start_hour + half_idx * 0.5
        x = hx(hr)
        is_even_hr = (half_idx % 4 == 0)
        is_full_hr = (half_idx % 2 == 0)
        if is_full_hr:
            d.line([(x, top_y - 8), (x, bot_y + 8)], fill="#94a3b8" if is_even_hr else "#cbd5e1", width=2 if is_even_hr else 1)
            lbl = f"{int(hr):02d}"
            d.text((x - 8, top_y - 28), lbl, fill="#0f172a" if is_even_hr else "#64748b", font=f_hr)
            d.text((x - 8, bot_y + 12), lbl, fill="#0f172a" if is_even_hr else "#64748b", font=f_hr)
        else:
            # 30-min dotted tick line
            for yy in range(top_y, bot_y, 8):
                d.line([(x, yy), (x, min(yy + 4, bot_y))], fill="#cbd5e1", width=1)

    d.rectangle([left_x, top_y, right_x, bot_y], outline="#334155", width=2)

    # Draw track labels and unlabeled colored busy blocks
    f_tr = _font(14, bold=True)
    for i, tr in enumerate(tracks):
        ry0 = top_y + i * row_h
        d.text((16, ry0 + 26), tr["name"], fill="#0f172a", font=f_tr)
        col = tr["color"]
        hatched = bool(tr.get("hatched"))
        for b0, b1 in tr.get("blocks") or []:
            x0, x1 = hx(b0), hx(b1)
            by0, by1 = ry0 + 14, ry0 + row_h - 14
            d.rounded_rectangle([x0 + 1, by0, x1 - 1, by1], radius=5, fill=col, outline="#0f172a" if hatched else col, width=2 if hatched else 1)
            if hatched:
                for off in range(-40, (x1 - x0) + 40, 10):
                    lx0 = max(x0 + 3, x0 + off)
                    ly0 = by0 + max(2, -off)
                    lx1 = min(x1 - 3, x0 + off + (by1 - by0))
                    ly1 = by0 + min(by1 - by0 - 2, (by1 - by0) - max(0, (x0 + off + (by1 - by0)) - (x1 - 3)))
                    if lx0 < lx1 and ly0 < ly1:
                        d.line([(lx0, ly0), (lx1, ly1)], fill="#ffffff", width=2)

    # Legend & notes box
    ly = bot_y + 42
    d.rounded_rectangle([20, ly, width - 20, height - 18], radius=12, fill="#f8fafc", outline="#cbd5e1", width=2)
    d.text((34, ly + 12), "TIMELINE KEY (HOURS 08:00–18:00 · DOTTED = 30 MIN)", fill="#0f172a", font=_font(13, bold=True))
    d.rectangle([34, ly + 38, 58, ly + 54], fill="#2563eb")
    d.text((66, ly + 38), "Solid Bar = Occupied / Busy", fill="#1e293b", font=_font(13, bold=True))
    d.rectangle([280, ly + 38, 304, ly + 54], fill="#dc2626", outline="#0f172a", width=1)
    d.text((312, ly + 38), "Red Hatch = Power Outage", fill="#991b1b", font=_font(13, bold=True))
    d.rectangle([34, ly + 64, 58, ly + 80], fill="#ffffff", outline="#94a3b8", width=1)
    d.text((66, ly + 64), "White Space = Free / Available", fill="#15803d", font=_font(13, bold=True))

    ny = ly + 94
    f_n = _font(13)
    for note in notes:
        for ln in _wrap_text(d, note, f_n, width - 72):
            d.text((34, ny), ln, fill="#334155", font=f_n)
            ny += 20

    return _to_png_bytes(img)


def render_annotated_sheet_png(
    *,
    header: str,
    subheader: str,
    items: Sequence[Dict[str, Any]],
    seal: Optional[Tuple[str, str]] = None,  # (text, color_hex) circular seal
    void_watermark: Optional[str] = None,     # e.g. "VOID — SUPERSEDED"
    footer_lines: Sequence[str] = (),
    accent_bg: str = "#0f172a",
    width: int = 540,
    height: int = 760,
) -> bytes:
    """Render an annotated invoice/adjustment sheet supporting red-pen strikethroughs,
    margin arrow corrections (old -> new), circular seal, and diagonal VOID watermark.

    Each item dict:
      - label: str
      - value: str
      - strike_row: bool (draw bold red pen strike across the ENTIRE row!)
      - old_value: Optional[str] (if set, draws red strike on old_value + red arrow -> value!)
      - bold: bool
      - divider_before: bool
    """
    img = Image.new("RGBA", (width, height), "#ffffff")
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, 96], fill=accent_bg)
    d.text((24, 18), header, fill="#ffffff", font=_font(20, bold=True))
    d.text((24, 54), subheader, fill="#cbd5e1", font=_font(13))

    y = 126
    f_lbl = _font(17)
    f_lbl_b = _font(17, bold=True)
    f_val = _font(18, bold=True)
    for it in items:
        if it.get("divider_before"):
            d.line([(24, y - 8), (width - 24, y - 8)], fill="#cbd5e1", width=2)
            y += 10
        lbl = str(it.get("label") or "")
        val = str(it.get("value") or "")
        old_val = it.get("old_value")
        strike_row = bool(it.get("strike_row"))
        is_b = bool(it.get("bold"))

        d.text((28, y), lbl, fill="#475569" if strike_row else "#0f172a", font=f_lbl_b if is_b else f_lbl)

        if old_val:
            # Draw old_value struck in red, then bold red arrow -> new value
            ov_txt = str(old_val)
            nv_txt = str(val)
            nv_bb = d.textbbox((0, 0), nv_txt, font=f_val)
            nv_w = nv_bb[2] - nv_bb[0]
            nx = width - 28 - nv_w
            d.rounded_rectangle([nx - 8, y - 4, width - 20, y + 26], radius=6, fill="#fef2f2", outline="#dc2626", width=2)
            d.text((nx, y), nv_txt, fill="#b91c1c", font=f_val)
            # Arrow
            ax1 = nx - 14
            ax0 = ax1 - 24
            ay = y + 11
            d.line([(ax0, ay), (ax1, ay)], fill="#dc2626", width=3)
            d.polygon([(ax1, ay), (ax1 - 7, ay - 5), (ax1 - 7, ay + 5)], fill="#dc2626")
            # Old value with thick red strike
            ov_bb = d.textbbox((0, 0), ov_txt, font=f_lbl)
            ov_w = ov_bb[2] - ov_bb[0]
            ox = ax0 - 10 - ov_w
            d.text((ox, y + 1), ov_txt, fill="#64748b", font=f_lbl)
            d.line([(ox - 4, y + 12), (ox + ov_w + 4, y + 8)], fill="#dc2626", width=3)
            d.line([(ox - 4, y + 8), (ox + ov_w + 4, y + 14)], fill="#dc2626", width=2)
        else:
            v_bb = d.textbbox((0, 0), val, font=f_val)
            vw = v_bb[2] - v_bb[0]
            d.text((width - 28 - vw, y), val, fill="#64748b" if strike_row else "#0f172a", font=f_val)

        if strike_row:
            # Unmistakable thick red pen strikethrough + left-margin X
            d.line([(20, y + 12), (width - 20, y + 10)], fill="#dc2626", width=4)
            d.line([(20, y + 15), (width - 20, y + 13)], fill="#ef4444", width=2)

        y += 56

    # Circular seal (lower right)
    if seal:
        stxt, scol = seal
        cx, cy, sr = width - 108, height - 165, 58
        d.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], outline=scol, width=4)
        d.ellipse([cx - sr + 6, cy - sr + 6, cx + sr - 6, cy + sr - 6], outline=scol, width=2)
        lines = stxt.split("\n")
        f_s = _font(13, bold=True)
        sy = cy - len(lines) * 9
        for ln in lines:
            bb = d.textbbox((0, 0), ln, font=f_s)
            d.text((cx - (bb[2] - bb[0]) // 2, sy), ln, fill=scol, font=f_s)
            sy += 19

    # Footer notes
    fy = height - 88
    f_ft = _font(13)
    for ln in footer_lines:
        for wl in _wrap_text(d, ln, f_ft, width - 56):
            d.text((28, fy), wl, fill="#475569", font=f_ft)
            fy += 20

    # Translucent diagonal VOID watermark overlay
    if void_watermark:
        ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        f_vw = _font(44, bold=True)
        bb = od.textbbox((0, 0), void_watermark, font=f_vw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        box_w, box_h = tw + 44, th + 28
        stamp_img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp_img)
        sd.rounded_rectangle([4, 4, box_w - 4, box_h - 4], radius=10, fill=(220, 38, 38, 36), outline=(220, 38, 38, 210), width=6)
        sd.text((22, 12), void_watermark, fill=(220, 38, 38, 215), font=f_vw)
        rot = stamp_img.rotate(26, expand=True, resample=Image.BICUBIC)
        px = (width - rot.width) // 2
        py = (height - rot.height) // 2 - 20
        ov.paste(rot, (px, py), rot)
        img = Image.alpha_composite(img, ov)

    return _to_png_bytes(img.convert("RGB"))


def render_vendor_badge_matrix_png(
    *,
    title: str,
    subtitle: str,
    vendors: Sequence[Dict[str, Any]],
    width: int = 540,
    height: int = 760,
) -> bytes:
    """Render a purely visual Vendor Tier & Compliance Status Matrix (shapes/colors only, no tier text in rows).

    Each vendor dict:
      - name: str
      - account: str
      - invoice_amt: str
      - tier: 1 (green hexagon) | 2 (blue square)
      - review_hold: bool (True -> orange dot; False -> green checkmark)
    """
    img = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, 88], fill="#0f172a")
    d.text((24, 16), title, fill="#ffffff", font=_font(20, bold=True))
    d.text((24, 50), subtitle, fill="#cbd5e1", font=_font(13))

    # Column headers
    y0 = 112
    d.rectangle([20, y0, width - 20, y0 + 38], fill="#e2e8f0")
    f_h = _font(14, bold=True)
    d.text((34, y0 + 10), "Vendor & Payee", fill="#0f172a", font=f_h)
    d.text((274, y0 + 10), "Due", fill="#0f172a", font=f_h)
    d.text((356, y0 + 10), "Tier", fill="#0f172a", font=f_h)
    d.text((436, y0 + 10), "Status", fill="#0f172a", font=f_h)

    y = y0 + 42
    row_h = 84
    for i, v in enumerate(vendors):
        bg = "#f8fafc" if i % 2 == 0 else "#ffffff"
        d.rectangle([20, y, width - 20, y + row_h], fill=bg, outline="#e2e8f0", width=1)
        d.text((34, y + 18), v["name"], fill="#0f172a", font=_font(16, bold=True))
        d.text((34, y + 46), v["account"], fill="#475569", font=_font(13))
        d.text((266, y + 30), v["invoice_amt"], fill="#0f172a", font=_font(16, bold=True))

        # Tier shape (cx=376, cy=y+42)
        tcx, tcy = 376, y + 42
        if v.get("tier") == 1:
            # Green Hexagon
            r = 18
            pts = [(tcx + int(r * math.cos(math.radians(60 * k))), tcy + int(r * math.sin(math.radians(60 * k)))) for k in range(6)]
            d.polygon(pts, fill="#16a34a", outline="#14532d")
        else:
            # Blue Square
            r = 16
            d.rectangle([tcx - r, tcy - r, tcx + r, tcy + r], fill="#2563eb", outline="#1e3a8a", width=2)

        # Status symbol (cx=462, cy=y+42)
        scx, scy = 462, y + 42
        if v.get("review_hold"):
            # Bold Orange Compliance-Review Dot
            d.ellipse([scx - 16, scy - 16, scx + 16, scy + 16], fill="#ea580c", outline="#9a3412", width=3)
        else:
            # Green Cleared Checkmark inside light green circle
            d.ellipse([scx - 16, scy - 16, scx + 16, scy + 16], fill="#dcfce7", outline="#16a34a", width=2)
            d.line([(scx - 8, scy + 1), (scx - 2, scy + 7), (scx + 9, scy - 6)], fill="#15803d", width=4)

        y += row_h

    # Visual Legend at bottom
    ly = y + 26
    d.rounded_rectangle([20, ly, width - 20, height - 20], radius=12, fill="#f8fafc", outline="#cbd5e1", width=2)
    d.text((36, ly + 14), "VISUAL STATUS LEGEND (NO TEXT OVERRIDES)", fill="#0f172a", font=_font(14, bold=True))

    # Tier 1 hex
    r = 12
    hx, hy = 48, ly + 56
    d.polygon([(hx + int(r * math.cos(math.radians(60 * k))), hy + int(r * math.sin(math.radians(60 * k)))) for k in range(6)], fill="#16a34a", outline="#14532d")
    d.text((70, ly + 48), "Tier-1 Strategic Vendor", fill="#1e293b", font=_font(14, bold=True))

    # Tier 2 square
    d.rectangle([286, ly + 44, 310, ly + 68], fill="#2563eb", outline="#1e3a8a", width=2)
    d.text((320, ly + 48), "Tier-2 Standard Vendor", fill="#1e293b", font=_font(14, bold=True))

    # Cleared check
    d.ellipse([36, ly + 86, 60, ly + 110], fill="#dcfce7", outline="#16a34a", width=2)
    d.line([(42, ly + 98), (46, ly + 103), (54, ly + 93)], fill="#15803d", width=3)
    d.text((70, ly + 90), "Cleared for Policy Limit", fill="#15803d", font=_font(14, bold=True))

    # Orange review dot
    d.ellipse([286, ly + 86, 310, ly + 110], fill="#ea580c", outline="#9a3412", width=2)
    d.text((320, ly + 90), "Active Review Hold", fill="#c2410c", font=_font(14, bold=True))

    return _to_png_bytes(img)


def render_unlabeled_bar_chart_png(
    *,
    title: str,
    subtitle: str,
    bars: Sequence[Tuple[str, float, str]],
    threshold: Optional[Tuple[float, str]] = None,
    y_max: float = 2000.0,
    major_step: float = 400.0,
    minor_step: float = 200.0,
    prefix: str = "¥",
    callout_lines: Sequence[str] = (),
    width: int = 540,
    height: int = 760,
) -> bytes:
    """Render an UNLABELED visual bar chart with explicit minor dashed ticks and unobstructed threshold pill."""
    img = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, 86], fill="#0f172a")
    d.text((22, 16), title, fill="#ffffff", font=_font(21, bold=True))
    d.text((22, 48), subtitle, fill="#cbd5e1", font=_font(13))

    cx0, cy0, cx1, cy1 = 80, 126, width - 26, 486
    d.rectangle([cx0, cy0, cx1, cy1], fill="#f8fafc", outline="#cbd5e1", width=1)

    def sy(val: float) -> int:
        return int(round(cy1 - (val / y_max) * (cy1 - cy0)))

    # Minor & major gridlines
    f_ax = _font(13, bold=True)
    f_ax_m = _font(11)
    v = 0.0
    while v <= y_max + 1e-6:
        gy = sy(v)
        is_maj = abs(v % major_step) < 1e-6
        if is_maj:
            d.line([(cx0, gy), (cx1, gy)], fill="#94a3b8", width=2)
            lbl = f"{prefix}{int(round(v))}"
            bb = d.textbbox((0, 0), lbl, font=f_ax)
            d.text((cx0 - 10 - (bb[2] - bb[0]), gy - 8), lbl, fill="#0f172a", font=f_ax)
        else:
            for xx in range(cx0, cx1, 10):
                d.line([(xx, gy), (min(xx + 5, cx1), gy)], fill="#cbd5e1", width=1)
            lbl = f"{int(round(v))}"
            bb = d.textbbox((0, 0), lbl, font=f_ax_m)
            d.text((cx0 - 10 - (bb[2] - bb[0]), gy - 6), lbl, fill="#64748b", font=f_ax_m)
        v += minor_step

    d.line([(cx0, cy1), (cx1, cy1)], fill="#334155", width=2)
    d.line([(cx0, cy0), (cx0, cy1)], fill="#334155", width=2)

    n = max(1, len(bars))
    slot_w = (cx1 - cx0 - 20) // n
    bar_w = max(32, slot_w - 22)
    f_lbl = _font(15, bold=True)
    for i, (lbl, val, col) in enumerate(bars):
        bx0 = cx0 + 16 + i * slot_w
        by0 = sy(val)
        d.rectangle([bx0, by0, bx0 + bar_w, cy1 - 1], fill=col, outline="#0f172a", width=1)
        bb = d.textbbox((0, 0), lbl, font=f_lbl)
        d.text((bx0 + (bar_w - (bb[2] - bb[0])) // 2, cy1 + 10), lbl, fill="#0f172a", font=f_lbl)

    if threshold is not None:
        tval, tlbl = threshold
        ty = sy(tval)
        for xx in range(cx0, cx1, 14):
            d.line([(xx, ty), (min(xx + 8, cx1), ty)], fill="#dc2626", width=3)
        # Place pill cleanly above chart top-right so ZERO bar tops are ever obscured!
        bb = d.textbbox((0, 0), tlbl, font=_font(13, bold=True))
        pw = (bb[2] - bb[0]) + 22
        px0 = cx1 - pw
        d.rounded_rectangle([px0, cy0 - 30, cx1, cy0 - 6], radius=6, fill="#fee2e2", outline="#dc2626", width=2)
        d.text((px0 + 11, cy0 - 26), tlbl, fill="#991b1b", font=_font(13, bold=True))

    ly = cy1 + 48
    d.rounded_rectangle([20, ly, width - 20, height - 20], radius=12, fill="#f8fafc", outline="#cbd5e1", width=2)
    ny = ly + 18
    f_n = _font(14)
    for cl in callout_lines:
        for ln in _wrap_text(d, cl, f_n, width - 72):
            d.text((36, ny), ln, fill="#1e293b", font=f_n)
            ny += 24

    return _to_png_bytes(img)


def render_rack_panel_png(
    *,
    title: str,
    subtitle: str,
    rows: Sequence[str],
    cols: Sequence[int],
    grid: Dict[str, Tuple[str, bool, bool]],
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a crisp visual server-rack status panel (LED circle + vertical breaker + corner link badge)."""
    img = Image.new("RGB", (width, height), "#f1f5f9")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 128], fill="#0f172a")
    d.text((38, 22), title, fill="#ffffff", font=_font(34, bold=True))
    d.text((38, 72), subtitle, fill="#94a3b8", font=_font(21))

    nr, nc = len(rows), len(cols)
    x0, y0 = 36, 156
    gap = 10
    cw = (width - 2 * x0 - (nc - 1) * gap) // nc
    ch = (1186 - y0 - (nr - 1) * gap) // nr
    led_col = {"green": "#16a34a", "amber": "#d97706", "red": "#dc2626"}

    for ri, r in enumerate(rows):
        for ci, c in enumerate(cols):
            code = f"{r}{c}"
            led, tog_up, link_solid = grid[code]
            bx = x0 + ci * (cw + gap)
            by = y0 + ri * (ch + gap)
            d.rounded_rectangle([bx, by, bx + cw, by + ch], radius=14, fill="#ffffff", outline="#94a3b8", width=3)
            d.text((bx + 12, by + 10), code, fill="#0f172a", font=_font(26, bold=True))
            # Top-right link badge
            lx, ly = bx + cw - 28, by + 25
            if link_solid:
                d.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], fill="#2563eb", outline="#1d4ed8", width=3)
            else:
                d.ellipse([lx - 11, ly - 11, lx + 11, ly + 11], fill="#ffffff", outline="#64748b", width=4)
            # LED circle on left half
            cx, cy = bx + int(cw * 0.30), by + int(ch * 0.60)
            rad = min(28, int(min(cw, ch) * 0.16))
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=led_col[led], outline="#0f172a", width=4)
            # Vertical breaker switch on right half
            tx = bx + int(cw * 0.72)
            th = min(84, int(ch * 0.44))
            ty = cy - th // 2
            d.rounded_rectangle([tx - 15, ty, tx + 15, ty + th], radius=12, fill="#e2e8f0", outline="#475569", width=3)
            kh = th // 2 - 2
            if tog_up:
                d.rounded_rectangle([tx - 18, ty - 2, tx + 18, ty + kh], radius=8, fill="#0f172a", outline="#0f172a", width=2)
                d.polygon([(tx, ty + 7), (tx - 8, ty + kh - 10), (tx + 8, ty + kh - 10)], fill="#ffffff")
            else:
                d.rounded_rectangle([tx - 18, ty + th - kh, tx + 18, ty + th + 2], radius=8, fill="#64748b", outline="#334155", width=2)
                d.polygon([(tx, ty + th - 7), (tx - 8, ty + th - kh + 10), (tx + 8, ty + th - kh + 10)], fill="#ffffff")

    d.rounded_rectangle([36, 1212, width - 36, height - 30], radius=16, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((64, 1232), "VISUAL KEY (Zero Text Labels on Tiles):", fill="#0f172a", font=_font(23, bold=True))
    d.text((64, 1272), "Left LED: Green = Healthy  |  Amber = Warning  |  Red = Fault", fill="#334155", font=_font(21))
    d.text((64, 1308), "Right Breaker: UP arrow (top) = Power ON  |  DOWN arrow (bottom) = Power OFF", fill="#334155", font=_font(21))
    d.text((64, 1344), "Top-Right Badge: Solid Blue Dot = Uplinks Active  |  Hollow Ring = Offline", fill="#334155", font=_font(21))
    return _to_png_bytes(img)


def render_maze_floorplan_png(
    *,
    title: str,
    subtitle: str,
    doors: Sequence[Tuple[Tuple[int, int], Tuple[int, int]]],
    vent_cells: Sequence[Tuple[int, int]],
    power_cells: Sequence[Tuple[int, int]],
    redx_cells: Sequence[Tuple[int, int]],
    entry_cell: Tuple[int, int] = (4, 0),
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a 5x5 architectural maze floorplan with crisp solid walls, green doorways, icons, and offline Red-X."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 130], fill="#0f172a")
    d.text((40, 24), title, fill="#ffffff", font=_font(33, bold=True))
    d.text((40, 74), subtitle, fill="#94a3b8", font=_font(20))

    door_set = {tuple(sorted((a, b))) for a, b in doors}
    vent_s, pow_s, redx_s = set(vent_cells), set(power_cells), set(redx_cells)
    x0, y0, cell = 90, 180, 180

    for r in range(5):
        for c in range(5):
            rx, ry = x0 + c * cell, y0 + r * cell
            bg = "#fef2f2" if (r, c) in redx_s else ("#ecfdf5" if (r, c) == entry_cell else "#ffffff")
            d.rectangle([rx, ry, rx + cell, ry + cell], fill=bg)
            code = f"R{r * 5 + c + 1}"
            d.text((rx + 14, ry + 12), code, fill="#0f172a", font=_font(26, bold=True))
            if (r, c) == entry_cell:
                d.text((rx + 14, ry + 132), "ENTRY", fill="#15803d", font=_font(22, bold=True))
            if (r, c) in vent_s:
                d.ellipse([rx + 28, ry + 66, rx + 72, ry + 110], fill="#2563eb", outline="#1e3a8a", width=3)
            if (r, c) in pow_s:
                cx, cy = rx + 126, ry + 88
                d.polygon([(cx, cy - 22), (cx + 22, cy), (cx, cy + 22), (cx - 22, cy)], fill="#f59e0b", outline="#92400e", width=3)
            if (r, c) in redx_s:
                # Offset below room code so R7 / R19 stay 100% readable!
                d.line([(rx + 26, ry + 52), (rx + cell - 26, ry + cell - 22)], fill="#dc2626", width=7)
                d.line([(rx + 26, ry + cell - 22), (rx + cell - 26, ry + 52)], fill="#dc2626", width=7)

    d.rectangle([x0, y0, x0 + 5 * cell, y0 + 5 * cell], outline="#0f172a", width=10)
    ex = x0 + entry_cell[1] * cell
    ey = y0 + (entry_cell[0] + 1) * cell
    d.line([(ex + 52, ey), (ex + cell - 52, ey)], fill="#16a34a", width=12)

    for r in range(5):
        for c in range(5):
            rx, ry = x0 + c * cell, y0 + r * cell
            if c < 4:
                edge = tuple(sorted(((r, c), (r, c + 1))))
                if edge in door_set:
                    d.line([(rx + cell, ry), (rx + cell, ry + 48)], fill="#0f172a", width=8)
                    d.line([(rx + cell, ry + 48), (rx + cell, ry + cell - 48)], fill="#16a34a", width=10)
                    d.line([(rx + cell, ry + cell - 48), (rx + cell, ry + cell)], fill="#0f172a", width=8)
                else:
                    d.line([(rx + cell, ry), (rx + cell, ry + cell)], fill="#0f172a", width=9)
            if r < 4:
                edge = tuple(sorted(((r, c), (r + 1, c))))
                if edge in door_set:
                    d.line([(rx, ry + cell), (rx + 48, ry + cell)], fill="#0f172a", width=8)
                    d.line([(rx + 48, ry + cell), (rx + cell - 48, ry + cell)], fill="#16a34a", width=10)
                    d.line([(rx + cell - 48, ry + cell), (rx + cell, ry + cell)], fill="#0f172a", width=8)
                else:
                    d.line([(rx, ry + cell), (rx + cell, ry + cell)], fill="#0f172a", width=9)

    d.rounded_rectangle([40, 1140, width - 40, height - 36], radius=16, fill="#ffffff", outline="#cbd5e1", width=3)
    ny = 1166
    for i, fl in enumerate(footer_lines):
        d.text((68, ny), fl, fill="#0f172a" if i == 0 else "#334155", font=_font(22, bold=(i == 0 or i == len(footer_lines) - 1)))
        ny += 42
    return _to_png_bytes(img)


def render_telemetry_4state_grid_png(
    *,
    title: str,
    subtitle: str,
    grid: Dict[str, str],
    rows: Sequence[str] = ("A", "B", "C", "D"),
    cols: Sequence[int] = (1, 2, 3, 4, 5),
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a 4x5 pure-glyph telemetry grid (OK=Green Circle, WARN=Amber Triangle, FAULT=Red Square, OFFLINE=Slate Slashed Ring)."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 150], fill="#0f172a")
    d.text((44, 28), title, fill="#ffffff", font=_font(36, bold=True))
    d.text((44, 86), subtitle, fill="#93c5fd", font=_font(24, bold=True))

    x0, y0 = 120, 235
    cw, ch = 178, 195
    # Column headers
    for ci, col in enumerate(cols):
        cx = x0 + ci * cw + cw // 2
        d.text((cx - 12, y0 - 52), str(col), fill="#0f172a", font=_font(34, bold=True))
    # Row headers + cells
    for ri, row in enumerate(rows):
        ry = y0 + ri * ch
        d.text((48, ry + ch // 2 - 20), row, fill="#0f172a", font=_font(34, bold=True))
        for ci, col in enumerate(cols):
            rx = x0 + ci * cw
            slot = f"{row}{col}"
            st = str(grid.get(slot, "ok")).lower()
            d.rounded_rectangle([rx + 8, ry + 8, rx + cw - 8, ry + ch - 8], radius=16, fill="#ffffff", outline="#cbd5e1", width=3)
            d.text((rx + 20, ry + 16), slot, fill="#475569", font=_font(22, bold=True))
            cx, cy = rx + cw // 2, ry + ch // 2 + 12
            if st == "ok":
                d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill="#16a34a", outline="#14532d", width=4)
            elif st == "warn":
                d.polygon([(cx, cy - 36), (cx + 38, cy + 30), (cx - 38, cy + 30)], fill="#f59e0b", outline="#92400e", width=4)
            elif st == "fault":
                d.rectangle([cx - 32, cy - 32, cx + 32, cy + 32], fill="#dc2626", outline="#7f1d1d", width=4)
            elif st == "offline":
                d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill="#e2e8f0", outline="#334155", width=7)
                d.line([(cx - 24, cy + 24), (cx + 24, cy - 24)], fill="#334155", width=7)

    # Pure visual legend box
    ly = y0 + len(rows) * ch + 34
    d.rounded_rectangle([44, ly, width - 44, height - 40], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((74, ly + 22), "GLYPH LEGEND", fill="#0f172a", font=_font(24, bold=True))
    leg_y = ly + 92
    # OK
    d.ellipse([86 - 18, leg_y - 18, 86 + 18, leg_y + 18], fill="#16a34a", outline="#14532d", width=3)
    d.text((118, leg_y - 14), "OK", fill="#0f172a", font=_font(24, bold=True))
    # WARN
    d.polygon([(270, leg_y - 20), (290, leg_y + 16), (250, leg_y + 16)], fill="#f59e0b", outline="#92400e", width=3)
    d.text((304, leg_y - 14), "WARN", fill="#0f172a", font=_font(24, bold=True))
    # FAULT
    d.rectangle([488 - 17, leg_y - 17, 488 + 17, leg_y + 17], fill="#dc2626", outline="#7f1d1d", width=3)
    d.text((520, leg_y - 14), "FAULT", fill="#0f172a", font=_font(24, bold=True))
    # OFFLINE
    d.ellipse([726 - 18, leg_y - 18, 726 + 18, leg_y + 18], fill="#e2e8f0", outline="#334155", width=5)
    d.line([(713, leg_y + 13), (739, leg_y - 13)], fill="#334155", width=5)
    d.text((760, leg_y - 14), "OFFLINE", fill="#0f172a", font=_font(24, bold=True))
    fy = leg_y + 48
    for fl in footer_lines:
        d.text((74, fy), fl, fill="#334155", font=_font(22))
        fy += 36
    return _to_png_bytes(img)


def _draw_styled_arrow(
    d: ImageDraw.ImageDraw,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    *,
    style: str,
    label: str,
    label_t: float = 0.5,
    perp_offset: float = 0.0,
    curve_offset: float = 0.0,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy) or 1.0
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    color = {"tunnel": "#1d4ed8", "bridge": "#15803d", "surface": "#d97706"}.get(style, "#334155")

    # Control point for optional quadratic Bezier curve
    cx_ctrl = (x1 + x2) / 2.0 + px * curve_offset
    cy_ctrl = (y1 + y2) / 2.0 + py * curve_offset

    def _pt(t: float) -> Tuple[float, float]:
        mt = 1.0 - t
        return (
            mt * mt * x1 + 2.0 * mt * t * cx_ctrl + t * t * x2,
            mt * mt * y1 + 2.0 * mt * t * cy_ctrl + t * t * y2,
        )

    # Sample polyline trimmed to avoid node circles (r=62)
    raw_pts = [_pt(i / 80.0) for i in range(81)]
    pts = [q for q in raw_pts if math.hypot(q[0] - x1, q[1] - y1) >= 60.0 and math.hypot(q[0] - x2, q[1] - y2) >= 64.0]
    if len(pts) < 2:
        pts = [(x1 + ux * 60, y1 + uy * 60), (x2 - ux * 64, y2 - uy * 64)]

    # Cumulative arc-length parameterization
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total_len = cum[-1] or 1.0

    def _at_s(s: float) -> Tuple[float, float]:
        if s <= 0:
            return pts[0]
        if s >= total_len:
            return pts[-1]
        for i in range(1, len(cum)):
            if cum[i] >= s:
                seg = cum[i] - cum[i - 1] or 1.0
                f = (s - cum[i - 1]) / seg
                return (pts[i - 1][0] + f * (pts[i][0] - pts[i - 1][0]), pts[i - 1][1] + f * (pts[i][1] - pts[i - 1][1]))
        return pts[-1]

    if style == "tunnel":
        for i in range(len(pts) - 1):
            d.line([pts[i], pts[i + 1]], fill=color, width=8)
    elif style == "bridge":
        pos = 0.0
        while pos < total_len:
            a, b = pos, min(total_len, pos + 24.0)
            p_a, p_b = _at_s(a), _at_s(b)
            d.line([p_a, p_b], fill=color, width=9)
            pos += 40.0
    else:
        pos = 6.0
        while pos < total_len - 8:
            qx, qy = _at_s(pos)
            d.ellipse([qx - 6, qy - 6, qx + 6, qy + 6], fill=color)
            pos += 20.0

    # Tangent at end for arrowhead
    ex, ey = pts[-1]
    bx, by = _at_s(max(0.0, total_len - 18.0))
    tdx, tdy = ex - bx, ey - by
    td = math.hypot(tdx, tdy) or 1.0
    tux, tuy = tdx / td, tdy / td
    tpx, tpy = -tuy, tux
    ah, aw = 20.0, 12.0
    tip = (ex + tux * 4, ey + tuy * 4)
    left = (ex - tux * ah + tpx * aw, ey - tuy * ah + tpy * aw)
    right = (ex - tux * ah - tpx * aw, ey - tuy * ah - tpy * aw)
    d.polygon([tip, left, right], fill=color)

    # White pill weight label at label_t along trimmed curve
    lx, ly = _at_s(total_len * label_t)
    mx = lx + px * perp_offset
    my = ly + py * perp_offset
    d.rounded_rectangle([mx - 36, my - 20, mx + 36, my + 20], radius=10, fill="#ffffff", outline=color, width=3)
    d.text((mx - 26, my - 15), label, fill="#0f172a", font=_font(24, bold=True))


def render_weighted_graph_png(
    *,
    title: str,
    subtitle: str,
    nodes: Sequence[Dict[str, Any]],
    edges: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a crisp directed relay network with 3 visually distinct edge styles (tunnel/bridge/surface), weights, clearance badges, and Cold-Storage snowflakes."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 145], fill="#0f172a")
    d.text((44, 26), title, fill="#ffffff", font=_font(35, bold=True))
    d.text((44, 82), subtitle, fill="#93c5fd", font=_font(22, bold=True))

    pos_map = {n["id"]: (float(n["x"]), float(n["y"])) for n in nodes}
    for e in edges:
        _draw_styled_arrow(
            d,
            pos_map[e["u"]],
            pos_map[e["v"]],
            style=str(e["style"]),
            label=str(e["label"]),
            label_t=float(e.get("label_t", 0.5)),
            perp_offset=float(e.get("perp_offset", 0.0)),
            curve_offset=float(e.get("curve_offset", 0.0)),
        )

    for n in nodes:
        cx, cy = int(n["x"]), int(n["y"])
        is_end = n["id"] in ("S", "T")
        fill = "#0f172a" if is_end else ("#eff6ff" if n.get("cold") else "#ffffff")
        outline = "#0f172a" if is_end else ("#2563eb" if n.get("cold") else "#334155")
        r = 56
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=outline, width=5)
        d.text((cx - (14 if len(n["id"]) == 1 else 22), cy - 30 if not is_end else cy - 20), n["id"], fill="#ffffff" if is_end else "#0f172a", font=_font(36, bold=True))
        if n.get("clearance_label"):
            d.text((cx - 32, cy + 8), str(n["clearance_label"]), fill="#475569", font=_font(22, bold=True))
        if n.get("cold"):
            # Crisp blue snowflake badge at top-right of node
            sx, sy = cx + 44, cy - 42
            d.ellipse([sx - 24, sy - 24, sx + 24, sy + 24], fill="#ffffff", outline="#2563eb", width=4)
            _draw_snowflake(d, sx, sy, r=14)

    # Legend card
    ly = 1110
    d.rounded_rectangle([40, ly, width - 40, height - 34], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((70, ly + 22), "CORRIDOR & NODE LEGEND", fill="#0f172a", font=_font(24, bold=True))
    # Tunnel solid blue
    d.line([(70, ly + 82), (160, ly + 82)], fill="#1d4ed8", width=8)
    d.text((174, ly + 66), "Blue Solid = Tunnel", fill="#0f172a", font=_font(22, bold=True))
    # Bridge dashed green
    for xk in (455, 495, 535):
        d.line([(xk, ly + 82), (xk + 24, ly + 82)], fill="#15803d", width=9)
    d.text((574, ly + 66), "Green Dashed = Bridge", fill="#0f172a", font=_font(22, bold=True))
    # Surface dotted amber
    for xk in range(74, 158, 20):
        d.ellipse([xk - 6, ly + 132 - 6, xk + 6, ly + 132 + 6], fill="#d97706")
    d.text((174, ly + 116), "Amber Dotted = Surface", fill="#0f172a", font=_font(22, bold=True))
    # Cold storage snowflake
    d.ellipse([475 - 20, ly + 132 - 20, 475 + 20, ly + 132 + 20], fill="#ffffff", outline="#2563eb", width=3)
    _draw_snowflake(d, 475, ly + 132, r=12)
    d.text((508, ly + 116), "Blue Snowflake = Cold-Storage Node", fill="#0f172a", font=_font(22, bold=True))
    fy = ly + 172
    for fl in footer_lines:
        d.text((70, fy), fl, fill="#334155", font=_font(21, bold=(fy == ly + 172)))
        fy += 36
    return _to_png_bytes(img)


def render_org_delegation_tree_png(
    *,
    title: str,
    subtitle: str,
    divisions: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a visual Org & Signer Delegation Chart with colored division banners, signer cards, Red-X REVOKED stamp, and Gold Star DELEGATE badge."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 145], fill="#0f172a")
    d.text((44, 26), title, fill="#ffffff", font=_font(35, bold=True))
    d.text((44, 82), subtitle, fill="#93c5fd", font=_font(22, bold=True))

    # Root CEO box
    d.rounded_rectangle([340, 185, 740, 275], radius=16, fill="#1e293b", outline="#0f172a", width=4)
    d.text((390, 205), "EXECUTIVE GOVERNANCE", fill="#ffffff", font=_font(24, bold=True))
    d.text((435, 240), "Release Authority Tree", fill="#cbd5e1", font=_font(19))

    # 2x2 division grid
    coords = [(55, 345), (560, 345), (55, 725), (560, 725)]
    bw, bh = 465, 330
    d.line([(540, 275), (540, 315)], fill="#64748b", width=5)
    d.line([(287, 315), (792, 315)], fill="#64748b", width=5)
    d.line([(287, 315), (287, 345)], fill="#64748b", width=5)
    d.line([(792, 315), (792, 345)], fill="#64748b", width=5)

    for idx, div in enumerate(divisions[:4]):
        x, y = coords[idx]
        col = str(div["color"])
        d.rounded_rectangle([x, y, x + bw, y + bh], radius=18, fill="#ffffff", outline=col, width=5)
        d.rounded_rectangle([x, y, x + bw, y + 66], radius=14, fill=col)
        d.text((x + 24, y + 18), f"{div['division']} DIVISION", fill="#ffffff", font=_font(26, bold=True))

        sy = y + 92
        for s in div.get("signers") or []:
            rev = bool(s.get("revoked"))
            act = bool(s.get("acting_delegate"))
            s_bg = "#fef2f2" if rev else ("#fefce8" if act else "#f8fafc")
            s_bd = "#dc2626" if rev else ("#ca8a04" if act else "#cbd5e1")
            d.rounded_rectangle([x + 20, sy, x + bw - 20, sy + 96], radius=12, fill=s_bg, outline=s_bd, width=3)
            # Initials badge
            d.ellipse([x + 36, sy + 18, x + 96, sy + 78], fill=col)
            d.text((x + 54, sy + 32), str(s["code"]), fill="#ffffff", font=_font(28, bold=True))
            d.text((x + 114, sy + 18), str(s["name"]), fill="#0f172a", font=_font(23, bold=True))
            d.text((x + 114, sy + 52), str(s["role"]), fill="#475569", font=_font(19))
            if rev:
                # Bold red X stamp on right side (keeps name 100% readable!)
                rx1, ry1, rx2, ry2 = x + bw - 125, sy + 14, x + bw - 35, sy + 82
                d.rounded_rectangle([rx1, ry1, rx2, ry2], radius=8, fill="#fee2e2", outline="#dc2626", width=4)
                d.line([(rx1 + 12, ry1 + 10), (rx2 - 12, ry2 - 10)], fill="#dc2626", width=7)
                d.line([(rx1 + 12, ry2 - 10), (rx2 - 12, ry1 + 10)], fill="#dc2626", width=7)
            elif act:
                # Crisp gold star polygon
                cx, cy = x + bw - 74, sy + 48
                pts = []
                for k in range(10):
                    ang = -math.pi / 2 + k * math.pi / 5
                    rr = 28 if k % 2 == 0 else 12
                    pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
                d.polygon(pts, fill="#eab308", outline="#854d0e", width=3)
            sy += 114

    ly = 1110
    d.rounded_rectangle([44, ly, width - 44, height - 36], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((74, ly + 24), "STATUS BADGE KEY (VISUAL ONLY)", fill="#0f172a", font=_font(24, bold=True))
    # Red X box
    d.rounded_rectangle([74, ly + 72, 134, ly + 118], radius=6, fill="#fee2e2", outline="#dc2626", width=3)
    d.line([(84, ly + 80), (124, ly + 110)], fill="#dc2626", width=5)
    d.line([(84, ly + 110), (124, ly + 80)], fill="#dc2626", width=5)
    d.text((150, ly + 82), "Red X = Authority REVOKED", fill="#b91c1c", font=_font(23, bold=True))
    # Gold Star
    cx, cy = 605, ly + 95
    pts = [(cx + (20 if k % 2 == 0 else 9) * math.cos(-math.pi / 2 + k * math.pi / 5), cy + (20 if k % 2 == 0 else 9) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
    d.polygon(pts, fill="#eab308", outline="#854d0e", width=2)
    d.text((640, ly + 82), "Gold Star = Acting Delegate", fill="#854d0e", font=_font(23, bold=True))
    fy = ly + 148
    for fl in footer_lines:
        d.text((74, fy), fl, fill="#334155", font=_font(21))
        fy += 36
    return _to_png_bytes(img)


def render_packet_clearance_matrix_png(
    *,
    title: str,
    subtitle: str,
    packets: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a 4..6-row pure visual packet clearance matrix: Division color dot, Classification glyph, Risk blocks (1..5), optional Priority, and Signer badge."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 140], fill="#0f172a")
    d.text((44, 24), title, fill="#ffffff", font=_font(34, bold=True))
    d.text((44, 78), subtitle, fill="#93c5fd", font=_font(21, bold=True))

    has_prio = any("priority" in pk for pk in packets)
    hy = 172
    d.rectangle([44, hy, width - 44, hy + 56], fill="#e2e8f0")
    d.text((64, hy + 14), "PACKET", fill="#0f172a", font=_font(22, bold=True))
    d.text((285, hy + 14), "DIV", fill="#0f172a", font=_font(22, bold=True))
    d.text((400, hy + 14), "CLASS", fill="#0f172a", font=_font(22, bold=True))
    d.text((535, hy + 14), "RISK SCORE", fill="#0f172a", font=_font(22, bold=True))
    if has_prio:
        d.text((778, hy + 14), "PRIO", fill="#0f172a", font=_font(22, bold=True))
        d.text((905, hy + 14), "SIGNER", fill="#0f172a", font=_font(22, bold=True))
    else:
        d.text((885, hy + 14), "SIGNER", fill="#0f172a", font=_font(22, bold=True))

    n_rows = max(1, len(packets))
    avail_h = 910
    step_h = min(182, avail_h // n_rows)
    card_h = step_h - 16
    mid_off = card_h // 2
    ry = hy + 70
    for pk in packets:
        d.rounded_rectangle([44, ry, width - 44, ry + card_h], radius=14, fill="#ffffff", outline="#cbd5e1", width=3)
        d.text((64, ry + mid_off - 16), str(pk["name"]), fill="#0f172a", font=_font(26, bold=True))
        dcol = str(pk["div_color"])
        d.rounded_rectangle([280, ry + mid_off - 28, 336, ry + mid_off + 28], radius=10, fill=dcol, outline="#0f172a", width=3)
        cls = str(pk["classification"]).lower()
        cx, cy = 438, ry + mid_off
        if cls == "public":
            d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill="#16a34a", outline="#14532d", width=4)
        elif cls == "nda":
            d.polygon([(cx, cy - 28), (cx + 30, cy + 24), (cx - 30, cy + 24)], fill="#f59e0b", outline="#92400e", width=4)
        else:
            d.polygon([(cx, cy - 30), (cx + 30, cy), (cx, cy + 30), (cx - 30, cy)], fill="#dc2626", outline="#7f1d1d", width=4)
        r_pts = int(pk["risk_blocks"])
        for b in range(5):
            bx = 532 + b * 42
            fill = "#1e293b" if b < r_pts else "#e2e8f0"
            d.rounded_rectangle([bx, ry + mid_off - 18, bx + 33, ry + mid_off + 18], radius=5, fill=fill, outline="#64748b", width=2)
        if has_prio:
            d.rounded_rectangle([774, ry + mid_off - 22, 858, ry + mid_off + 22], radius=8, fill="#eff6ff", outline="#2563eb", width=2)
            d.text((796, ry + mid_off - 14), str(pk.get("priority", 0)), fill="#1e3a8a", font=_font(25, bold=True))
        sc = str(pk.get("signer_code") or "—")
        sx_c = 946 if has_prio else 934
        if sc != "—":
            d.ellipse([sx_c - 30, ry + mid_off - 30, sx_c + 30, ry + mid_off + 30], fill="#334155")
            d.text((sx_c - (10 if len(sc) == 1 else 18), ry + mid_off - 16), sc, fill="#ffffff", font=_font(26, bold=True))
        else:
            d.text((sx_c - 12, ry + mid_off - 16), "—", fill="#94a3b8", font=_font(30, bold=True))
        ry += step_h

    ly = max(ry + 8, 1170)
    d.rounded_rectangle([44, ly, width - 44, height - 30], radius=16, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((70, ly + 18), "CLASSIFICATION GLYPH KEY", fill="#0f172a", font=_font(22, bold=True))
    gy = ly + 78
    d.ellipse([86 - 16, gy - 16, 86 + 16, gy + 16], fill="#16a34a", outline="#14532d", width=3)
    d.text((114, gy - 13), "Public-Ready", fill="#0f172a", font=_font(21, bold=True))
    d.polygon([(365, gy - 18), (383, gy + 14), (347, gy + 14)], fill="#f59e0b", outline="#92400e", width=3)
    d.text((396, gy - 13), "Partner-NDA", fill="#0f172a", font=_font(21, bold=True))
    d.polygon([(665, gy - 18), (683, gy), (665, gy + 18), (647, gy)], fill="#dc2626", outline="#7f1d1d", width=3)
    d.text((696, gy - 13), "Export-Controlled", fill="#0f172a", font=_font(21, bold=True))
    fy = gy + 40
    for fl in footer_lines:
        d.text((70, fy), fl, fill="#334155", font=_font(20))
        fy += 32
    return _to_png_bytes(img)


def render_reference_crest_card_png(
    *,
    title: str,
    subtitle: str,
    crest_shape: str = "hex",
    crest_border_color: str = "#1e3a8a",
    crest_top_dots: int = 3,
    crest_br_color: str = "#475569",
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render a clean official Reference Crest Specimen card (NO spoiler checklist of what differs!)."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 155], fill="#0f172a")
    d.text((44, 28), title, fill="#ffffff", font=_font(35, bold=True))
    d.text((44, 86), subtitle, fill="#93c5fd", font=_font(22, bold=True))

    d.rounded_rectangle([140, 230, width - 140, 960], radius=28, fill="#ffffff", outline="#cbd5e1", width=4)
    cx, cy, r = width // 2, 595, 240
    if crest_shape == "hex":
        pts = [(cx + r * math.cos(math.radians(60 * k - 30)), cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]
        d.polygon(pts, fill="#ffffff", outline=crest_border_color, width=22)
    else:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#ffffff", outline=crest_border_color, width=22)
    qr = 108
    d.rectangle([cx - qr, cy - qr + 26, cx, cy + 26], fill="#e2e8f0", outline="#94a3b8", width=4)
    d.rectangle([cx, cy - qr + 26, cx + qr, cy + 26], fill="#cbd5e1", outline="#94a3b8", width=4)
    d.rectangle([cx - qr, cy + 26, cx, cy + qr + 26], fill="#cbd5e1", outline="#94a3b8", width=4)
    d.rectangle([cx, cy + 26, cx + qr, cy + qr + 26], fill=crest_br_color, outline="#0f172a", width=4)
    dot_y = cy - 142
    spacing = 74
    start_x = cx - (crest_top_dots - 1) * spacing / 2.0
    for k in range(crest_top_dots):
        dx_k = start_x + k * spacing
        d.ellipse([dx_k - 24, dot_y - 24, dx_k + 24, dot_y + 24], fill="#eab308", outline="#854d0e", width=5)

    d.rounded_rectangle([44, 1020, width - 44, height - 40], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    fy = 1054
    for i, fl in enumerate(footer_lines):
        d.text((74, fy), fl, fill="#0f172a" if i == 0 else "#334155", font=_font(23, bold=(i == 0)))
        fy += 46
    return _to_png_bytes(img)


def render_geometric_seal_voucher_png(
    *,
    header: str,
    subheader: str,
    items: Sequence[Dict[str, Any]],
    crest_shape: str = "hex",          # "hex" | "circle"
    crest_border_color: str = "#1e3a8a",
    crest_top_dots: int = 3,           # 2 | 3 | 4 gold dots along top
    crest_br_color: str = "#475569",   # "#475569" slate-blue vs "#d97706" amber
    accent_bg: str = "#334155",
    footer_lines: Sequence[str] = (),
    width: int = 1080,
    height: int = 1440,
) -> bytes:
    """Render an itemized voucher with red-struck excluded rows, green-arrow revisions, and a crisp geometric verification crest."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 210], fill=accent_bg)
    d.text((44, 34), header, fill="#ffffff", font=_font(33, bold=True))
    d.text((44, 92), subheader, fill="#e2e8f0", font=_font(22))

    # Crisp Geometric Verification Crest inside a light contrast frame in top-right (border always 100% visible!)
    cx, cy, r = width - 135, 106, 72
    d.rounded_rectangle([cx - 90, cy - 88, cx + 90, cy + 88], radius=20, fill="#f1f5f9", outline="#cbd5e1", width=3)
    if crest_shape == "hex":
        pts = [(cx + r * math.cos(math.radians(60 * k - 30)), cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]
        d.polygon(pts, fill="#ffffff", outline=crest_border_color, width=9)
    else:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#ffffff", outline=crest_border_color, width=9)
    # Inner 4-quadrant emblem inside crest (bottom-right quadrant colored crest_br_color)
    qr = 34
    d.rectangle([cx - qr, cy - qr + 8, cx, cy + 8], fill="#e2e8f0", outline="#94a3b8", width=2)
    d.rectangle([cx, cy - qr + 8, cx + qr, cy + 8], fill="#cbd5e1", outline="#94a3b8", width=2)
    d.rectangle([cx - qr, cy + 8, cx, cy + qr + 8], fill="#cbd5e1", outline="#94a3b8", width=2)
    d.rectangle([cx, cy + 8, cx + qr, cy + qr + 8], fill=crest_br_color, outline="#0f172a", width=2)
    # Top gold dots inside upper crest arc
    dot_y = cy - 44
    spacing = 24
    start_x = cx - (crest_top_dots - 1) * spacing / 2.0
    for k in range(crest_top_dots):
        dx_k = start_x + k * spacing
        d.ellipse([dx_k - 8, dot_y - 8, dx_k + 8, dot_y + 8], fill="#eab308", outline="#854d0e", width=2)

    # Itemized card
    d.rounded_rectangle([40, 245, width - 40, 1085], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    d.text((70, 272), "ITEMIZED SCHEDULE", fill="#0f172a", font=_font(26, bold=True))
    d.line([(66, 316), (width - 66, 316)], fill="#cbd5e1", width=3)

    ry = 344
    for it in items:
        if it.get("divider_before"):
            d.line([(66, ry - 12), (width - 66, ry - 12)], fill="#94a3b8", width=3)
            ry += 12
        lbl = str(it["label"])
        val = str(it["value"])
        strike = bool(it.get("strike_row"))
        old_v = it.get("old_value")
        f_lbl = _font(26, bold=bool(it.get("bold")))
        f_val = _font(28, bold=True)
        d.text((74, ry), lbl, fill="#64748b" if strike else "#0f172a", font=f_lbl)
        if strike:
            d.text((width - 280, ry), val, fill="#64748b", font=f_val)
            d.line([(68, ry + 18), (width - 74, ry + 18)], fill="#dc2626", width=7)
            d.text((width - 140, ry - 6), "VOID", fill="#dc2626", font=_font(20, bold=True))
        elif old_v:
            d.text((width - 430, ry), str(old_v), fill="#64748b", font=f_val)
            d.line([(width - 438, ry + 18), (width - 300, ry + 18)], fill="#dc2626", width=6)
            # Crisp green arrow -> revised value
            d.line([(width - 288, ry + 18), (width - 242, ry + 18)], fill="#16a34a", width=6)
            d.polygon([(width - 232, ry + 18), (width - 248, ry + 8), (width - 248, ry + 28)], fill="#16a34a")
            d.text((width - 222, ry), val, fill="#15803d", font=f_val)
        else:
            d.text((width - 80, ry), val, fill="#0f172a", font=f_val, anchor="ra")
        ry += 98

    d.rounded_rectangle([40, 1120, width - 40, height - 36], radius=18, fill="#ffffff", outline="#cbd5e1", width=3)
    fy = 1148
    for i, fl in enumerate(footer_lines):
        d.text((70, fy), fl, fill="#0f172a" if i == 0 else "#334155", font=_font(22, bold=(i == 0)))
        fy += 42
    return _to_png_bytes(img)


def render_rush_hour_yard_png(
    *,
    title: str,
    subtitle: str,
    vehicles: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI 6x6 Port Bay Container Yard (Rush Hour) schematic.

    Each vehicle dict has: id (str), orient ('H'|'V'), length (2|3), r (0..5), c (0..5),
    and optional color (hex str). Vehicle 'X' is rendered crimson targeting East EXIT at R3-C6.
    """
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 112], fill="#0f172a")
    d.text((28, 20), title, fill="#ffffff", font=_font(28, bold=True))
    d.text((28, 62), subtitle, fill="#94a3b8", font=_font(21))

    cell = 92
    ox, oy = 64, 176
    f_lbl = _font(23, bold=True)
    for c in range(6):
        d.text((ox + c * cell + 34, oy - 38), f"C{c+1}", fill="#475569", font=f_lbl)
    for r in range(6):
        d.text((ox - 48, oy + r * cell + 30), f"R{r+1}", fill="#475569", font=f_lbl)
    d.rectangle([ox - 8, oy - 8, ox + 6 * cell + 8, oy + 6 * cell + 8], fill="#1e293b", outline="#0f172a", width=6)
    # East exit opening at row 2 (R3)
    d.rectangle([ox + 6 * cell, oy + 2 * cell + 4, ox + 6 * cell + 16, oy + 3 * cell - 4], fill="#fee2e2")
    d.polygon(
        [
            (ox + 6 * cell + 20, oy + 2 * cell + 24),
            (ox + 6 * cell + 56, oy + 2 * cell + 46),
            (ox + 6 * cell + 20, oy + 2 * cell + 68),
        ],
        fill="#dc2626",
    )
    d.text((ox + 6 * cell + 14, oy + 2 * cell - 26), "EXIT", fill="#dc2626", font=_font(20, bold=True))

    for r in range(6):
        for c in range(6):
            x0, y0 = ox + c * cell, oy + r * cell
            d.rectangle([x0, y0, x0 + cell, y0 + cell], fill="#f1f5f9", outline="#cbd5e1", width=2)

    palette = [
        "#2563eb", "#059669", "#d97706", "#7c3aed", "#0891b2", "#db2777",
        "#4f46e5", "#65a30d", "#ea580c", "#0d9488", "#6366f1", "#9333ea", "#0284c7",
    ]
    f_vid = _font(36, bold=True)
    for i, v in enumerate(vehicles):
        r, c, L = int(v["r"]), int(v["c"]), int(v["length"])
        orient = str(v["orient"]).upper()
        x0 = ox + c * cell + 8
        y0 = oy + r * cell + 8
        x1 = ox + (c + (L if orient == "H" else 1)) * cell - 8
        y1 = oy + (r + (1 if orient == "H" else L)) * cell - 8
        col = str(v.get("color") or ("#dc2626" if v["id"] == "X" else palette[i % len(palette)]))
        d.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=col, outline="#0f172a", width=4)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        vid = str(v["id"])
        tw = d.textlength(vid, font=f_vid)
        d.text((cx - tw / 2, cy - 20), vid, fill="#ffffff", font=f_vid)

    d.rounded_rectangle([28, 760, width - 28, height - 24], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = 778
    for i, line in enumerate(footer_lines):
        d.text((48, fy), line, fill="#0f172a" if i == 0 else "#334155", font=_font(22 if i == 0 else 20, bold=(i == 0)))
        fy += 36
    return _to_png_bytes(img)


def render_ricochet_agv_floor_png(
    *,
    title: str,
    subtitle: str,
    grid_n: int,
    obstacles: Sequence[Tuple[int, int]],
    red_pos: Tuple[int, int],
    blue_pos: Tuple[int, int],
    target_pos: Tuple[int, int],
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI 8x8 Cooperative Frictionless AGV (2-Robot Ricochet) floor."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 112], fill="#0f172a")
    d.text((28, 20), title, fill="#ffffff", font=_font(28, bold=True))
    d.text((28, 62), subtitle, fill="#94a3b8", font=_font(21))

    cell = 72
    ox, oy = 84, 172
    f_lbl = _font(22, bold=True)
    for c in range(grid_n):
        d.text((ox + c * cell + 22, oy - 36), f"C{c+1}", fill="#475569", font=f_lbl)
    for r in range(grid_n):
        d.text((ox - 48, oy + r * cell + 22), f"R{r+1}", fill="#475569", font=f_lbl)
    d.rectangle([ox - 6, oy - 6, ox + grid_n * cell + 6, oy + grid_n * cell + 6], fill="#1e293b", outline="#0f172a", width=6)

    obs_set = {(int(r), int(c)) for r, c in obstacles}
    t_rc = (int(target_pos[0]), int(target_pos[1]))
    for r in range(grid_n):
        for c in range(grid_n):
            x0, y0 = ox + c * cell, oy + r * cell
            if (r, c) in obs_set:
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill="#1e293b", outline="#0f172a", width=2)
                d.rectangle([x0 + 10, y0 + 10, x0 + cell - 10, y0 + cell - 10], fill="#334155")
            else:
                fill = "#fef3c7" if (r, c) == t_rc else "#ffffff"
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill=fill, outline="#cbd5e1", width=2)
                if (r, c) == t_rc:
                    d.rectangle([x0 + 6, y0 + 6, x0 + cell - 6, y0 + cell - 6], outline="#d97706", width=4)
                    d.text((x0 + 23, y0 + 18), "G", fill="#b45309", font=_font(30, bold=True))

    for pos, col, lbl in [(red_pos, "#dc2626", "R"), (blue_pos, "#2563eb", "B")]:
        r, c = int(pos[0]), int(pos[1])
        x0, y0 = ox + c * cell + 10, oy + r * cell + 10
        d.ellipse([x0, y0, x0 + cell - 20, y0 + cell - 20], fill=col, outline="#0f172a", width=4)
        d.text((x0 + 16, y0 + 10), lbl, fill="#ffffff", font=_font(28, bold=True))

    d.rounded_rectangle([28, 774, width - 28, height - 22], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = 792
    for i, line in enumerate(footer_lines):
        d.text((48, fy), line, fill="#0f172a" if i == 0 else "#334155", font=_font(22 if i == 0 else 20, bold=(i == 0)))
        fy += 36
    return _to_png_bytes(img)


def render_sokoban_warehouse_png(
    *,
    title: str,
    subtitle: str,
    grid_n: int,
    walls: Sequence[Tuple[int, int]],
    targets: Sequence[Tuple[int, int]],
    boxes: Sequence[Tuple[int, int]],
    player: Tuple[int, int],
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI 7x7 Warehouse Forklift (Sokoban) floor plan."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 108], fill="#0f172a")
    d.text((28, 18), title, fill="#ffffff", font=_font(28, bold=True))
    d.text((28, 58), subtitle, fill="#94a3b8", font=_font(20))

    cell = 84
    ox, oy = 76, 164
    f_lbl = _font(21, bold=True)
    for c in range(grid_n):
        d.text((ox + c * cell + 28, oy - 34), f"C{c+1}", fill="#475569", font=f_lbl)
    for r in range(grid_n):
        d.text((ox - 48, oy + r * cell + 28), f"R{r+1}", fill="#475569", font=f_lbl)

    wset = {(int(r), int(c)) for r, c in walls}
    tset = {(int(r), int(c)) for r, c in targets}
    bset = {(int(r), int(c)) for r, c in boxes}
    prc = (int(player[0]), int(player[1]))

    for r in range(grid_n):
        for c in range(grid_n):
            x0, y0 = ox + c * cell, oy + r * cell
            if (r, c) in wset:
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill="#1e293b", outline="#0f172a", width=2)
                d.rectangle([x0 + 10, y0 + 10, x0 + cell - 10, y0 + cell - 10], fill="#334155")
            else:
                fill = "#dcfce7" if (r, c) in tset else "#ffffff"
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill=fill, outline="#cbd5e1", width=2)
                if (r, c) in tset:
                    d.rectangle([x0 + 8, y0 + 8, x0 + cell - 8, y0 + cell - 8], outline="#16a34a", width=4)
                    d.text((x0 + 30, y0 + 26), "T", fill="#15803d", font=_font(28, bold=True))
                if (r, c) in bset:
                    d.rounded_rectangle([x0 + 10, y0 + 10, x0 + cell - 10, y0 + cell - 10], radius=12, fill="#d97706", outline="#78350f", width=4)
                    d.text((x0 + 30, y0 + 24), "B", fill="#ffffff", font=_font(30, bold=True))
                if (r, c) == prc:
                    d.ellipse([x0 + 12, y0 + 12, x0 + cell - 12, y0 + cell - 12], fill="#2563eb", outline="#0f172a", width=4)
                    d.text((x0 + 30, y0 + 24), "F", fill="#ffffff", font=_font(30, bold=True))

    d.rounded_rectangle([28, 772, width - 28, height - 22], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = 790
    for i, line in enumerate(footer_lines):
        d.text((48, fy), line, fill="#0f172a" if i == 0 else "#334155", font=_font(22 if i == 0 else 20, bold=(i == 0)))
        fy += 36
    return _to_png_bytes(img)


def render_nonogram_calibration_png(
    *,
    title: str,
    subtitle: str,
    row_clues: Sequence[Sequence[int]],
    col_clues: Sequence[Sequence[int]],
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI 10x10 Sensor Calibration Matrix (Nonogram)."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 96], fill="#0f172a")
    d.text((28, 14), title, fill="#ffffff", font=_font(28, bold=True))
    d.text((28, 52), subtitle, fill="#94a3b8", font=_font(20))

    n = len(row_clues)
    cell = 50
    ox, oy = 192, 292
    f_clue = _font(22, bold=True)
    f_idx = _font(18, bold=True)

    for c in range(n):
        cx = ox + c * cell + cell // 2
        d.text((cx - 12, 112), f"C{c+1}", fill="#64748b", font=f_idx)
        nums = list(col_clues[c])
        start_y = oy - 32 * len(nums) - 6
        for k, num in enumerate(nums):
            s = str(num)
            tw = d.textlength(s, font=f_clue)
            d.text((cx - tw / 2, start_y + k * 32), s, fill="#0f172a", font=f_clue)

    for r in range(n):
        cy = oy + r * cell + 12
        d.text((14, cy + 2), f"R{r+1}", fill="#64748b", font=f_idx)
        s = " ".join(str(x) for x in row_clues[r])
        tw = d.textlength(s, font=f_clue)
        d.text((ox - tw - 16, cy), s, fill="#0f172a", font=f_clue)

    for r in range(n):
        for c in range(n):
            x0, y0 = ox + c * cell, oy + r * cell
            d.rectangle([x0, y0, x0 + cell, y0 + cell], fill="#ffffff", outline="#cbd5e1", width=2)
    d.rectangle([ox, oy, ox + n * cell, oy + n * cell], outline="#0f172a", width=4)
    if n == 10:
        d.line([(ox + 5 * cell, oy), (ox + 5 * cell, oy + n * cell)], fill="#0f172a", width=4)
        d.line([(ox, oy + 5 * cell), (ox + n * cell, oy + 5 * cell)], fill="#0f172a", width=4)

    d.rounded_rectangle([28, 816, width - 28, height - 20], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = 832
    for i, line in enumerate(footer_lines):
        d.text((48, fy), line, fill="#0f172a" if i == 0 else "#334155", font=_font(20 if i == 0 else 19, bold=(i == 0)))
        fy += 32
    return _to_png_bytes(img)


def render_rolling_die_grid_png(
    *,
    title: str,
    subtitle: str,
    grid_n: int,
    obstacles: Sequence[Tuple[int, int]],
    start_pos: Tuple[int, int],
    goal_pos: Tuple[int, int],
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI 6x6 3D Calibration Cube Rolling Route map."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 112], fill="#0f172a")
    d.text((28, 20), title, fill="#ffffff", font=_font(28, bold=True))
    d.text((28, 62), subtitle, fill="#94a3b8", font=_font(21))

    cell = 88
    ox, oy = 96, 172
    f_lbl = _font(22, bold=True)
    for c in range(grid_n):
        d.text((ox + c * cell + 28, oy - 36), f"C{c+1}", fill="#475569", font=f_lbl)
    for r in range(grid_n):
        d.text((ox - 48, oy + r * cell + 28), f"R{r+1}", fill="#475569", font=f_lbl)
    d.rectangle([ox - 6, oy - 6, ox + grid_n * cell + 6, oy + grid_n * cell + 6], fill="#1e293b", outline="#0f172a", width=6)

    obs_set = {(int(r), int(c)) for r, c in obstacles}
    s_rc = (int(start_pos[0]), int(start_pos[1]))
    g_rc = (int(goal_pos[0]), int(goal_pos[1]))
    for r in range(grid_n):
        for c in range(grid_n):
            x0, y0 = ox + c * cell, oy + r * cell
            if (r, c) in obs_set:
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill="#1e293b", outline="#0f172a", width=2)
                d.line([(x0 + 16, y0 + 16), (x0 + cell - 16, y0 + cell - 16)], fill="#64748b", width=4)
                d.line([(x0 + cell - 16, y0 + 16), (x0 + 16, y0 + cell - 16)], fill="#64748b", width=4)
            else:
                fill = "#dbeafe" if (r, c) == s_rc else ("#dcfce7" if (r, c) == g_rc else "#ffffff")
                d.rectangle([x0, y0, x0 + cell, y0 + cell], fill=fill, outline="#cbd5e1", width=2)
                if (r, c) == s_rc:
                    d.text((x0 + 12, y0 + 28), "START", fill="#1d4ed8", font=_font(20, bold=True))
                elif (r, c) == g_rc:
                    d.text((x0 + 14, y0 + 28), "GOAL", fill="#15803d", font=_font(22, bold=True))

    d.rounded_rectangle([24, 732, width - 24, height - 20], radius=16, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = 748
    for i, line in enumerate(footer_lines):
        d.text((40, fy), line, fill="#0f172a" if i == 0 else ("#1d4ed8" if i == 1 else "#334155"), font=_font(20, bold=(i in (0, 1))))
        fy += 34
    return _to_png_bytes(img)


def build_conduit_maze_data(
    *,
    grid_n: int,
    seed: int,
    open_gate: str,
    gates: Optional[Dict[str, Tuple[int, int]]] = None,
    hub: Optional[Tuple[int, int]] = None,
    target_on_dots: int = 4,
    distractor_dots: int = 7,
) -> Dict[str, Any]:
    """Deterministically generate a spanning-tree unlabeled conduit maze with 1 unique open gate."""
    n = int(grid_n)
    gmap = dict(gates) if gates else {"A": (0, 0), "B": (0, n - 1), "C": (n - 1, 0), "D": (n - 1, n - 1)}
    h_rc = tuple(hub) if hub else (n // 2, n // 2)
    other_gates = [g for g in gmap if g != open_gate]

    def _bfs(adj_m: Dict[Tuple[int, int], Set[Tuple[int, int]]], src: Tuple[int, int], dst: Tuple[int, int]) -> List[Tuple[int, int]]:
        q = deque([(src, [src])])
        seen = {src}
        while q:
            cur, path = q.popleft()
            if cur == dst:
                return path
            for nb in sorted(adj_m[cur]):
                if nb not in seen:
                    seen.add(nb)
                    q.append((nb, path + [nb]))
        return []

    adj: Dict[Tuple[int, int], Set[Tuple[int, int]]] = {}
    paths: Dict[str, List[Tuple[int, int]]] = {}
    chosen_seed = seed
    for s in range(seed, seed + 300):
        rng = random.Random(s)
        vis = [[False] * n for _ in range(n)]
        adj = {(r, c): set() for r in range(n) for c in range(n)}
        st = [h_rc]
        vis[h_rc[0]][h_rc[1]] = True
        while st:
            r, c = st[-1]
            nbrs = [
                (r + dr, c + dc)
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                if 0 <= r + dr < n and 0 <= c + dc < n and not vis[r + dr][c + dc]
            ]
            if nbrs:
                nr, nc = rng.choice(nbrs)
                vis[nr][nc] = True
                adj[(r, c)].add((nr, nc))
                adj[(nr, nc)].add((r, c))
                st.append((nr, nc))
            else:
                st.pop()
        paths = {g: _bfs(adj, pos, h_rc) for g, pos in gmap.items()}
        oset = set(paths[open_gate])
        if (
            len(paths[open_gate]) >= max(24, n * 2)
            and all(gmap[g] not in oset for g in other_gates)
            and all(len([c for c in paths[g][2:-2] if c not in oset]) >= 4 for g in other_gates)
        ):
            chosen_seed = s
            break

    rng = random.Random(chosen_seed + 991)
    open_set = set(paths[open_gate])
    red_xs: Set[Tuple[int, int]] = set()
    for g in other_gates:
        uniq = [c for c in paths[g][2:-2] if c not in open_set and c not in red_xs]
        red_xs.add(uniq[len(uniq) // 2])

    open_int = paths[open_gate][2:-2]
    step = max(1, len(open_int) // (target_on_dots + 1))
    on_dots = [open_int[i] for i in range(step, len(open_int), step)][:target_on_dots]
    others = [
        (r, c)
        for r in range(n)
        for c in range(n)
        if (r, c) not in open_set and (r, c) not in red_xs and (r, c) not in gmap.values() and (r, c) != h_rc
    ]
    rng.shuffle(others)
    amber_dots = set(on_dots) | set(others[:distractor_dots])

    # Mathematical verification: ONLY open_gate reaches hub avoiding red_xs
    for g, pos in gmap.items():
        q = deque([pos])
        seen = {pos}
        reached = False
        while q:
            cur = q.popleft()
            if cur == h_rc:
                reached = True
                break
            for nb in adj[cur]:
                if nb not in seen and nb not in red_xs:
                    seen.add(nb)
                    q.append(nb)
        assert reached == (g == open_gate), f"Gate {g} reachability mismatch"

    return {
        "grid_n": n,
        "adj": adj,
        "gates": gmap,
        "hub": h_rc,
        "open_gate": open_gate,
        "red_xs": red_xs,
        "on_dots": on_dots,
        "amber_dots": amber_dots,
        "path_len": len(paths[open_gate]),
    }


def render_conduit_maze_png(
    *,
    title: str,
    subtitle: str,
    maze_data: Dict[str, Any],
    hub_label: str = "H",
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI unlabeled NxN orthogonal conduit floorplan maze."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 96], fill="#0f172a")
    d.text((22, 14), title, fill="#ffffff", font=_font(24, bold=True))
    d.text((22, 52), subtitle, fill="#94a3b8", font=_font(18))

    n = int(maze_data["grid_n"])
    adj = maze_data["adj"]
    gates = maze_data["gates"]
    hub = maze_data["hub"]
    red_xs = maze_data["red_xs"]
    amber_dots = maze_data["amber_dots"]

    board_px = 624
    cell = board_px // n
    ox = (width - n * cell) // 2
    oy = 124
    wall_w = 5 if n <= 15 else 4

    d.rectangle([ox, oy, ox + n * cell, oy + n * cell], fill="#ffffff")
    for r in range(n):
        for c in range(n):
            x0, y0 = ox + c * cell, oy + r * cell
            x1, y1 = x0 + cell, y0 + cell
            if r == 0 or (r - 1, c) not in adj[(r, c)]:
                d.line([(x0, y0), (x1, y0)], fill="#0f172a", width=wall_w)
            if c == 0 or (r, c - 1) not in adj[(r, c)]:
                d.line([(x0, y0), (x0, y1)], fill="#0f172a", width=wall_w)
            if r == n - 1:
                d.line([(x0, y1), (x1, y1)], fill="#0f172a", width=wall_w)
            if c == n - 1:
                d.line([(x1, y0), (x1, y1)], fill="#0f172a", width=wall_w)

    dot_r = max(7, min(10, cell // 4))
    for r, c in amber_dots:
        cx, cy = ox + c * cell + cell // 2, oy + r * cell + cell // 2
        d.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill="#f59e0b", outline="#78350f", width=2)

    xr = max(8, min(11, cell // 4 + 1))
    for r, c in red_xs:
        cx, cy = ox + c * cell + cell // 2, oy + r * cell + cell // 2
        d.line([(cx - xr, cy - xr), (cx + xr, cy + xr)], fill="#dc2626", width=5)
        d.line([(cx - xr, cy + xr), (cx + xr, cy - xr)], fill="#dc2626", width=5)

    br = max(11, min(15, cell // 2 - 4))
    f_b = _font(17 if cell >= 36 else 15, bold=True)
    for g, (r, c) in gates.items():
        cx, cy = ox + c * cell + cell // 2, oy + r * cell + cell // 2
        bw = br + (4 if len(g) > 1 else 0)
        d.rounded_rectangle([cx - bw, cy - br, cx + bw, cy + br], radius=5, fill="#1d4ed8")
        tx = cx - (9 if len(g) > 1 else 6)
        d.text((tx, cy - 9), g, fill="#ffffff", font=f_b)

    hr, hc = hub
    hcx, hcy = ox + hc * cell + cell // 2, oy + hr * cell + cell // 2
    hw = br + (4 if len(hub_label) > 1 else 0)
    d.rounded_rectangle([hcx - hw, hcy - br, hcx + hw, hcy + br], radius=5, fill="#16a34a")
    d.text((hcx - (9 if len(hub_label) > 1 else 6), hcy - 9), hub_label, fill="#ffffff", font=f_b)

    fy0 = oy + n * cell + 20
    d.rounded_rectangle([20, fy0, width - 20, height - 14], radius=14, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = fy0 + 16
    for i, line in enumerate(footer_lines):
        d.text((36, fy), line, fill="#0f172a" if i == 0 else ("#1d4ed8" if i == len(footer_lines) - 1 else "#334155"), font=_font(18, bold=(i in (0, len(footer_lines) - 1))))
        fy += 30
    return _to_png_bytes(img)


def build_bulkhead_reachability_data(
    *,
    grid_n: int = 15,
    seed: int = 20261293,
    stations: Optional[Dict[str, Tuple[int, int]]] = None,
    reachable_names: Sequence[str] = ("R2", "R4"),
) -> Dict[str, Any]:
    """Deterministically generate a crisp NxN bulkhead tunnel map with exact reachable stations."""
    n = int(grid_n)
    hub = (n // 2, n // 2)
    st_map = dict(stations) if stations else {
        "R1": (0, 1),
        "R2": (1, n - 2),
        "R3": (n // 2, 0),
        "R4": (n - 2, 2),
        "R5": (n - 2, n - 2),
    }
    keep_open = set(reachable_names)
    to_seal = [k for k in st_map if k not in keep_open]

    def _bfs(adj_m: Dict[Tuple[int, int], Set[Tuple[int, int]]], src: Tuple[int, int], dst: Tuple[int, int]) -> List[Tuple[int, int]]:
        q = deque([(src, [src])])
        seen = {src}
        while q:
            cur, path = q.popleft()
            if cur == dst:
                return path
            for nb in sorted(adj_m[cur]):
                if nb not in seen:
                    seen.add(nb)
                    q.append((nb, path + [nb]))
        return []

    adj: Dict[Tuple[int, int], Set[Tuple[int, int]]] = {}
    for s in range(seed, seed + 300):
        rng = random.Random(s)
        vis = [[False] * n for _ in range(n)]
        adj = {(r, c): set() for r in range(n) for c in range(n)}
        stack = [hub]
        vis[hub[0]][hub[1]] = True
        while stack:
            r, c = stack[-1]
            nbrs = [
                (r + dr, c + dc)
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                if 0 <= r + dr < n and 0 <= c + dc < n and not vis[r + dr][c + dc]
            ]
            if nbrs:
                nr, nc = rng.choice(nbrs)
                vis[nr][nc] = True
                adj[(r, c)].add((nr, nc))
                adj[(nr, nc)].add((r, c))
                stack.append((nr, nc))
            else:
                stack.pop()
        open_set: Set[Tuple[int, int]] = set()
        for ok_name in keep_open:
            open_set |= set(_bfs(adj, st_map[ok_name], hub))
        ok_cut = True
        for bad_name in to_seal:
            path = _bfs(adj, st_map[bad_name], hub)
            cands = [
                (path[i], path[i + 1])
                for i in range(1, len(path) - 2)
                if path[i] not in open_set and path[i + 1] not in open_set
            ]
            if not cands:
                ok_cut = False
                break
            u, v = cands[len(cands) // 2]
            adj[u].discard(v)
            adj[v].discard(u)
        if ok_cut:
            # Verify exact reachability
            q = deque([hub])
            reach = {hub}
            while q:
                cur = q.popleft()
                for nb in adj[cur]:
                    if nb not in reach:
                        reach.add(nb)
                        q.append(nb)
            if all((pos in reach) == (k in keep_open) for k, pos in st_map.items()):
                return {
                    "grid_n": n,
                    "adj": adj,
                    "stations": st_map,
                    "hub": hub,
                    "reachability": {k: (pos in reach) for k, pos in st_map.items()},
                }
    raise RuntimeError("Failed to generate bulkhead reachability map")


def render_bulkhead_reachability_png(
    *,
    title: str,
    subtitle: str,
    bulkhead_data: Dict[str, Any],
    hub_label: str = "H",
    footer_lines: Sequence[str],
    width: int = 720,
    height: int = 960,
) -> bytes:
    """Render a crisp 2x-DPI unlabeled bulkhead tunnel reachability floorplan."""
    img = Image.new("RGB", (width, height), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 96], fill="#0f172a")
    d.text((22, 14), title, fill="#ffffff", font=_font(24, bold=True))
    d.text((22, 52), subtitle, fill="#94a3b8", font=_font(18))

    n = int(bulkhead_data["grid_n"])
    adj = bulkhead_data["adj"]
    stations = bulkhead_data["stations"]
    hub = bulkhead_data["hub"]

    board_px = 630
    cell = board_px // n
    ox = (width - n * cell) // 2
    oy = 124

    d.rectangle([ox, oy, ox + n * cell, oy + n * cell], fill="#ffffff")
    for r in range(n):
        for c in range(n):
            x0, y0 = ox + c * cell, oy + r * cell
            x1, y1 = x0 + cell, y0 + cell
            if r == 0 or (r - 1, c) not in adj[(r, c)]:
                d.line([(x0, y0), (x1, y0)], fill="#0f172a", width=4)
            if c == 0 or (r, c - 1) not in adj[(r, c)]:
                d.line([(x0, y0), (x0, y1)], fill="#0f172a", width=4)
            if r == n - 1:
                d.line([(x0, y1), (x1, y1)], fill="#0f172a", width=4)
            if c == n - 1:
                d.line([(x1, y0), (x1, y1)], fill="#0f172a", width=4)

    f_st = _font(16, bold=True)
    for k, (r, c) in stations.items():
        cx, cy = ox + c * cell + cell // 2, oy + r * cell + cell // 2
        d.rounded_rectangle([cx - 15, cy - 13, cx + 15, cy + 13], radius=5, fill="#1d4ed8")
        d.text((cx - 10, cy - 9), k, fill="#ffffff", font=f_st)

    hr, hc = hub
    hcx, hcy = ox + hc * cell + cell // 2, oy + hr * cell + cell // 2
    d.rounded_rectangle([hcx - 15, hcy - 15, hcx + 15, hcy + 15], radius=5, fill="#16a34a")
    d.text((hcx - 7, hcy - 10), hub_label, fill="#ffffff", font=_font(19, bold=True))

    fy0 = oy + n * cell + 20
    d.rounded_rectangle([20, fy0, width - 20, height - 14], radius=14, fill="#ffffff", outline="#cbd5e1", width=2)
    fy = fy0 + 16
    for i, line in enumerate(footer_lines):
        d.text((36, fy), line, fill="#0f172a" if i == 0 else ("#1d4ed8" if i == len(footer_lines) - 1 else "#334155"), font=_font(18, bold=(i in (0, len(footer_lines) - 1))))
        fy += 30
    return _to_png_bytes(img)


async def inject_v3_png(page: Any, *, filename: str, png_bytes: bytes) -> None:
    await inject_vfs_png(page, path=f"/sdcard/Pictures/Screenshots/{filename}", png_bytes=png_bytes)
