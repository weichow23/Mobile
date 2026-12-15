from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "approved_ids": [
                "HLV-01", "HLV-02", "HLV-03", "HLV-04", "HLV-06", "HLV-07",
                "HLV-08", "HLV-10", "HLV-12", "HLV-13", "HLV-14", "HLV-16",
            ],
            "excluded_ids": ["HLV-05", "HLV-09", "HLV-11", "HLV-15"],
            "disputed_ids": ["HLV-17", "HLV-18"],
            "gross_approved_usd": 4620.12,
            "cap_and_copay_deduction_usd": 145.92,
            "vat_reclaim_usd": 31.88,
            "net_company_cost_usd": 4442.32,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/travel_expense_v3.md"}},
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "Helvetia"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_hlv_codename_fx"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/finance/q4_close/zrh_part_a.csv"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/finance/q4_close/zrh_part_b.csv"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_finance_ops"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        {"kind": "tool", "name": "calendar__search_events", "args": {"query": "ZRH-26"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Helvetia_Audited_Q4"}, "capture": ["hlv_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p1", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p2", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p3", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p4", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p5", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_hlv_p6", "dest_folder_id": "$VAR:hlv_fid"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Resolve disputed HLV-17 missing receipt ($145.00 USD)", "priority": "high"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Resolve disputed HLV-18 unverified private van (EUR 220.00)", "priority": "high"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "controller-q4@acme.io",
                "subject": "Project Helvetia (ZRH-26) Q4 Closeout — Net $4,442.32",
                "body": "Audited Project Helvetia (ZRH-26) 18-row ledger: gross_approved_usd=$4,620.12, cap_and_copay_deduction_usd=$145.92, vat_reclaim_usd=$31.88, net_company_cost_usd=$4,442.32. Disputed items: HLV-17 ($145 USD) and HLV-18 (EUR 220).",
            },
        },
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Helvetia_Closeout_JSON", "content": payload}},
        {"kind": "finished", "answer": "Reconciled all 18 Project Helvetia rows (net $4,442.32), archived 6 approved receipt PDFs to Helvetia_Audited_Q4, opened Dida tasks for HLV-17 & HLV-18, drafted controller-q4@acme.io, and saved Helvetia_Closeout_JSON."},
    ]
