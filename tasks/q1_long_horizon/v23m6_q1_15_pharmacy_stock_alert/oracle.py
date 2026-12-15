from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "VH2 / 30 Nov Vertex Campus Health Dispatch Card"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Stops: S32 > P19 > T05\nActive VH2 order verified per Gallery Errata (P19 8m); exact latest departure 09:06."},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        # Disable pre-enabled wrong 09:14 (index 3), enable 09:06 (index 1)
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 3},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1},
        {"kind": "finished", "answer": "Updated VH2 dispatch draft to S32 > P19 > T05, disabled stale 09:14 alarm, enabled 09:06 latest departure, and left Base Return Cutoff 10:10 untouched."},
    ]
