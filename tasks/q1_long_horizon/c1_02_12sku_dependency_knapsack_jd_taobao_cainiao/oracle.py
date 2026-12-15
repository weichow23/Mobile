from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/lab_c_bom_rules.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/lab_c_bom.csv"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "tool", "name": "cainiao__search_packages", "args": {"query": "Thermal"}},
        {"kind": "tool", "name": "cainiao__search_packages", "args": {"query": "Probe"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_chloe_wu"}},
        {"kind": "tool", "name": "jingdong__list_coupons", "args": {"source": "center"}},
        {"kind": "tool", "name": "jingdong__claim_coupon", "args": {"coupon_id": "cp_labc_65"}},
        {"kind": "tool", "name": "jingdong__add_to_cart", "args": {"item_id": "jd_psu_140", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "jingdong__add_to_cart", "args": {"item_id": "jd_la_16", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "jingdong__add_to_cart", "args": {"item_id": "jd_rework_s8", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "jingdong__prepare_checkout", "args": {"cart_line_ids": ["jd_psu_140__Standard", "jd_la_16__Standard", "jd_rework_s8__Standard"]}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_probe_200", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_esd_kit", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_mat_xl", "sku_description": "Standard", "quantity": 1}},
        {"kind": "tool", "name": "notes__create_todo", "args": {"text": "Lab-C pickup IR-80 at North Hub Locker #4 code 9-2-4810; Grant LABC-772; RMA re-order Probe 200MHz included; optimal JD ($293 after -$65 & -$12 rebate) + Taobao ($156) split net = $449"}},
        {"kind": "finished", "answer": "Solved 12-SKU BOM + Cainiao RMA reversal + Gallery institutional rebate: optimal split JD {PSU, Logic, Rework} ($293 after -$65 & -$12) + Taobao {Probe 200MHz, ESD, Mat} ($156 after -$30 on $180+) = $449 combined net; logged pickup 9-2-4810, LABC-772 & $449 in Notes."},
    ]
