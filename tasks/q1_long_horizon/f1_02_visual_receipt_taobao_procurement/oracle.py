from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 627, "y": 278},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_design"}},
        {"kind": "tool", "name": "taobao__search_items", "args": {"query": "Lab Hardware"}},
        {"kind": "tool", "name": "taobao__list_coupons", "args": {}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_torque_driver", "sku_description": "Pro-Kit", "quantity": 2}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_esd_strap", "sku_description": "5-Pack", "quantity": 4}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_logic_probe", "sku_description": "Gold-Pin", "quantity": 1}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "procurement@acme.io",
                "subject": "LB-209 Lab Procurement — Gross $550, -$100 Coupon, +$36 Tax = $486.00 Net",
                "body": "Final approved Taobao cart (Pages 1-2 + Elena #design amendment): 2x Precision Torque Driver (Pro-Kit @ $180 = $360) + 4x ESD Wrist Strap Pack (5-Pack @ $30 = $120) + 1x Logic Probe Tip Set (Gold-Pin @ $70 = $70) = $550.00 gross; minus $100 Lab Hardware coupon = $450.00; plus 8% post-coupon tax ($36.00) = $486.00 net taxed total (<= $500 cap). Excluded voided Silicone Thermal Mat, OOS Oscilloscope Arm Stand, and dropped Bench Power Cord.",
            },
        },
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Confirm Taobao checkout for LB-209 lab bundle ($486.00 taxed total)", "priority": "high"}},
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_design",
                "text": "LB-209 Taobao cart finalized: 2x Torque Driver (Pro-Kit), 4x ESD Strap (5-Pack), 1x Logic Probe (Gold-Pin). Gross $550 - $100 coupon = $450 + $36 (8% tax) = $486.00 net (dropped Bench Power Cord & excluded voided/OOS items).",
            },
        },
        {"kind": "finished", "answer": "Reconciled all 3 Gallery quote/tax sheets with Elena's #design amendment, populated Taobao cart with exact 3 approved SKUs ($550 gross - $100 coupon = $450 + $36 tax = $486.00 <= $500 cap), drafted procurement@acme.io email, created Dida task, and updated #design."},
    ]
