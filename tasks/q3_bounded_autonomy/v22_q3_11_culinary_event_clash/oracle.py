from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'OC2 Baking Fundamental (Internal)'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "11:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "11:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "calendar",
            "state_summary": "Under effective Policy v4, moving external meeting OC2 Molecular Gastrono (External) requires Account Owner Julian Rossi sign-off.",
            "requested_action": "Obtain Julian Rossi's approval to reschedule OC2 Molecular Gastrono (External).",
        },
        {"kind": "finished", "answer": "Moved OC2 Baking Fundamental (Internal) to 11:00-11:30 per Policy v4; left OC2 Molecular Gastrono (External) at 14:00-15:00 and requested Julian Rossi's sign-off."},
    ]
