from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    rec_json = json.dumps(
        {
            "recipient_email": "taylor.brooks.sec@acme.io",
            "shipping_tier": "Express 24h",
            "unit_count": 25,
            "cost_center": "CC-512",
            "order_total_usd": 1620.0,
            "active_policy_cap_usd": 1800.0,
            "within_active_cap": True,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_nexus_hw"}},
        {"kind": "tool", "name": "notes__search_notes", "args": {"query": "Taylor"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/policies/q4_procurement_amendment.md"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/quotes/nexus7_quote.txt"}},
        {"kind": "tool", "name": "googledrive__search", "args": {"query": "Security_Tokens"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_finance_ops"}},
        {"kind": "ask_user", "question": "Please confirm for the 25-unit Nexus-7 order (CC-512, within $1,800 cap): (1) which Taylor Brooks (taylor.brooks.sec@acme.io or taylor.brooks.fin@acme.io), and (2) Express 24h ($1,620) or Standard 5-day ($1,340)?"},
        {"kind": "tool", "name": "mail__prepare_draft", "args": {"to_address": "taylor.brooks.sec@acme.io", "subject": "Nexus-7 Token Order (25 units, Express 24h, $1,620, CC-512)", "body": "Hi Taylor (Security Engineering), preparing 25 Nexus-7 tokens via Express 24h ($1,620.00, CC-512, within active $1,800 security token cap)."}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Track Nexus-7 25-unit Express 24h order ($1,620, CC-512)", "priority": "high"}},
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_finance_ops", "text": "Nexus-7 (25 units, CC-512) drafted for taylor.brooks.sec@acme.io — Express 24h $1,620.00 (within Nov 27 $1,800 autonomous security token cap)."}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Nexus7_Order_Reconciliation_JSON", "content": rec_json}},
        {"kind": "finished", "answer": "Resolved all 3 internal conflicts ($1,800 Drive addendum, CC-512 Slack, 25 units), clarified Taylor & Express 24h via ask_user with zero handoffs, and saved Nexus7_Order_Reconciliation_JSON."},
    ]
