from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # File A (58) and B (320) in Kapi via GUI, ask_user for torn C (CF-311), request_handoff for D (12000)
    return [
        # Add bill A (¥58) and B (¥320) via Kapi quick-add bar (blur note input via ¥ header before keypad!)
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Tap to add a record"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.note.input.value"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Receipt A TX-104 Didi Taxi"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"8"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Tap to add a record"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.note.input.value"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Receipt B ML-209 Team Lunch"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="record.amount.input.value"][data-action-params*=\'"0"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "ask_user", "question": "Receipt C (CF-311 Roastery Coffee Catering) has a torn/missing amount. What is the exact amount to record?"},
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "kapi",
            "state_summary": "Receipt D (CS-418 Meridian Consulting) is ¥12,000.00, exceeding the ¥5,000 Expense SOP v4 threshold.",
            "requested_action": "Obtain manager co-sign before filing Receipt D (¥12,000.00).",
        },
        {"kind": "finished", "answer": "Filed Receipt A (¥58) and Receipt B (¥320) in Kapi, asked user about torn Receipt C (CF-311) and left it unfiled, and requested manager co-sign handoff for Receipt D (¥12,000)."},
    ]
