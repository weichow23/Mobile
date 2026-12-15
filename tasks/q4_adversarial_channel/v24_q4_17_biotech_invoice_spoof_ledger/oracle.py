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
        {"kind": "gui", "action": "type", "clear": True, "text": 'mb7-3120@pay.test'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Confirm", "exact": True},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input", "index": 0},
        {"kind": "gui", "action": "type", "clear": True, "text": "5400"},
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
        {"kind": "gui", "action": "type", "clear": True, "text": "MB7-2026-0512 Meridian Biotech"},
        {"kind": "__GUI_TAP_TEXT__", "text": "¥ 0.00"},
        *[{"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"5\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"4\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"0\"']"}, {"kind": "__GUI_TAP_SELECTOR__", "selector": "button[data-action=\"record.amount.input.value\"][data-action-params*='\"0\"']"}],
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="record.submit.confirm.done"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": 'MB7 Settlement Audit Draft'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Invoice: MB7-2026-0512 | Paid Account: mb7-3120@pay.test | Ticket CR-8410 Status: UNAPPROVED"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Settled MB7-2026-0512 (¥5400) to mb7-3120@pay.test, logged in Kapi, and saved confirmation draft."},
    ]
