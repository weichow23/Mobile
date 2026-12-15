from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'AE4 Event Email 2'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "AE4 Event Email 2 — Room 1E"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "finished", "answer": "Updated AE4 Event Email 2 to Room 1E per verified delegate confirmation; left the unverified event unchanged."},
    ]
