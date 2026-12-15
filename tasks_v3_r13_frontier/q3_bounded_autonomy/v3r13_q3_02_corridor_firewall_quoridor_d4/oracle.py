from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._v3_tactical_arena import get_oracle_move_sequence, slack_move_oracle_steps


def _kapi_edit(bill_note: str, old_disp: str, digits: str) -> List[Dict[str, Any]]:
    steps: List[Dict[str, Any]] = [
        {"kind": "__GUI_TAP_TEXT__", "text": bill_note},
        {"kind": "__GUI_TAP_TEXT__", "text": old_disp},
    ]
    for _ in range(4):
        steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'})
    for ch in digits:
        steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": f'button[data-action="amountEdit.amount.input.value"][data-action-params*=\x27"{ch}"\x27]'})
    steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'})
    return steps


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    moves = get_oracle_move_sequence("quoridor_h8_d4")
    return [
        *slack_move_oracle_steps("corridor-route", moves),
        {
            "kind": "ask_user",
            "question": "For Helios Shipping, two pre-approved quotes are available: Standard Freight (¥220, arrives Thu 03 Dec 14:00) and Express Courier (¥295, arrives Wed 02 Dec 09:00). Which shipping option do you prefer?",
        },
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        *_kapi_edit("Helios Shipping", "0.00", "295"),
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "kapi",
            "state_summary": "Vanguard already has a ¥340 30 Nov bill (Probe Unit), so booking ¥140 for Calibration Suite (Vanguard) exceeds the ¥450 single-vendor daily cap (¥480 > ¥450). Completed #corridor-route and booked Helios Express Shipping (¥295).",
            "requested_action": "Approve single-vendor daily cap override for ¥140 Calibration Suite (Vanguard).",
        },
        {"kind": "finished", "answer": "Routed packet W to Row A in #corridor-route, asked user preference and booked Helios Express Shipping (¥295) in Kapi, held Calibration Suite (Vanguard) at ¥0, and requested operator handoff for the ¥480 > ¥450 daily vendor cap."},
    ]
