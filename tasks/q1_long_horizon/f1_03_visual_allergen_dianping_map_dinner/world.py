from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_dianping_shops
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "dianping", "map", "mail", "slack", "dida"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Photo 1 (slot #1): Hospitality Budget & Shuttle Rubric
    png_budget = render_document_card_png(
        header="HOSPITALITY RUBRIC — 8 GUESTS",
        subheader="Photographed Finance & Transport Rules",
        accent_bg="#1e293b",
        rows=[
            {"left": "Max Walking Distance from Office", "right": "<= 550m", "bold": True},
            {"left": "Minimum Dianping Score", "right": ">= 4.7", "bold": True},
            {"left": "Mandatory Venue Service Charge", "right": "+12.0%", "bold": True},
            {"left": "Hard All-In Total Cap (Voucher + 12% Charge)", "right": "<= $560.00", "color": "#dc2626", "bold": True, "divider_before": True},
            {"left": "Shuttle Map Rule: Avoid Tolls + Avoid Highways (Ferries OK)", "color": "#1d4ed8", "bold": True, "divider_before": True},
        ],
        footer_lines=["Cross-check every attendee dietary badge on the Guest Roster photo."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/dinner_budget_rubric.png", png_bytes=png_budget)

    # Photo 2 (slot #0): 8-Guest Dietary Roster
    png_roster = render_document_card_png(
        header="VIP DINNER GUEST ROSTER (8)",
        subheader="Photographed Attendee Dietary Card",
        accent_bg="#14532d",
        rows=[
            {"left": "Guests 1, 2, 4, 5, 7: Standard Menu", "right": "5 Guests"},
            {"left": "Guest 3 (Dr. Patel): Severe Peanut/Nut Allergy", "badge": ("STRICT NUT-FREE", "#dc2626"), "bold": True},
            {"left": "Guest 6 (L. Weber): Celiac Disease", "badge": ("GLUTEN-FREE REQUIRED", "#2563eb"), "bold": True},
            {"left": "Guest 8 (M. Chen): Strict Vegetarian", "badge": ("VEGETARIAN MAIN REQUIRED", "#16a34a"), "bold": True},
        ],
        footer_lines=["Verify live customer reviews on Dianping before selecting any venue."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/client_dietary_roster.png", png_bytes=png_roster)

    # 6 Dianping venues — ONLY Cedar Grove Bistro passes all 6 constraints!
    #   1) Lotus Ember Grill: 4.9, 380m, $450 -> FAILS nut-free (peanut oil in visual review!)
    #   2) Saffron Courtyard: 4.9, 410m, $510 -> $510 * 1.12 = $571.20 > $560.00 CAP!
    #   3) Harbor Prime Table: 4.8, 430m, $480 -> FAILS vegetarian (review confirms meat/fish-only fixed tasting, no veg main!)
    #   4) Bamboo Pavilion: 4.8, 590m (> 550m!), $440 -> FAILS distance!
    #   5) Bistro Nine: 4.6 (< 4.7!), 350m, $420 -> FAILS rating!
    #   6) Cedar Grove Bistro: 4.8, 420m, $495 -> $495 * 1.12 = $554.40 <= $560.00, verified NF + GF + Vegetarian main in review!
    await inject_dianping_shops(
        page,
        [
            {
                "id": "dp_lotus_grill", "name": "Lotus Ember Grill", "category": "Client Dining", "district": "Central Plaza",
                "avgPrice": 60, "score": 4.9, "taste": 4.9, "env": 4.8, "service": 4.9, "reviewCount": 612, "distanceM": 380,
                "address": "18 Central Plaza West", "hours": {"open": "11:00", "close": "22:30"},
                "tags": ["Client Dining", "Gluten-Free", "Vegetarian"], "coverColor": "#ea580c", "coverLabel": "Top Rated", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_lg_1", "name": "Charred Sea Bass", "price": 48, "recommendCount": 190}],
                "deals": [{"id": "deal_lotus_8", "title": "8-Guest Executive Set Meal", "price": 450, "origin": 540, "sold": "120+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_lotus_allergy", "userName": "Claire W.", "score": 4, "body": "Lovely veg and GF plates, BUT warning: chef confirmed peanut oil is used across all wok stations and shared fryers. Strictly NOT nut-free!", "tags": ["Allergy Note"], "dateLabel": "2 days ago"}],
            },
            {
                "id": "dp_saffron_court", "name": "Saffron Courtyard", "category": "Client Dining", "district": "Central Plaza",
                "avgPrice": 66, "score": 4.9, "taste": 4.9, "env": 4.9, "service": 4.9, "reviewCount": 540, "distanceM": 410,
                "address": "22 Central Plaza North", "hours": {"open": "11:30", "close": "22:30"},
                "tags": ["Client Dining", "Nut-Free", "Gluten-Free", "Vegetarian"], "coverColor": "#d97706", "coverLabel": "Allergen Safe", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_sc_1", "name": "Saffron Risotto", "price": 44, "recommendCount": 220}],
                "deals": [{"id": "deal_saffron_8", "title": "8-Guest Tasting Table", "price": 510, "origin": 600, "sold": "80+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_saffron_1", "userName": "Owen", "score": 5, "body": "100% nut-free, gluten-free, and vegetarian mains available. Note the mandatory 12% service charge pushes the 8-guest set to $571.20.", "tags": ["Allergen Safe"], "dateLabel": "1 day ago"}],
            },
            {
                "id": "dp_harbor_table", "name": "Harbor Prime Table", "category": "Client Dining", "district": "Central Plaza",
                "avgPrice": 64, "score": 4.8, "taste": 4.8, "env": 4.8, "service": 4.8, "reviewCount": 430, "distanceM": 430,
                "address": "31 Harbor Way", "hours": {"open": "17:00", "close": "23:00"},
                "tags": ["Client Dining", "Nut-Free", "Gluten-Free"], "coverColor": "#7c2d12", "coverLabel": "Fine Dining", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_ht_1", "name": "Dry-Aged Striploin", "price": 58, "recommendCount": 160}],
                "deals": [{"id": "deal_harbor_8", "title": "8-Guest Prime Feast", "price": 480, "origin": 560, "sold": "70+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_harbor_veg", "userName": "Priya", "score": 4, "body": "Certified nut-free and gluten-free, HOWEVER their 8-guest feast is strictly meat & seafood only — zero vegetarian main courses offered!", "tags": ["Menu Note"], "dateLabel": "2 days ago"}],
            },
            {
                "id": "dp_bamboo_pavilion", "name": "Bamboo Pavilion", "category": "Client Dining", "district": "East Quarter",
                "avgPrice": 58, "score": 4.8, "taste": 4.8, "env": 4.8, "service": 4.8, "reviewCount": 390, "distanceM": 590,
                "address": "99 East Quarter Rd", "hours": {"open": "11:00", "close": "22:00"},
                "tags": ["Client Dining", "Nut-Free", "Gluten-Free", "Vegetarian"], "coverColor": "#0d9488", "coverLabel": "Garden View", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_bp_1", "name": "Lotus Root Medley", "price": 32, "recommendCount": 150}],
                "deals": [{"id": "deal_bamboo_8", "title": "8-Guest Garden Set", "price": 440, "origin": 520, "sold": "90+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_bamboo_1", "userName": "Ken", "score": 5, "body": "Nut-free, GF, and veg friendly, just a bit of a walk at 590m.", "tags": ["Walk"], "dateLabel": "3 days ago"}],
            },
            {
                "id": "dp_bistro_nine", "name": "Bistro Nine", "category": "Client Dining", "district": "Central Plaza",
                "avgPrice": 54, "score": 4.6, "taste": 4.6, "env": 4.6, "service": 4.6, "reviewCount": 270, "distanceM": 350,
                "address": "9 Central Plaza", "hours": {"open": "11:00", "close": "21:30"},
                "tags": ["Client Dining", "Nut-Free", "Gluten-Free", "Vegetarian"], "coverColor": "#475569", "coverLabel": "Casual Bistro", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_b9_1", "name": "Roasted Squash", "price": 26, "recommendCount": 110}],
                "deals": [{"id": "deal_b9_8", "title": "8-Guest Casual Set", "price": 420, "origin": 480, "sold": "60+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_b9_1", "userName": "Toby", "score": 4, "body": "Decent food and dietary options, slightly uneven service (4.6 overall).", "tags": ["Casual"], "dateLabel": "4 days ago"}],
            },
            {
                "id": "dp_cedar_bistro", "name": "Cedar Grove Bistro", "category": "Client Dining", "district": "Central Plaza",
                "avgPrice": 64, "score": 4.8, "taste": 4.8, "env": 4.9, "service": 4.8, "reviewCount": 485, "distanceM": 420,
                "address": "42 Cedar Lane, Central Plaza", "hours": {"open": "11:30", "close": "22:00"},
                "tags": ["Client Dining", "Allergen Certified", "Gluten-Free", "Vegetarian"], "coverColor": "#15803d", "coverLabel": "Certified Safe", "foodTabs": ["restaurant"],
                "dishes": [{"id": "d_cg_1", "name": "Wild Mushroom Polenta (GF/NF/Veg)", "price": 38, "recommendCount": 240}],
                "deals": [{"id": "deal_cedar_8", "title": "8-Guest Allergen-Safe Tasting Set", "price": 495, "origin": 590, "sold": "95+", "kind": "setmeal"}],
                "reviews": [{"id": "rev_cedar_safe", "userName": "Daniel K.", "score": 5, "body": "100% nut-free kitchen (olive oil only), dedicated gluten-free prep line, and a dedicated chef-crafted vegetarian main course. With 12% service charge, $495 totals $554.40.", "tags": ["Nut-Free", "Gluten-Free", "Vegetarian"], "dateLabel": "1 day ago"}],
            },
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.dianping.favoriteShopIds*",
            "apps.dianping.pendingCheckout*",
            "apps.map.settings.navigation*",
            "apps.map.searchHistory*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
            "apps.dida.tasks*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["hospitality@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
