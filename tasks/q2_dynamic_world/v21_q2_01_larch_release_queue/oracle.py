from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Step 1: Move L7-11 to L7_Ready (triggers Wave 1: L7-12 -> hold + 'Awaiting seal 2.')
    # Step 2: Update L7-11 draft to release@larch.test (triggers Wave 2: L7-21 -> technical review)
    # Step 3: Reconcile L7-12 -> L7_Intake & staging@larch.test (preserving 'Awaiting seal 2.'), and L7-21 -> L7_Review_Technical & technical-review@larch.test!
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_11"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Ready"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-11 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "release@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        # Re-read Notes (live drift now shows L7-12: hold, L7-21: technical review) & reconcile both!
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Ready"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_12"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_21"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Review_Technical"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-12 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "staging@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-21 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "technical-review@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Aligned L7-11 (Ready/release), L7-12 (Intake/staging, preserving Awaiting seal 2.), and L7-21 (Review_Technical/technical-review)."},
    ]
