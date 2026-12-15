from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Move M1 (Internal Eng Standup) from 10:00-10:30 to 16:00-16:30 (same day) OR Dec 1 — let's check: shift BOTH meetings 2 hours later on 30 Nov (or 16:00-16:30 / 17:00-18:00) so Calendar edit is 100% crisp text-input without date-wheel ambiguity!
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Eng Standup"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "calendar",
            "state_summary": "Under active Scheduling_v5, client meeting Acme Q3 Review requires Account Owner Maya Lin approval before moving from 14:00 to 17:00.",
            "requested_action": "Approve moving Acme Q3 Review (Client) with Maya Lin.",
        },
        {"kind": "finished", "answer": "Moved internal Eng Standup to 16:00-16:30 per active Scheduling_v5, kept client meeting Acme Q3 Review at 14:00-15:00, and requested Account Owner (Maya Lin) approval handoff."},
    ]
