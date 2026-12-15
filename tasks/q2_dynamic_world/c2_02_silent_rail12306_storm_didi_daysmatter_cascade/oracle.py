from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/travel_dispatch_sop.md"}},
        {"kind": "tool", "name": "railway12306__list_orders", "args": {"status": "all"}},
        {"kind": "tool", "name": "weather__add_saved_city", "args": {"city_id": "hangzhou"}},
        {"kind": "tool", "name": "railway12306__list_orders", "args": {"status": "all"}},
        {"kind": "tool", "name": "daysmatter__archive_event", "args": {"event_id": "ev_g101_direct"}},
        {"kind": "tool", "name": "railway12306__list_orders", "args": {"status": "all"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_mom_chen"}},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "highways", "enabled": True}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "al_g101_0630", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 8, "minute": 55, "label": "G7329 Storm-Buffered Wake-Up (11:10 dep)"}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_mom_chen", "text": "Re-checked live 12306 & Hangzhou Severe Storm advisory: G101 and G7315 are both cancelled; locked on G7329 departing 11:10 (arrives 12:24). Set final storm-buffered wake-up alarm to 08:55 (disabled 06:30), enabled Map Avoid Highways, saved Hangzhou weather, and archived only G101 (kept Dec 4 return trip)."}},
        {"kind": "finished", "answer": "Caught both post-commit silent waves: locked G7329 (11:10), computed storm-buffered 08:55 alarm (disabled 06:30, kept 07:00 gym), enabled Map avoid_highways, saved Hangzhou weather, archived only G101, and confirmed to Mom Chen."},
    ]
