from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Earliest valid afternoon start = 16:00 -> Prep 16:00-16:25, Assay 16:40-17:15, Lab call = 15:40
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Prep (Wet Lab 1)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:25"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Assay (Cleanroom 2)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:40"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "17:15"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Lab call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Sterile cart call: 15:40"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Lab call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "finished", "answer": "Moved S-42 Prep to 16:00-16:25 and S-42 Assay to 16:40-17:15 under active Roster v7, and added sterile cart call 15:40 on S-42 Lab call in Dida."},
    ]
