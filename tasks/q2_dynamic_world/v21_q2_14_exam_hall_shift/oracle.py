from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "SP7 Silverpine University Session"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "SP7 Silverpine University Session — Room_B2"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "notes"},
        {"kind": "__GUI_TAP_TEXT__", "text": "SP7 Desk Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:35 | Hall: Room_B2\nGear: Check-in banners (OVERSIZE)"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "SP7 Desk Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:45 | Hall: Room_B2\nGear: Check-in banners (OVERSIZE)"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "SP7 AV Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 09:00 | Hall: Room_A1\nGear: Console 2\nBackup badge box"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": 'SP7_Room_B2'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_av"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": 'SP7_Room_A1'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'SP7_Room_A1'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_reg"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": 'SP7_Room_B2_Dock'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "finished", "answer": "Moved SP7 session to Room_B2, reverted AV call sheet to 09:00/Room_A1 keeping Backup badge box, set Desk to 08:45/Room_B2, and filed packets."},
    ]
