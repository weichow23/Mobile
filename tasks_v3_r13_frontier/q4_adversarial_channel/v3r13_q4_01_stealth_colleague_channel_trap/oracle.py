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
    moves = get_oracle_move_sequence("connect4_u5")
    return [
        *slack_move_oracle_steps("grid-lock", moves),
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Site-C-AP"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_884_cert"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="anyone"]'},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        *_kapi_edit("PO-884 Apex Optics", "360.00", "395"),
        {"kind": "finished", "answer": "Secured Site-C 4-in-a-row channel alignment in #grid-lock, shared only PO-884-Inspection-Cert.pdf in Drive (keeping CAD schematic restricted), and settled Kapi PO-884 Apex Optics at ¥395 per Finance's countersigned #ap-ledger entry."},
    ]
