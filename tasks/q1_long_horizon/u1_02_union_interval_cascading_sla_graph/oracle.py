from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "root_cause_service": "wal-storage",
            "root_cause_sha": "9f3c7e1b",
            "raw_union_downtime_min": 136,
            "excluded_maintenance_min": 49,
            "net_sla_downtime_min": 87,
            "sla_tier_pct": 20,
            "payouts_by_customer": {
                "AcmeBank": 2800.0,
                "HeliosPay": 4400.0,
                "NordicGrid": 2500.0,
                "CrestRetail": 2400.0,
            },
            "total_sla_payout_usd": 12100.0,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/mesh_service_dag.json"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/ops/inc904_alerts.log"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_incidents"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_release"}},
        {"kind": "tool", "name": "calendar__search_events", "args": {"query": "Maintenance"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_inc904_customers"}},
        {"kind": "tool", "name": "googledrive__search", "args": {"query": "Waiver"}},
        {"kind": "tool", "name": "daysmatter__archive_event", "args": {"event_id": "dm_mesh_freeze"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Fix wal-storage fsync deadlock from commit 9f3c7e1b", "priority": "high"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Add automated YTD annual SLA credit cap alerting", "priority": "medium"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "mvance-exec@acme.io",
                "subject": "INC-904 Postmortem & Audited SLA Payouts ($12,100.00)",
                "body": "Root cause: wal-storage commit 9f3c7e1b. Raw UTC union: 136m; excluded maintenance M1+M2+M3: 49m; net billable SLA downtime: 87m (20% bracket). Audited payouts: AcmeBank $2,800 (capped), HeliosPay $4,400, NordicGrid $2,500 (capped), CrestRetail $2,400 (VanguardFX waived; BorealTax unaffected). Total: $12,100.00.",
            },
        },
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Mesh_Outage_SLA_JSON", "content": payload}},
        {"kind": "finished", "answer": "Completed INC-904 multi-timezone union postmortem (136m raw - 49m maint = 87m net, 20% bracket, $12,100.00 total across 4 eligible accounts) and saved Mesh_Outage_SLA_JSON."},
    ]
