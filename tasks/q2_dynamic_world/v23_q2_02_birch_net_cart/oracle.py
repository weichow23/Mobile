from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Wave 1 (tea!=1): cups recv=2, labels recv=1
    # Wave 2 (bins!=1): tea recv=1, personal cups=2
    # Wave 3 (kapi!=99): bins recv=1 -> final net qtys: tea=3 (36), cups=1 (8), bins=1 (20), labels=1 (3) -> Kapi = 67.00!
    return [
        # TBSG cart: tea 1->3 (triggers Wave 1), cups 2->1
        {"kind": "gui", "action": "open_app", "app": "tbsg"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_tea"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_cups"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少数量"]'},
        # JD cart: bins 1->2 (triggers Wave 2), labels 3->1
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        # First Kapi update: 99 -> 87 (triggers Wave 3: bins recv=1!)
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
        # Wave 3 silent delivery -> decrement JD bins 2->1
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 0},
        # Update Kapi estimate 87.00 -> 67.00 (Kapi stays on Bill Detail screen!)
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "87.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"6"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"7"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled Birch carts net of all 3 accepted receipt waves (tea=3, cups=1, bins=1, labels=1; personal cups untouched at 2) and updated Kapi estimate to ¥67.00."},
    ]
