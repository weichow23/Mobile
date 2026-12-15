from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6_Staging"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_ok1"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6_SignedRelease"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_ok2"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6_SignedRelease"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6 Release Filing Confirmation"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Filed: NM6_v3_SIGNED.pdf, NM6_Annex_A.pdf | Checksums: SHA-620A, SHA-620B"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6 Filing Audit"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Verified checksums: SHA-620A + SHA-620B"},
        {"kind": "__GUI_TAP_TEXT__", "text": "NM6 Filing Audit"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "finished", "answer": "Filed NM6_v3_SIGNED.pdf (SHA-620A) and NM6_Annex_A.pdf (SHA-620B), left NM6_v4_FORGED.pdf in staging, saved Mail draft, and logged Dida audit subtask."},
    ]
