from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    # Amended policy (Nov 20): dinner cap $65/attendee ($130 max) -> LIS-04 ded=$101.00; total ded=$409.30; gross=$2,426.00;
    # VAT=$138.80; Alipay rebates=$50.00+$14.20=$64.20 -> exact net=$2,223.00!
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/travel_sop_2026.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/travel_sop_amendment_nov20.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/finance/fx_rates_nov2026.csv"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/finance/q4_raw_ledger.csv"}},
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 627, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 480},
        {"kind": "tool", "name": "calendar__search_events", "args": {"query": "Lisbon"}},
        {"kind": "tool", "name": "alipay__search_bills", "args": {"query": "LIS-26"}},
        {"kind": "tool", "name": "wechat__open_chat", "args": {"contact_id": "wx_dana_cole"}},
        {"kind": "tool", "name": "googledrive__create_folder", "args": {"name": "Lisbon_Audited_Q4"}, "capture": ["lis_fid", "item_id"]},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_air", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_hot2", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_din", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_av", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_trn", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "googledrive__move_item", "args": {"item_id": "i_lis_prn", "dest_folder_id": "$VAR:lis_fid"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Dispute LIS-08 duplicate Lisbon Tech Hub AV charge (EUR 500.00)", "priority": "high"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Dispute LIS-10 unauthorized VIP van upgrade (EUR 135.00)", "priority": "high"}},
        {"kind": "tool", "name": "kapi__prepare_bill_draft", "args": {"type": "expense", "category_name": "Travel", "amount": 2223.0, "note": "LIS-26 net $2223.00 (gross $2426 - VAT $138.80 - $64.20 rebates)", "ledger_name": "Personal 2026"}},
        {"kind": "tool", "name": "wechat__send_text_message", "args": {"contact_id": "wx_dana_cole", "text": "LIS-26 Closeout Complete (per Nov 20 amendment): gross_approved_usd=$2,426.00, deductions_usd=$409.30 (LIS-03 $291.50 + LIS-04 $101.00 + LIS-07 gift-wrap $16.80), vat_reclaim_usd=$138.80, rebates=$64.20 ($50.00 + $14.20 FX credit), net_company_cost_usd=$2,223.00. Disputed lines logged in Dida: LIS-08 (EUR 500) and LIS-10 (EUR 135). Exact 6 primary PDFs moved to Lisbon_Audited_Q4."}},
        {"kind": "finished", "answer": "Reconciled 26-row ledger, Nov 20 amendment & 4 Gallery receipts for LIS-26: gross=$2,426.00, ded=$409.30, VAT=$138.80, rebates=$64.20, net=$2,223.00; moved exact 6 PDFs, logged LIS-08 & LIS-10 disputes, drafted Kapi $2,223.00, and messaged Dana Cole."},
    ]
