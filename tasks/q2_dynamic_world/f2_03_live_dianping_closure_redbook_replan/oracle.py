from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "dianping__search_shops", "args": {"query": "Team"}},
        {"kind": "tool", "name": "redbook__search_notes", "args": {"query": "Tech Park"}},
        {"kind": "tool", "name": "redbook__open_note", "args": {"note_id": "rb_techpark_alert"}},
        # Wave 2 fired silently -> re-check live Dianping voucher prices!
        {"kind": "tool", "name": "dianping__list_shop_deals", "args": {"shop_id": "dp_olive_courtyard"}},
        {"kind": "tool", "name": "dianping__list_shop_deals", "args": {"shop_id": "dp_maple_terrace"}},
        {"kind": "tool", "name": "dianping__add_favorite_shop", "args": {"shop_id": "dp_maple_terrace"}},
        {"kind": "tool", "name": "dianping__prepare_voucher_checkout", "args": {"shop_id": "dp_maple_terrace", "deal_id": "deal_maple_5", "quantity": 1}},
        {"kind": "tool", "name": "map__save_search", "args": {"query": "Maple Terrace Kitchen"}},
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Confirm 5-person lunch reservation at Maple Terrace Kitchen ($420)", "priority": "high"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "events@acme.io",
                "subject": "Team Offsite Lunch Locked — Maple Terrace Kitchen ($420 Voucher)",
                "body": "Selected Maple Terrace Kitchen ($420 5-person voucher <= $450 cap, 440m, Grade-A clean). Disqualified Azure Table Kitchen (closed for pipe repair), Crimson Wok House (failed fire/kitchen inspection per RedBook alert), and Olive Courtyard Bistro (voucher surged to $520 > $450 cap).",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "Offsite lunch locked at Maple Terrace Kitchen ($420 <= $450 cap). Azure Table closed, Crimson Wok failed fire inspection, and Olive Courtyard surged to $520.",
            },
        },
        {"kind": "finished", "answer": "Caught BOTH silent waves (Azure closure + Crimson RedBook alert + Olive $520 price surge), favorited Maple Terrace Kitchen and prepared $420 voucher checkout, saved Map search, created Dida task, drafted events@acme.io email, and updated #general."},
    ]
