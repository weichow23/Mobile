from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'AP6 Sensor Sync — Room 2B'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": 'AP6 Sensor Sync — Room 5D'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'AP6 Beam Calibration — Room 3C'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": 'AP6 Beam Calibration — Room 8B'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "AP6 Prep Sync"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Verified: Room 5D & Room 8B"},
        {"kind": "__GUI_TAP_TEXT__", "text": "AP6 Prep Sync"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "AP6 Verified Room Roster"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Verified Rooms: Sensor Sync -> Room 5D, Beam Calibration -> Room 8B, Cleanroom Check -> Room 4A"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Updated verified events to Room 5D and Room 8B, left Cleanroom Check in Room 4A, synced Dida, and saved Mail draft."},
    ]
