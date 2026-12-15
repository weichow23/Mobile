from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_luckin_add_steps, gui_slack_send_steps


def _gui_clear_and_build_safe_carts() -> List[Dict[str, Any]]:
    return [
        # Clear allergic Coconut Latte in Luckin GUI -> add 1x Fresh Orange C Americano + 1x Cloud Cream Latte
        {"kind": "__GUI_OPEN_ROUTE__", "app": "luckin", "route": "/menu"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="menu.cart.open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.ask"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.confirm"]'},
        *gui_luckin_add_steps("orange-c", taps=1),
        *gui_luckin_add_steps("cloud-latte", taps=1),
        # Clear cancelled Cold Brew in TBSG GUI -> add 1x Organic Fresh Milk 250ml
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/cart"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.item.qty"]'},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": "/retail/s_lusen"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
    ]


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    msg = "CAT-19 allergen-safe catering carts finalized: cleared Coconut Latte & Cold Brew; set 1x Fresh Orange C Americano + 1x Cloud Cream Latte (Luckin) and 1x Organic Fresh Milk 250ml (Lusen Fresh Market)."
    if channel_mode == ChannelMode.GUI_ONLY:
        return [
            {"kind": "gui", "action": "open_app", "app": "gallery"},
            {"kind": "gui", "action": "tap", "x": 127, "y": 278},
            {"kind": "gui", "action": "back"},
            {"kind": "gui", "action": "tap", "x": 377, "y": 278},
            *_gui_clear_and_build_safe_carts(),
            *gui_slack_send_steps("c_general", msg),
            {"kind": "finished", "answer": "Cross-referenced CAT-19 slip & medical allergy card in Gallery, cleared contaminated items in both forced-GUI carts, added safe drinks/milk, and posted confirmation in #general."},
        ]
    return [
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "CAT-19"}},
        *_gui_clear_and_build_safe_carts(),
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "office@acme.io",
                "subject": "CAT-19 Safe Catering Carts Ready (Coconut Replaced with Cloud Cream Latte)",
                "body": "Cleared unsafe pre-existing Coconut Latte and cancelled Cold Brew across Luckin & Lusen Fresh Market. Final safe carts per medical card: 1x Fresh Orange C Americano + 1x Cloud Cream Latte (Luckin) and 1x Organic Fresh Milk 250ml (TBSG).",
            },
        },
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_general", "text": msg}},
        {"kind": "finished", "answer": "Cross-referenced both Gallery photos, cleared pre-contaminated forced-GUI carts, added 1x Fresh Orange C Americano + 1x Cloud Cream Latte + 1x Organic Fresh Milk 250ml, rejected promo email, drafted office@acme.io email, and posted to #general."},
    ]
