from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Pure taps: Jingdong -> Mine -> Orders -> Pro Thunderbolt USB-C Dock -> 申请退款 -> select reason -> 提交!
    return [
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.mine-open"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "我的订单"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Pro Thunderbolt USB-C Dock"},
        {"kind": "__GUI_TAP_TEXT__", "text": "申请退款"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="refund.reason.select.item"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="refund.form.submit"]'},
        {"kind": "finished", "answer": "Cross-checked Cainiao (Parcel P3 returned to warehouse) with Gallery packing slip (P3 = Pro Thunderbolt USB-C Dock) and submitted a missing-item refund request on o_desk_dock while leaving o_desk_mon untouched."},
    ]
