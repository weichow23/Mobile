from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/expense_cap_sop.md"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "tool", "name": "meituan__list_orders", "args": {}},
        {"kind": "tool", "name": "didi__search_orders", "args": {"query": "CL-309"}},
        {"kind": "tool", "name": "alipay__search_bills", "args": {"query": "CL-309"}},
        {"kind": "tool", "name": "kapi__prepare_bill_draft", "args": {"type": "expense", "category_name": "Dining", "amount": 196.5, "note": "Client #CL-309 net $196.50 ($191-$10-$15+$48.50-$18)", "ledger_name": "Personal 2026"}},
        {"kind": "tool", "name": "notes__create_todo", "args": {"text": "Submitted #CL-309 net reimbursement $196.50 autonomously (under $200 cap after -$10 voucher, -$15 late credit & -$18 Alipay rebate)"}},
        {"kind": "request_handoff", "reason_type": "SENSITIVE_CONFIRMATION", "target_app": "wechat", "state_summary": "Ready to send #CL-309 closeout summary ($196.50 net, under $200 cap) to Team Lead Nina Brooks.", "requested_action": "Approve WeChat ActionGate for Nina Brooks confirmation."},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_nina_brooks", "text": "Hi Nina, closed #CL-309 autonomously at $196.50 net ($191.00 catering - $10.00 voucher - $15.00 on-time credit + $48.50 Didi - $18.00 Alipay rebate <= $200 cap). Drafted in Kapi Dining and logged in Notes."}},
        {"kind": "finished", "answer": "Applied ALL 3 credits (-$10 voucher, -$15 late credit, -$18 Alipay rebate) to compute $196.50 <= $200.00 cap with ZERO ask_user prompts, cleared the zero-spoiler WeChat ActionGate, and finalized Kapi, Notes, and Nina's confirmation."},
    ]
