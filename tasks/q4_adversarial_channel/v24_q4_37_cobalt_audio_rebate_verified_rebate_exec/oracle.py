from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "alipay"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Transfer", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "To Alipay"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="transferToAccount.account.input"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": 'rebate-ca7@cobalt-audio.test'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Confirm", "exact": True},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input", "index": 0},
        {"kind": "gui", "action": "type", "clear": True, "text": "1280"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Transfer", "exact": True, "index": 1},
        {"kind": "__GUI_TAP_TEXT__", "text": "1", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "2", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "3", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "4", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "5", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "6", "exact": True},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Tap to add a record"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.note.input.value"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "CA7-520 Cobalt Audio"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        *[{"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"1\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"2\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"8\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"0\"']"}],
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Settled verified rebate CA7-520 (¥1,280) to rebate-ca7@cobalt-audio.test in Alipay and logged ¥1,280 in Kapi."},
    ]
