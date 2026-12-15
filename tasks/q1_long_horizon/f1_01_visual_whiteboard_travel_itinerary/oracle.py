from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        # Inspect all 3 visual planning photos in Gallery (slots #0, #1, #2)
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 627, "y": 278},
        {"kind": "tool", "name": "ctrip__search_flights", "args": {"query": "Tokyo", "direct_only": True}},
        {"kind": "tool", "name": "ctrip__search_flights", "args": {"query": "London", "direct_only": True}},
        {"kind": "tool", "name": "ctrip__search_hotels", "args": {"query": "Tokyo"}},
        {"kind": "tool", "name": "ctrip__search_hotels", "args": {"query": "London"}},
        {"kind": "tool", "name": "weather__get_daily_forecast", "args": {"city_id": "tokyo", "days": 5}},
        {"kind": "tool", "name": "clock__add_world_city", "args": {"city_id": "tokyo"}},
        # 09:30 - 2h15m base - 15m heavy rain buffer = 07:00 exact!
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 7, "minute": 0, "label": "NH922 Tokyo Rain-Adjusted Wake-up"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Q4 Summit Tokyo Dec 3: NH922 + Shibuya Harbor Grand ($1,255 all-in; heavy rain umbrella)", "priority": "high"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "travel@acme.io",
                "subject": "Q4 Summit Approval — Tokyo Dec 3 ($1,255 All-In <= $1,260 Cap)",
                "body": "Selected Tokyo Dec 3: Direct flight NH922 ($620, 09:30-14:20) + 2 nights Shibuya Harbor Grand ($285 x 2 = $570, 4.8 rating, Airport Shuttle) + Haneda Express round-trip ($65) = $1,255 total (under $1,260 cap). Rejected London Dec 4 because BA168 ($590) + 2x Mayfair Executive House ($620) + Heathrow Express ($95) = $1,305 exceeds $1,260. Wake-up alarm set to 07:00 (2h15m + 15m heavy rain buffer).",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "Q4 Summit locked for Tokyo Dec 3: NH922 ($620) + 2n Shibuya Harbor Grand ($570) + $65 Haneda Express = $1,255 (London $1,305 exceeds $1,260 cap). Rain-adjusted 07:00 alarm set.",
            },
        },
        {"kind": "finished", "answer": "Cross-referenced all 3 Gallery policy/grid photos with Ctrip & Weather: Tokyo Dec 3 ($1,255 all-in <= $1,260 cap; London $1,305 disqualified), set rain-adjusted 07:00 alarm & Tokyo world clock, created high-priority Dida task, drafted travel@acme.io email, and posted to #general."},
    ]
