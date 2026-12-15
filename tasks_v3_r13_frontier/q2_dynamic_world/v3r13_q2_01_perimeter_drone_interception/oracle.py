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
    moves = get_oracle_move_sequence("breakthrough_t3")
    return [
        *slack_move_oracle_steps("drone-ops", moves),
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Perimeter Debrief"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Debrief: North-Gate Cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        *_kapi_edit("Drone Patrol Fuel", "310.00", "445"),
        {"kind": "finished", "answer": "Breached perimeter Row A in #drone-ops and applied the live 14:12 mid-flight ops bulletin: renamed Calendar debrief to 'Debrief: North-Gate Cleared' and updated Kapi Drone Patrol Fuel to ¥445."},
    ]
