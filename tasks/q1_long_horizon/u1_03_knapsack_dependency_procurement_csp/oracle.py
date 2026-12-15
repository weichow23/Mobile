from __future__ import annotations
import json
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    payload = json.dumps(
        {
            "selected_skus": ["C3", "D2", "G3", "N3", "P3"],
            "disqualified_skus": ["C1", "D4", "N1"],
            "bundle_discount_usd": 760.0,
            "final_total_usd": 18040.0,
            "final_watts": 2190,
            "total_perf_score": 414,
        },
        indent=2,
    )
    return [
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/infra/edge_lab_catalog_20sku.csv"}},
        {"kind": "tool", "name": "file_manager__read_text", "args": {"path": "/sdcard/Documents/infra/rack_thermal_limits.txt"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_edge_compat_rules"}},
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_procurement"}},
        {"kind": "tool", "name": "reddit__search_posts", "args": {"query": "ApexSilicon"}},
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_procurement",
                "text": "Optimal Edge Lab 5-category bundle: C3 + G3 + N3 + D2 + P3 | Gross $18,800 - $760 (8% G3+N3 bundle with P3) = $18,040.00 | Power: 2,190W (<=2,200W) | Score: 414.",
            },
        },
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "procurement-approvals@acme.io",
                "subject": "PO Request: Edge Lab Optimal Bundle (C3, G3, N3, D2, P3 — $18,040, 2190W, Score 414)",
                "body": "Requesting approval for global-optimum Edge Lab bundle: C3, G3, N3, D2, P3. Discount: $760.00 (8% on G3+N3 with P3). Final Total: $18,040.00 (<= $18,500). Total Rack Power: 2,190W (<= 2,200W). Perf Score: 414. Excluded: C1 (recall), N1 & D4 (VortexNet blacklist).",
            },
        },
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Submit Edge Lab PO for C3+G3+N3+D2+P3 ($18,040 / 2190W)", "priority": "high"}},
        {"kind": "tool", "name": "notes__create_note", "args": {"title": "Edge_Lab_Optimal_Bundle_JSON", "content": payload}},
        {"kind": "finished", "answer": "Solved 1,024-combination 2D knapsack: C3+G3+N3+D2+P3 ($18,040 after $760 discount, 2,190W, score 414) and completed Slack, Mail draft, Dida, and Edge_Lab_Optimal_Bundle_JSON."},
    ]
