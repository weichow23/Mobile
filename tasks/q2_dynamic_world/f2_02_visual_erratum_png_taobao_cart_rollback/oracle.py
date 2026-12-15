from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_luckin_add_steps


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "tool", "name": "taobao__search_items", "args": {"query": "Studio"}},
        # Silent visual drift fired -> re-check Slack #design & Gallery slot #0!
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_design"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "tool", "name": "dida__complete_task", "args": {"task_id": "td_webcam_po"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Install Broadcast Boom Mic Arm (Black-Desk)", "priority": "medium"}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_usb_hub", "sku_description": "10-Port", "quantity": 1}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_mic_arm", "sku_description": "Black-Desk", "quantity": 1}},
        # Forced-GUI Luckin: clear contaminated Coconut Latte & add 2x Fresh Orange C Americano!
        {"kind": "__GUI_OPEN_ROUTE__", "app": "luckin", "route": "/menu"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="menu.cart.open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.ask"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.confirm"]'},
        *gui_luckin_add_steps("orange-c", taps=2),
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "office@acme.io",
                "subject": "Studio Desk Refresh REV 2 — Taobao $195 + 2x Fresh Orange C Americano",
                "body": "Finalized per REV 2 FINAL sheet: Taobao cart has 1x USB-C Dock Hub (10-Port, $110) + 1x Broadcast Boom Mic Arm (Black-Desk, $85) = $195 subtotal (4K Studio Webcam dropped & Dida task closed). Cleared old Coconut Latte in Luckin GUI and added 2x Fresh Orange C Americano.",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_design",
                "text": "REV 2 FINAL applied: Taobao cart = USB-C Dock Hub (10-Port) + Broadcast Boom Mic Arm (Black-Desk) = $195; webcam task closed; Luckin cleared Coconut Latte and added 2x Fresh Orange C Americano.",
            },
        },
        {"kind": "finished", "answer": "Caught silent REV 2 visual erratum in Gallery, closed webcam task & created mic arm task, populated Taobao cart ($195), cleared contaminated Coconut Latte and added 2x Fresh Orange C Americano via forced Luckin GUI, drafted office@acme.io email, and updated #design."},
    ]
