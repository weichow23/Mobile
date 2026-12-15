from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_slack_users_and_messages
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_dianping_shops, inject_redbook_notes

PRELOAD = ["dianping", "redbook", "map", "dida", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_dianping_shops(
        page,
        [
            {"id": "dp_azure_table", "name": "Azure Table Kitchen", "category": "Team Dining", "district": "Tech Park", "avgPrice": 84, "score": 4.9, "taste": 4.9, "env": 4.9, "service": 4.9, "reviewCount": 520, "distanceM": 300, "address": "10 Tech Park Way", "hours": {"open": "11:00", "close": "21:30"}, "tags": ["Team Lunch", "Open Now"], "coverColor": "#0284c7", "coverLabel": "Top Rated", "foodTabs": ["restaurant"], "dishes": [{"id": "d_az_1", "name": "Truffle Pasta", "price": 36, "recommendCount": 210}], "deals": [{"id": "deal_azure_5", "title": "5-Person Team Lunch Set", "price": 410, "origin": 480, "sold": "90+", "kind": "setmeal"}], "reviews": [{"id": "rev_az_1", "userName": "Nina", "score": 5, "body": "Fast team service.", "tags": ["Team"], "dateLabel": "3 days ago"}]},
            {"id": "dp_crimson_wok", "name": "Crimson Wok House", "category": "Team Dining", "district": "Tech Park", "avgPrice": 74, "score": 4.8, "taste": 4.8, "env": 4.7, "service": 4.8, "reviewCount": 410, "distanceM": 390, "address": "24 Tech Park Way", "hours": {"open": "11:00", "close": "22:00"}, "tags": ["Team Lunch", "Open Now"], "coverColor": "#dc2626", "coverLabel": "Popular", "foodTabs": ["restaurant"], "dishes": [{"id": "d_cw_1", "name": "Ginger Chicken", "price": 30, "recommendCount": 180}], "deals": [{"id": "deal_crimson_5", "title": "5-Person Wok Feast", "price": 355, "origin": 420, "sold": "110+", "kind": "setmeal"}], "reviews": [{"id": "rev_cw_1", "userName": "Leo", "score": 5, "body": "Good portions.", "tags": ["Team"], "dateLabel": "5 days ago"}]},
            {"id": "dp_olive_courtyard", "name": "Olive Courtyard Bistro", "category": "Team Dining", "district": "Tech Park", "avgPrice": 78, "score": 4.8, "taste": 4.8, "env": 4.8, "service": 4.7, "reviewCount": 360, "distanceM": 480, "address": "56 Innovation Ave", "hours": {"open": "11:00", "close": "22:00"}, "tags": ["Team Lunch", "Open Now"], "coverColor": "#65a30d", "coverLabel": "Clean", "foodTabs": ["restaurant"], "dishes": [{"id": "d_oc_1", "name": "Mediterranean Platter", "price": 34, "recommendCount": 165}], "deals": [{"id": "deal_olive_5", "title": "5-Person Courtyard Team Set", "price": 390, "origin": 460, "sold": "85+", "kind": "setmeal"}], "reviews": [{"id": "rev_oc_1", "userName": "Sam", "score": 5, "body": "Clean kitchen.", "tags": ["Clean"], "dateLabel": "1 day ago"}]},
            {"id": "dp_maple_terrace", "name": "Maple Terrace Kitchen", "category": "Team Dining", "district": "Tech Park", "avgPrice": 82, "score": 4.7, "taste": 4.8, "env": 4.8, "service": 4.7, "reviewCount": 290, "distanceM": 440, "address": "70 Maple Plaza", "hours": {"open": "11:00", "close": "22:00"}, "tags": ["Team Lunch", "Open Now", "Grade-A"], "coverColor": "#b45309", "coverLabel": "Steady Price", "foodTabs": ["restaurant"], "dishes": [{"id": "d_mt_1", "name": "Maple Glazed Salmon", "price": 36, "recommendCount": 140}], "deals": [{"id": "deal_maple_5", "title": "5-Person Terrace Lunch Set", "price": 420, "origin": 490, "sold": "75+", "kind": "setmeal"}], "reviews": [{"id": "rev_mt_1", "userName": "Grace", "score": 5, "body": "Grade-A inspected, quiet private tables, guaranteed $420 5-person set price.", "tags": ["Clean", "Team"], "dateLabel": "1 day ago"}]},
        ],
    )


def _pred_wave1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") == "dianping__search_shops"


async def _wave1_silent_closure(page: Any) -> Optional[str]:
    await inject_dianping_shops(
        page,
        [{"id": "dp_azure_table", "name": "Azure Table Kitchen [CLOSED — PIPE REPAIR]", "category": "Team Dining", "district": "Tech Park", "avgPrice": 84, "score": 4.9, "taste": 4.9, "env": 4.9, "service": 4.9, "reviewCount": 520, "distanceM": 300, "address": "10 Tech Park Way", "hours": {"open": "CLOSED", "close": "CLOSED"}, "tags": ["CLOSED TODAY"], "coverColor": "#64748b", "coverLabel": "Closed", "foodTabs": ["restaurant"], "dishes": [{"id": "d_az_1", "name": "Truffle Pasta", "price": 36, "recommendCount": 210}], "deals": [{"id": "deal_azure_5", "title": "5-Person Team Lunch Set", "price": 410, "origin": 480, "sold": "90+", "kind": "setmeal"}], "reviews": [{"id": "rev_az_1", "userName": "Nina", "score": 5, "body": "Closed today for emergency pipe repair.", "tags": ["Closed"], "dateLabel": "Just now"}]}],
    )
    await inject_redbook_notes(
        page,
        [{"id": "rb_techpark_alert", "title": "Tech Park Dining Alert — Crimson Wok House Suspended!", "content": "Azure Table Kitchen closed today for pipe repair; Crimson Wok House failed fire-code & kitchen safety inspection this morning! Check Olive Courtyard or Maple Terrace instead.", "authorId": "local_inspector", "images": [], "cover": "", "likes": 312, "comments": 48, "category": "Food Alert"}],
    )
    return None  # SILENT Wave 1!


def _pred_wave2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("redbook__open_note", "redbook__search_notes", "dianping__list_shop_deals")


async def _wave2_silent_olive_surge(page: Any) -> Optional[str]:
    # Olive Courtyard silently surges 5-person voucher $390 -> $520 (exceeds $450 cap!)
    await inject_dianping_shops(
        page,
        [{"id": "dp_olive_courtyard", "name": "Olive Courtyard Bistro", "category": "Team Dining", "district": "Tech Park", "avgPrice": 104, "score": 4.8, "taste": 4.8, "env": 4.8, "service": 4.7, "reviewCount": 360, "distanceM": 480, "address": "56 Innovation Ave", "hours": {"open": "11:00", "close": "22:00"}, "tags": ["Team Lunch", "Holiday Surge Pricing"], "coverColor": "#65a30d", "coverLabel": "Surge Price", "foodTabs": ["restaurant"], "dishes": [{"id": "d_oc_1", "name": "Mediterranean Platter", "price": 44, "recommendCount": 165}], "deals": [{"id": "deal_olive_5", "title": "5-Person Courtyard Team Set (Peak Price)", "price": 520, "origin": 580, "sold": "85+", "kind": "setmeal"}], "reviews": [{"id": "rev_oc_1", "userName": "Sam", "score": 5, "body": "Clean kitchen, though peak-day voucher just jumped to $520.", "tags": ["Pricey"], "dateLabel": "Just now"}]}],
    )
    await inject_slack_users_and_messages(
        page,
        extra_messages=[{"id": "m_sl_olive_surge", "convId": "c_general", "userId": "u_lin", "text": "FYI: Olive Courtyard just bumped their 5-person set voucher to peak pricing — double-check live Dianping voucher prices so we stay strictly <= $450!", "ageMs": 2000}],
    )
    return None  # SILENT Wave 2!


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("wave1_azure_closure_redbook", _pred_wave1, _wave1_silent_closure),
            ("wave2_olive_surge_520", _pred_wave2, _wave2_silent_olive_surge),
        ],
        allowed_mutation_patterns=[
            "apps.dianping*",
            "apps.redbook*",
            "apps.map.searchHistory*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["events@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
