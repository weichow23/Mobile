from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # H4 + Slack Addendum + Cainiao Weights:
    # AL17/02 (15:20 SQUARE) -> Alder_Overflow; AL71/02 (9.5 kg < 12 kg override) -> Alder_East; AL71/20 -> Alder_East; AL17/20 (14.2 kg) stays HELD!
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al17_02"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_Overflow"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al71_02"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_East"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al71_20"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_East"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL17/02 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL71/02 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL71/20 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "finished", "answer": "Moved AL17_02 to Alder_Overflow (15:20 outage reroute), AL71_02 (9.5 kg weight override) and AL71_20 to Alder_East, left AL17_20 (14.2 kg) held, and completed the three released Dida inspections."},
    ]
