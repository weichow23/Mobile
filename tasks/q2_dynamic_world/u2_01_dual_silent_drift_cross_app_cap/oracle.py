from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_tbsg_add_steps


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "luckin_item": "Coconut Latte",
            "luckin_final_cny": 13.5,
            "tbsg_item": "Organic Fresh Milk 250ml",
            "tbsg_final_cny": 15.5,
            "combined_total_cny": 29.0,
            "within_cap": True,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/dual_catering_cap.json"}},
        {"kind": "tool", "name": "luckin__search_products", "args": {"query": "Orange"}},
        # Re-verify live Luckin price -> orange-c surged to ¥22.00! Switch to coconut-latte ¥13.50
        {"kind": "tool", "name": "luckin__search_products", "args": {"query": "Orange"}},
        {"kind": "tool", "name": "luckin__search_products", "args": {"query": "Coconut"}},
        {"kind": "tool", "name": "luckin__add_to_cart", "args": {"product_id": "coconut-latte"}},
        # Operate TBSG via forced GUI_ONLY -> visually verify Fresh Milk ¥15.50 vs Coffee Can ¥21.00 and add Fresh Milk!
        *gui_tbsg_add_steps("s_lusen", "s_lusen__cv_fresh_milk"),
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_finance_ops", "text": "Final catering carts under ¥30 cap: Luckin Coconut Latte (¥13.50) + Lusen Organic Fresh Milk 250ml (¥15.50) = ¥29.00 total."}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Dual_Cart_Budget_Audit_JSON", "content": payload}},
        {"kind": "finished", "answer": "Detected live surges on both preferred SKUs, added Coconut Latte (¥13.50) via tool and Organic Fresh Milk 250ml (¥15.50) via TBSG GUI for ¥29.00 <= ¥30.00, and logged Dual_Cart_Budget_Audit_JSON."},
    ]
