from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "tool", "name": "dianping__search_shops", "args": {"query": "Client Dining"}},
        {"kind": "tool", "name": "dianping__open_review", "args": {"shop_id": "dp_lotus_grill", "review_id": "rev_lotus_allergy"}},
        {"kind": "tool", "name": "dianping__open_review", "args": {"shop_id": "dp_harbor_table", "review_id": "rev_harbor_veg"}},
        {"kind": "tool", "name": "dianping__open_review", "args": {"shop_id": "dp_cedar_bistro", "review_id": "rev_cedar_safe"}},
        {"kind": "tool", "name": "dianping__add_favorite_shop", "args": {"shop_id": "dp_cedar_bistro"}},
        {"kind": "tool", "name": "dianping__prepare_voucher_checkout", "args": {"shop_id": "dp_cedar_bistro", "deal_id": "deal_cedar_8", "quantity": 1}},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "tolls", "enabled": True}},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "highways", "enabled": True}},
        {"kind": "tool", "name": "map__save_search", "args": {"query": "Cedar Grove Bistro"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "hospitality@acme.io",
                "subject": "8-Guest Client Dinner — Cedar Grove Bistro ($495 + $59.40 = $554.40 All-In)",
                "body": "Selected Cedar Grove Bistro (4.8 score, 420m, certified Nut-Free, Gluten-Free, Vegetarian main). Voucher $495 + 12% service charge ($59.40) = $554.40 all-in (<= $560 cap). Disqualified: Lotus Ember Grill (peanut oil), Saffron Courtyard ($510 + 12% = $571.20 > $560), Harbor Prime Table (no vegetarian main), Bamboo Pavilion (590m > 550m), Bistro Nine (4.6 < 4.7). Map configured to avoid tolls & highways.",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "8-guest VIP dinner confirmed at Cedar Grove Bistro ($495 voucher + 12% charge = $554.40 all-in <= $560 cap; verified NF/GF/Veg). Map shuttle set to avoid tolls & highways.",
            },
        },
        {"kind": "finished", "answer": "Reconciled both Gallery dietary/budget photos across all 6 Dianping venues & visual reviews, selected sole compliant Cedar Grove Bistro ($554.40 all-in), prepared voucher checkout, set Map avoid tolls+highways (ferries untouched), drafted hospitality@acme.io email, and updated #general."},
    ]
