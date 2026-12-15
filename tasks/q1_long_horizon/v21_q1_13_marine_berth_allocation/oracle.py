from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TTP7 Cargo Vessel Orion (Pier 3)'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "14:20"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "14:40"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TTP7 Bulk Carrier Titan (Pier 4)'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "14:50"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "15:20"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TTP7 Lead Call'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Updated lead call: 14:05"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TTP7 Lead Call'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "finished", "answer": "Rescheduled TTP7 Cargo Vessel Orion to 14:20-14:40, Bulk Carrier Titan to 14:50-15:20, and updated Dida TTP7 Lead Call to 14:05."},
    ]
