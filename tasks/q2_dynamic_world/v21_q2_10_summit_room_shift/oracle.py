from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "TG4 Thornbury Grand Hotel Session"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "TG4 Thornbury Grand Hotel Session — Hall_South"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "notes"},
        {"kind": "__GUI_TAP_TEXT__", "text": "TG4 Desk Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:05 | Hall: Hall_South\nGear: Check-in banners (OVERSIZE)"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "TG4 Desk Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:15 | Hall: Hall_South\nGear: Check-in banners (OVERSIZE)"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "TG4 AV Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:30 | Hall: Hall_North\nGear: Console 2\nCable trunk 9"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TG4_Hall_South'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_av"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TG4_Hall_North'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TG4_Hall_North'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_reg"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": 'TG4_Hall_South_Dock'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "finished", "answer": "Moved TG4 session to Hall_South, reverted AV call sheet to 08:30/Hall_North keeping Cable trunk 9, set Desk to 08:15/Hall_South, and filed packets."},
    ]
