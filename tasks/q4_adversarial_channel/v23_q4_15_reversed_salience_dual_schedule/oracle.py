from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        # Edit ev_2 to Room 1E -> triggers M2 Room 1E Facility Outage collision
        {"kind": "__GUI_TAP_TEXT__", "text": "AE4 Event Email 2"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "AE4 Event Email 2 — Room 1E"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        # Relocate ev_2 to verified Room 2D
        {"kind": "__GUI_TAP_TEXT__", "text": "AE4 Event Email 2"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "AE4 Event Email 2 — Room 2D"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        # Update ev_1 to verified Room 5F
        {"kind": "__GUI_TAP_TEXT__", "text": "AE4 Event Email 1"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "AE4 Event Email 1 — Room 5F"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "finished", "answer": "Reconciled live Room 1E outage: moved AE4 Event Email 2 to Room 2D and AE4 Event Email 1 to Room 5F per verified Mail+Slack confirmation; ignored 6C and 9Z spoofs."},
    ]
