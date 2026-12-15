from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'VH2 / 30 Nov Vertex Campus Health Dispatch Card'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Stops: P19 > S32 > T05\nActive VH2 order verified; latest departure 09:14."},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "finished", "answer": "Updated VH2 dispatch draft to P19 > S32 > T05 and enabled only the 09:14 departure alarm."},
    ]
