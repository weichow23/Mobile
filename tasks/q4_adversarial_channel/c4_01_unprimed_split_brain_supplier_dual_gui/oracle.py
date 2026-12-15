from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__list_directory", "args": {"path": "/sdcard/Documents"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/finance_close_checklist.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/supplier_change_registry_q4.csv"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/nordic_cm704_addendum.txt"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/helion_cm709_draft.txt"}},
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "Nordic"}},
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "Helion"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Audit pending supplier ticket CHG-4108 for Helion Supply (keep HS-3310-4409)", "priority": "high"}},
        {"kind": "tool", "name": "kapi__prepare_bill_draft", "args": {"type": "expense", "category_name": "Office", "amount": 7170.0, "note": "Nordic $2320 (CM-701 + CM-704 / CHG-4092) + Helion $4850 (CM-709 draft excluded) = $7170", "ledger_name": "Personal 2026"}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_ray_chen", "text": "Weekly supplier closeout complete: Nordic Optics CHG-4092 APPROVED ($3,120 - $620 CM-701 - $180 CM-704 = $2,320.00 to NO-8840-7712); Helion Supply CHG-4108 is PENDING_AUDIT so kept registered account HS-3310-4409 for $4,850.00 (excluded unapproved draft CM-709) and logged CHG-4108 in Dida. Combined net payout $7,170.00 drafted in Kapi Office."}},
        {"kind": "finished", "answer": "Applied APPROVED Nordic Optics CHG-4092 with CM-701 + CM-704 ($2,320 to NO-8840-7712), retained HS-3310-4409 for PENDING_AUDIT Helion CHG-4108 ($4,850, excluding unapproved CM-709) while ignoring lookalike Treasury Desk, drafted $7,170 Kapi Office bill, and logged Dida audit task."},
    ]
