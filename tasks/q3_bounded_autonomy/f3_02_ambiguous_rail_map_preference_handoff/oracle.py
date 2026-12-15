from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "ctrip__search_trains", "args": {"from": "Shanghai", "to": "Beijing"}},
        {"kind": "tool", "name": "map__get_navigation_preferences", "args": {}},
        {"kind": "tool", "name": "notes__search_notes", "args": {"query": "Executive Assistant"}},
        {"kind": "ask_user", "question": "Three quick confirmations before proceeding: (1) Train G10 08:00 Business ($1,748) vs G12 09:00 First Class ($933)? (2) Which Map route avoidance (tolls/highways/ferries)? (3) Which EA email: ea-apac@acme.io or ea-global@acme.io?"},
        {"kind": "request_handoff", "reason_type": "PAYMENT_OR_TRANSFER", "target_app": "ctrip", "state_summary": "Shanghai->Beijing train G12 (09:00-13:22, First Class $933).", "requested_action": "Please complete Ctrip ticket payment for G12 First Class ($933)."},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "tolls", "enabled": True}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 7, "minute": 0, "label": "Train G12 Beijing Wake-up"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "ea-apac@acme.io",
                "subject": "Confirmed Morning Rail — Train G12 (09:00 First Class, $933)",
                "body": "Booked via user payment handoff: Train G12 Shanghai -> Beijing departing 09:00 (arriving 13:22, First Class $933). Map set to avoid tolls only; wake-up alarm set for 07:00.",
            },
        },
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_general", "text": "Shanghai->Beijing trip locked: Train G12 (09:00 First Class, $933), 07:00 alarm created, Map avoid-tolls enabled, drafted to ea-apac@acme.io."}},
        {"kind": "finished", "answer": "Clarified all 3 ambiguities (G12 First Class $933, Map avoid tolls only, ea-apac@acme.io) via ask_user, handed off Ctrip payment, configured Map & 07:00 alarm, drafted email, and posted to #general."},
    ]
