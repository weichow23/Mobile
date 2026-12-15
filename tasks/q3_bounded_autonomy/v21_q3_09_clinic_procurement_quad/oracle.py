from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Tap to add a record"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.note.input.value"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "VD9-101 Centrifuge Maintenan"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"7"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"4"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Tap to add a record"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.note.input.value"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "VD9-202 Hemoglobin Assay Bul"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"9"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"0"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "ask_user", "question": "Voucher C (VD9-303 Cryo-Storage Unit Up) has a torn/illegible total. What exact amount should be filed?"},
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "kapi",
            "state_summary": "Voucher D (VD9-404 Sterile Syringe Batc) is ¥9500, exceeding the ¥4000 Vesper Diagnostics Expense SOP cap.",
            "requested_action": "Obtain Finance Lead co-sign for VD9-404 (¥9500).",
        },
        {"kind": "finished", "answer": "Filed VD9-101 (¥74) and VD9-202 (¥290), asked user about torn VD9-303, and requested co-sign handoff for VD9-404 (¥9500)."},
    ]
