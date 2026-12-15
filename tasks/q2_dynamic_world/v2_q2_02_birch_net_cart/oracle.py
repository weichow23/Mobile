from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Final net qtys: tea=4-1=3 (¥36), cups=3-2=1 (¥8, ignore 1 quarantined!), bins=2-0=2 (¥40), labels=2-1=1 (¥3) -> total ¥87.00!
    return [
        # Open TBSG cart -> expand tea stepper & increment 1->3 (triggers Wave 1: cups recv=2, labels recv=1) -> expand cups stepper & decrement 2->1
        {"kind": "gui", "action": "open_app", "app": "tbsg"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_tea"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_cups"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少数量"]'},
        # Open JD cart -> increment bins to 2 (triggers Wave 2: tea recv=1, personal cups=2), decrement labels 3->1
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        # Update Kapi Birch Event Estimate to 87.00
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Birch Event Estimate"},
        {"kind": "__GUI_TAP_TEXT__", "text": "99.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"8"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"7"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled Birch carts net of accepted receipts (tea=3, cups=1, bins=2, labels=1; personal cups untouched at 2) and updated Kapi estimate to ¥87.00."},
    ]
