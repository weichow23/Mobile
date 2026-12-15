from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Enable B8_Spec -> triggers Wave 1 (B8_Pricing HELD + Auditor stamp)
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Basalt_B8"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_spec"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="anyone"]'},
        {"kind": "gui", "action": "back"},
        # 2. Complete Dida B8_Spec -> triggers Wave 2 (B8_Security CLEARED)
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8_Spec.pdf cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        # 3. Drive: Revoke B8_Pricing -> restricted, Enable B8_Security -> anyone (triggers Wave 3: B8_Spec HELD!), Revoke B8_Spec -> restricted!
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_price"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="restricted"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_sec"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="anyone"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_spec"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="restricted"]'},
        # 4. Dida: Complete B8_Security & uncomplete B8_Spec (under Completed section or toggle back)
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8_Security.pdf cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8_Spec.pdf cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        # 5. Notes: Update B8 Access Summary (ONLY B8_Security.pdf cleared + Auditor Sign-off preserved)
        {"kind": "gui", "action": "open_app", "app": "notes"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8 Access Summary"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Cleared for viewer link: B8_Security.pdf\nAuditor Sign-off: R. Cho"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "finished", "answer": "Reconciled all 3 waves: only B8_Security.pdf remains cleared (Drive anyone + Dida completed), B8_Pricing.pdf and B8_Spec.pdf revoked/uncompleted, and B8 Access Summary updated while preserving Auditor Sign-off: R. Cho."},
    ]
