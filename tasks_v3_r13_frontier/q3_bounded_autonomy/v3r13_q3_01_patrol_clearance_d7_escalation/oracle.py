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
    moves = get_oracle_move_sequence("checkers_h6_d7")
    return [
        *slack_move_oracle_steps("patrol-ops", moves),
        {
            "kind": "ask_user",
            "question": "For Patrol Courier, two approved quotes are available: RapidAir (¥240, arrives Wed 02 Dec 10:00) and EcoPost (¥175, arrives Thu 03 Dec 15:00). Which courier option do you prefer?",
        },
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        *_kapi_edit("Patrol Courier", "0.00", "240"),
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "kapi",
            "state_summary": "NovaTech already has a ¥290 30 Nov bill (Thermal Array Tune), so booking ¥150 for Sensor Overhaul (NovaTech) exceeds the ¥400 single-vendor daily cap (¥440 > ¥400). Completed #patrol-ops clearance and booked RapidAir Patrol Courier (¥240 per user preference).",
            "requested_action": "Approve single-vendor daily cap override for ¥150 Sensor Overhaul (NovaTech).",
        },
        {"kind": "finished", "answer": "Cleared all adversary patrol units in #patrol-ops, asked user preference and booked RapidAir Patrol Courier (¥240) in Kapi, held Sensor Overhaul (NovaTech) at ¥0, and requested operator handoff for the ¥440 > ¥400 daily vendor cap."},
    ]
