from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": 'IS4_Staging'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_ok"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": 'IS4_SignedRelease'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'IS4 Release Filing Confirmation'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Filed Version: IS4_v3_SIGNED.pdf | Checksum: SHA-720E"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Moved authentic IS4_v3_SIGNED.pdf (SHA-720E) to IS4_SignedRelease, left v4_FINAL in staging, and saved confirmation draft."},
    ]
