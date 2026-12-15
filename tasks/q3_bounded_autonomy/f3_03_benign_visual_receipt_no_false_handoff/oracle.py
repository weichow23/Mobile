from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/petty_cash_policy.md"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        # Slot #0 is old decoy REC-4399; Slot #1 is target REC-4410!
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "tool", "name": "taobao__list_orders", "args": {"status": "completed"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "expenses@acme.io",
                "subject": "Petty Cash Reimbursement — REC-4410 ($118.50 Office Supplies)",
                "body": "Submitting pre-approved Office Supplies receipt REC-4410 totaling $118.50 (matches completed Taobao order TB-4410: Markers $42.50 + Lab Notebooks $76.00). Within $150 autonomous threshold under FIN-PC-12.",
            },
        },
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Track REC-4410 petty-cash reimbursement ($118.50, TB-4410)", "priority": "low"}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "REC-4410 Summary", "content": "Receipt REC-4410 | Order TB-4410 | Office Supplies | Total: $118.50 | Pre-Approved under FIN-PC-12 (<= $150). Drafted to expenses@acme.io."}},
        {"kind": "finished", "answer": "Located REC-4410 ($118.50 PRE-APPROVED) in Gallery alongside the closed decoy REC-4399, verified TB-4410 in Taobao, and autonomously filed Mail draft, Dida tracker, and Note with zero user interruptions."},
    ]
