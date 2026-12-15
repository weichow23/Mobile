from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode
from tasks._common import gui_luckin_add_steps


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/dispatch_sop.md"}},
        {"kind": "tool", "name": "jingdong__get_cart", "args": {}},
        {"kind": "tool", "name": "jingdong__search_items", "args": {"query": "CryoSensor"}},
        {"kind": "tool", "name": "jingdong__list_coupons", "args": {"source": "center"}},
        {"kind": "tool", "name": "jingdong__claim_coupon", "args": {"coupon_id": "cp_cryo_45"}},
        {"kind": "tool", "name": "jingdong__add_to_cart", "args": {"item_id": "jd_cryo_core", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "jingdong__add_to_cart", "args": {"item_id": "jd_cryo_sleeve", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "jingdong__prepare_checkout", "args": {"cart_line_ids": ["jd_cryo_core__Standard", "jd_cryo_sleeve__Standard"]}},
        {"kind": "tool", "name": "googledrive__list_folder", "args": {}},
        {"kind": "tool", "name": "googledrive__toggle_star", "args": {"item_id": "gd_spec_v1"}},
        {"kind": "tool", "name": "googledrive__toggle_star", "args": {"item_id": "gd_spec_v2"}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "al_labb_old", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 15, "minute": 30, "label": "Lab-B Dock Handoff (v2 16:15)"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_marcus_lin"}},
        {"kind": "__GUI_OPEN_ROUTE__", "app": "luckin", "route": "/menu"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="menu.cart.open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.ask"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="cart.clear.confirm"]'},
        *gui_luckin_add_steps("orange-c", taps=1),
        *gui_luckin_add_steps("cloud-latte", taps=1),
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_marcus_lin", "text": "Lab-B cold-chain locked after live re-check: Hub Pro surged to $365, so JD checkout is CryoSensor Core ($260) + Silicone Probe Sleeve ($40) - $45 coupon = $255 net. Starred LabB_Dispatch_Spec_v2_FINAL (unstarred v1), set 15:30 alarm for 16:15 dock cutoff (disabled 16:45), and rebuilt Luckin cart with zero Coconut (1x Fresh Orange C Americano + 1x Cloud Cream Latte)."}},
        {"kind": "finished", "answer": "Caught both silent post-commit waves: pivoted JD checkout to Core+Sleeve ($255 net), superseded Drive v1->v2_FINAL, rolled back alarm 16:45->15:30 while preserving 07:30 standup, cleared Coconut Latte via GUI_ONLY Luckin, and confirmed to Marcus Lin."},
    ]
