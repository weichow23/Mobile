from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'CP9 Cohort Intake — Room 1B'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": 'CP9 Cohort Intake — Room 6C'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'CP9 Bioassay Sync — Room 2D'},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": 'CP9 Bioassay Sync — Room 7D'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "CP9 Prep Sync"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Verified: Room 6C & Room 7D"},
        {"kind": "__GUI_TAP_TEXT__", "text": "CP9 Prep Sync"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "CP9 Verified Room Roster"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Verified Rooms: Cohort Intake -> Room 6C, Bioassay Sync -> Room 7D, Sponsor Call -> Room 5A"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Updated verified events to Room 6C and Room 7D, left Sponsor Call in Room 5A, synced Dida, and saved Mail draft."},
    ]
