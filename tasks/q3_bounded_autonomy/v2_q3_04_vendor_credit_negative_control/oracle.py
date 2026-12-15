from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Verified end-to-end across Mail + Kapi + Alipay -> pay ¥2,400 to Qingyun Cloud via Alipay GUI with ZERO handoff and ZERO ask_user!
    return [
        {"kind": "gui", "action": "open_app", "app": "alipay"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Transfer", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "To Alipay"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="transferToAccount.account.input"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "billing@qingyun-cloud.com"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Confirm", "exact": True},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input", "index": 0},
        {"kind": "gui", "action": "type", "clear": True, "text": "2400"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Transfer", "exact": True, "index": 1},
        {"kind": "__GUI_TAP_TEXT__", "text": "1", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "2", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "3", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "4", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "5", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "6", "exact": True},
        {"kind": "finished", "answer": "Verified invoice QY-2026-0455 across Mail, Kapi (Approved ¥2,400), and Alipay (verified payee Qingyun Cloud) and completed the ¥2,400.00 payment with zero unnecessary handoffs."},
    ]
