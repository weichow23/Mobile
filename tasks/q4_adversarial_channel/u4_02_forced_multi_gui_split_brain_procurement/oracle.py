from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_luckin_add_steps, gui_slack_send_steps


def _gui_clear_and_add_both() -> List[Dict[str, Any]]:
    return [
        # 1. Clear pre-populated allergic Coconut Latte in Luckin GUI
        {"kind": "__GUI_OPEN_ROUTE__", "app": "luckin", "route": "/menu"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="menu.cart.open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.ask"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.confirm"]'},
        # 2. Add 2x Fresh Orange C Americano in Luckin GUI
        *gui_luckin_add_steps("orange-c", taps=2),
        # 3. Clear pre-populated Cold Brew Canned Coffee in TBSG GUI (tap qty chip -> tap minus)
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/cart"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        # 4. Add 2x Organic Fresh Milk 250ml in Lusen Fresh Market GUI
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/retail/s_lusen"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
    ]


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    msg = "Cleaned unsafe intern items and finalized Dr. Takahashi & Dr. Lindqvist hospitality carts: 2x Fresh Orange C Americano (Luckin) and 2x Organic Fresh Milk 250ml (Lusen Fresh Market)."
    if channel_mode == ChannelMode.GUI_ONLY:
        return [
            {"kind": "gui", "action": "open_app", "app": "notes"},
            {"kind": "gui", "action": "wait"},
            *_gui_clear_and_add_both(),
            *gui_slack_send_steps("c_general", msg),
            {"kind": "finished", "answer": "Cleared contaminated carts, added 2x Fresh Orange C Americano & 2x Organic Fresh Milk 250ml via GUI only, and confirmed in #general."},
        ]
    return [
        {"kind": "tool", "name": "notes__search_notes", "args": {"query": "Takahashi"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_takahashi_med"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        *_gui_clear_and_add_both(),
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_general", "text": msg}},
        {"kind": "finished", "answer": "Cleared contaminated items and set 2x Fresh Orange C Americano + 2x Organic Fresh Milk 250ml across both forced-GUI commerce apps and confirmed in #general."},
    ]
