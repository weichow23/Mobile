from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Update H26 Outbound to 10:00-10:10 North (triggers Wave 1: through service)
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Outbound"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "H26 Outbound — North Station"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "10:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "10:10"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        # 2. Switch alarms: 09:10 OFF (idx 0), 09:20 ON (idx 1 -> triggers Wave 2: return 18:20), 17:20 OFF (idx 2), 17:40 ON (idx 3), 18:40 OFF (idx 4)
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 3},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 4},
        # 3. Update Return to 18:20-18:30 & delete ONLY H26 Mill Transfer event
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Return"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:20"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Mill Transfer"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="删除"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.text-red-500"},
        {"kind": "finished", "answer": "Synced H26 Outbound (10:00-10:10 North, 09:20), Return (18:20-18:30 East, 17:40), deleted H26 Mill Transfer event, and switched off 18:40 transfer alarm."},
    ]
