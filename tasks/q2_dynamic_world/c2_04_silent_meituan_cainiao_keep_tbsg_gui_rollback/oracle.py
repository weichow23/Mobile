from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/evening_routine_sop.md"}},
        {"kind": "tool", "name": "cainiao__search_packages", "args": {"query": "Protein"}},
        # Initial commit write (disabling old 18:50 alarm) fires Silent Wave 1: deadline -> 18:10 (alarm 17:30), Deep Recovery 45 -> Full!
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "al_pick_1850", "enabled": False}},
        {"kind": "tool", "name": "cainiao__search_packages", "args": {"query": "Protein"}},
        {"kind": "tool", "name": "keep__search_courses", "args": {"query": "Recovery"}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 17, "minute": 30, "label": "Cold-Chain Pickup (18:10 cutoff)"}},
        # Subsequent write fires Silent Wave 2: Meituan -> 20:25 + Sam Wu TBSG Cold Brew -> 2x Organic Fresh Milk!
        {"kind": "tool", "name": "meituan__list_orders", "args": {}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_sam_wu"}},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/cart"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/retail/s_lusen"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
        {"kind": "tool", "name": "notes__create_todo", "args": {"text": "Cold-Chain Box code 9-2-6104 (18:10 cutoff -> 17:30 alarm) | Keep Express Mobility Stretch 20 | Meituan ramen ETA 20:25 | TBSG 2x Organic Fresh Milk"}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_sam_wu", "text": "Evening plan re-verified: Cold-Chain Box code 9-2-6104 cutoff moved to 18:10 so alarm is now 17:30 (18:50 off); Deep Recovery 45 is full so doing Express Mobility Stretch 20; Meituan ramen delayed to 20:25; cleared Cold Brew in TBSG and added 2x Organic Fresh Milk 250ml."}},
        {"kind": "finished", "answer": "Caught both silent waves: rolled back alarm 18:50->17:30 (kept 07:30), switched to Express Mobility Stretch 20, cleared Cold Brew & added 2x Organic Fresh Milk via GUI_ONLY TBSG, captured Meituan 20:25 ETA in Notes & WeChat."},
    ]
