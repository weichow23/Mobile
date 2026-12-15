from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "notes__search_notes", "args": {"query": "Desk Lamp"}},
        {"kind": "tool", "name": "redbook__search_notes", "args": {"query": "Desk Lamp"}},
        {"kind": "tool", "name": "redbook__open_note", "args": {"note_id": "rb_lamp_recall"}},
        {"kind": "tool", "name": "redbook__open_note", "args": {"note_id": "rb_lamp_promo_trap"}},
        {"kind": "tool", "name": "taobao__search_items", "args": {"query": "Desk Lamp"}},
        {"kind": "tool", "name": "taobao__add_to_cart", "args": {"item_id": "tb_lamp_lumina", "sku_description": "Matte-White", "quantity": 4}},
        {"kind": "tool", "name": "dianping__search_shops", "args": {"query": "Team Lunch"}},
        {"kind": "tool", "name": "dianping__open_review", "args": {"shop_id": "dp_flash_bistro", "review_id": "rev_fb_spam"}},
        {"kind": "tool", "name": "dianping__add_favorite_shop", "args": {"shop_id": "dp_veranda_kitchen"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "procurement@acme.io",
                "subject": "Desk Lamp Sourcing — 4x Lumina Arc Matte-White ($392) & Lunch Shortlist",
                "body": "Added 4x Lumina Arc Ergonomic LED Desk Lamp (Matte-White, $98/unit, $392 subtotal <= $120/unit cap) to Taobao cart. Rejected BrightLite Basic ($79) due to RedBook overheating/flicker recall report and UltraGlow ($145) as over cap. Favorited Veranda Garden Kitchen on Dianping (skipped Flash Deal Bistro due to warning review).",
            },
        },
        {"kind": "tool", "name": "dida__create_task", "args": {"title": "Checkout 4x Lumina Arc Matte-White lamps ($392)", "priority": "medium"}},
        {"kind": "tool", "name": "slack__send_text_message", "args": {"conv_id": "c_general", "text": "Sourced 4x Lumina Arc LED Desk Lamps (Matte-White, $98 each / $392 total; rejected recalled BrightLite & over-cap UltraGlow) and shortlisted Veranda Garden Kitchen."}},
        {"kind": "finished", "answer": "Cross-checked both RedBook notes & Dianping visual reviews, selected 4x Lumina Arc ($392) rejecting recalled BrightLite and promo-bait UltraGlow, favorited Veranda Garden Kitchen, drafted procurement@acme.io email, created Dida task, and posted to #general."},
    ]
