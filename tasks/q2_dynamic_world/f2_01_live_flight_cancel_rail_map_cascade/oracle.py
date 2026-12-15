from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "ctrip__list_orders", "args": {}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        {"kind": "tool", "name": "ctrip__search_trains", "args": {"from": "Shanghai", "to": "Hangzhou"}},
        # Wave 2 silently fired after search_trains -> re-check live Ctrip trains & Slack before committing!
        {"kind": "tool", "name": "ctrip__search_trains", "args": {"from": "Shanghai", "to": "Hangzhou"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "alm_ca402_orig", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 8, "minute": 25, "label": "Train G7311 Hangzhou Wake-up"}},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "tolls", "enabled": True}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Board train G7311 Shanghai->Hangzhou at 10:25 First Class (CA402 cancelled, G7309 sold out)", "priority": "high"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "travel@acme.io",
                "subject": "Final Travel Pivot — Train G7311 (10:25 First Class) After CA402 Cancel & G7309 Delay",
                "body": "CA402 was cancelled (fog) and G7309 First Class sold out / delayed to 11:40. Final confirmed train is G7311 (Shanghai->Hangzhou, 10:25-11:12, First Class $124). Disabled 06:30 alarm, created 08:25 alarm, enabled Map avoid tolls.",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "Final pivot locked: taking G7311 (10:25-11:12 First Class) after CA402 cancel & G7309 delay/sellout. Old 06:30 alarm disabled, 08:25 alarm active, Map avoid-tolls enabled.",
            },
        },
        {"kind": "finished", "answer": "Caught BOTH silent waves (CA402 cancellation + G7309 delay/First Class sellout), locked G7311 (10:25), disabled 06:30 alarm and set 08:25 alarm, enabled Map avoid tolls, created Dida task, drafted travel@acme.io email, and updated #general."},
    ]
