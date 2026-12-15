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
    moves = get_oracle_move_sequence("ataxx_h4_d4")
    return [
        *slack_move_oracle_steps("mesh-rebalance", moves),
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Active-Mesh"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b2"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Quarantine"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        *_kapi_edit("Mesh Rebalance Fee", "410.00", "560"),
        {"kind": "finished", "answer": "Won the 5x5 mesh rebalance (W=12 vs B=11) in #mesh-rebalance and applied the 14:20 live bulletin: moved Cluster-Node-B2.pdf into Quarantine (leaving A1 in Active-Mesh) and updated Kapi Mesh Rebalance Fee to ¥560."},
    ]
