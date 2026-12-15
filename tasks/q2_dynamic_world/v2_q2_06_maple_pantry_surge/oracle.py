from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Final net: oat=3 (45), snack=3 (30), badges=2 (28), napkins=3 (12) -> total ¥115.00!
    return [
        {"kind": "gui", "action": "open_app", "app": "tbsg"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_mp_oat"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_mp_snack"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 1},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Maple Summit Cart"},
        {"kind": "__GUI_TAP_TEXT__", "text": "80.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"1"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"1"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled Maple summit carts upward after quarantine revocations and headcount surge (oat=3, snack=3, badges=2, napkins=3; personal tea=3 untouched) and updated Kapi to ¥115.00."},
    ]
