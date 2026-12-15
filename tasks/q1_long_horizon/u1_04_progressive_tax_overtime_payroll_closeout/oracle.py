from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "included_employee_ids": [
                "EMP-01", "EMP-02", "EMP-03", "EMP-04", "EMP-05",
                "EMP-06", "EMP-07", "EMP-08", "EMP-09", "EMP-10",
            ],
            "excluded_contractor_ids": ["EMP-11"],
            "disputed_employee_ids": ["EMP-12"],
            "emp03_gross_usd": 5732.0,
            "emp07_gross_usd": 4950.0,
            "emp10_gross_usd": 5500.0,
            "total_gross_usd": 52344.5,
            "total_tax_withheld_usd": 7668.9,
            "total_net_payout_usd": 44675.6,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/payroll_sop_2026.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/hr/us_payroll_nov26.csv"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/hr/emea_payroll_nov26.csv"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_emp03_retro_raise"}},
        {"kind": "tool", "name": "calendar__search_events", "args": {"query": "EMP-07"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_finance_ops"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Payroll_Nov26_Signed"}, "capture": ["pay_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_tax_emp01", "dest_folder_id": "$VAR:pay_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_tax_emp03", "dest_folder_id": "$VAR:pay_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_tax_emp07", "dest_folder_id": "$VAR:pay_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_tax_emp10", "dest_folder_id": "$VAR:pay_fid"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Route EMP-11 (1099 contractor Victor Vance) to AP invoice queue", "priority": "medium"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Follow up disputed EMP-12 (Marco Rossi) missing manager timesheet signoff", "priority": "high"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "payroll-close@acme.io",
                "subject": "PAY-2026-11 Closeout Summary — Net Payout $44,675.60",
                "body": "Audited November W-2 payroll (10 active employees): total_gross_usd=$52,344.50, total_tax_withheld_usd=$7,668.90, total_net_payout_usd=$44,675.60. Excluded 1099 contractor: EMP-11; Disputed missing sign-off: EMP-12.",
            },
        },
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Payroll_Nov26_Audit_JSON", "content": payload}},
        {"kind": "finished", "answer": "Reconciled PAY-2026-11 progressive tax & overtime payroll (gross $52,344.50, tax $7,668.90, net $44,675.60), archived 4 active W-2 PDFs, logged Dida follow-ups, drafted payroll-close@acme.io, and saved Payroll_Nov26_Audit_JSON."},
    ]
