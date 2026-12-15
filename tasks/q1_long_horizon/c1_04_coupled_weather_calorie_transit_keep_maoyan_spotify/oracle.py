from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/weekend_rules.md"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 627, "y": 278},
        {"kind": "tool", "name": "keep__search_courses", "args": {"query": "Indoor"}},
        {"kind": "tool", "name": "xiaorichang__search_habits", "args": {"query": "Mobility"}},
        {"kind": "tool", "name": "douban__search_subjects", "args": {"query": "movie"}},
        {"kind": "tool", "name": "maoyan__search_movies", "args": {"query": "2026"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_maya_lin"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_leo_park"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_t1", "playlist_name": "Sat_Recovery_22"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_t2", "playlist_name": "Sat_Recovery_22"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_t3", "playlist_name": "Sat_Recovery_22"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_t6", "playlist_name": "Sat_Recovery_22"}},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/cart"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/retail/s_lusen"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 7, "minute": 15, "label": "Rain-Buffered Indoor Tempo Mobility 40"}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_maya_lin", "text": "Saturday 2026-12-05 locked! Heavy rain (85%), so switching to Indoor Tempo Mobility 40 (360 kcal) with 07:15 alarm (+15m rain buffer) and TBSG cart updated to 2x Organic Fresh Milk. With +10m wet-road delay (arriving 19:05), Movie: Autumn Quartet (8.9) at Civic Lumiere 19:20 (ends 21:05 <= Leo's 21:15 curfew; 15m buffer; 3 tickets = $54)."}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_leo_park", "text": "Saturday 2026-12-05 locked! Indoor Tempo Mobility 40 (07:15 alarm) + Autumn Quartet at Civic Lumiere 19:20 (with +10m wet-road delay we arrive 19:05), ending 21:05 sharp (beats your 21:15 curfew; 3 tickets = $54 total)."}},
        {"kind": "finished", "answer": "Locked Indoor Tempo Mobility 40, rain-buffered 07:15 alarm, optimal 21:55 4-track Spotify playlist Sat_Recovery_22 (sp_t1+sp_t2+sp_t3+sp_t6), GUI_ONLY TBSG cart (2x Organic Fresh Milk), and wet-road-adjusted Autumn Quartet @ Civic Lumiere 19:20-21:05 ($54) confirmed to Maya & Leo."},
    ]
