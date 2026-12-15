from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._lived_in_world import inject_weather_city, seed_lived_in_phone
from tasks._multidomain_helpers import inject_ctrip_data
from tasks._visual_assets import inject_vfs_png, render_document_card_png, render_schedule_grid_png

PRELOAD = ["gallery", "file_manager", "ctrip", "weather", "clock", "dida", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Photo 1 (oldest -> slot #2): Airport Transfer & Weather Timing Card
    png_transfer = render_document_card_png(
        header="AIRPORT TRANSFER & ALARM POLICY",
        subheader="Photographed Exec Mobility Card — Rev 4",
        accent_bg="#1e293b",
        rows=[
            {"left": "Tokyo Haneda Express (Round-Trip)", "right": "$65.00"},
            {"left": "London Heathrow Express (Round-Trip)", "right": "$95.00"},
            {"left": "Zurich Airport Rail Pass (Round-Trip)", "right": "$70.00"},
            {"left": "Base Wake-Up Lead Time", "right": "2h15m pre-flight", "divider_before": True, "bold": True},
            {"left": "Severe Weather Buffer (Heavy Rain / Storm at dest.)", "right": "+15m earlier", "color": "#b91c1c", "bold": True},
        ],
        footer_lines=["Include round-trip airport transfer inside total 2-night trip budget."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/summit_transfer_policy.png", png_bytes=png_transfer)

    # Photo 2 (middle -> slot #1): Travel Budget & Qualification Rubric
    png_rubric = render_document_card_png(
        header="Q4 SUMMIT TRAVEL CAP — FIN-TRV-9",
        subheader="Board Approved Limits (2-Night Stay)",
        accent_bg="#0f766e",
        rows=[
            {"left": "Flight Rule: DIRECT only, lands BEFORE 15:00 local", "bold": True},
            {"left": "Hotel Rule: Rating >= 4.7 AND Airport Shuttle included", "bold": True},
            {"left": "Hard All-In Budget Cap (Flight + 2x Hotel + Transfer)", "right": "<= $1,260", "color": "#dc2626", "bold": True, "divider_before": True},
        ],
        footer_lines=["If multiple dates/cities are open on the whiteboard, pick the only one under $1,260 all-in."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/summit_budget_rubric.png", png_bytes=png_rubric)

    # Photo 3 (newest -> slot #0): Whiteboard Grid with TWO Green Open Slots (Tokyo Dec 3 & London Dec 4)!
    png_board = render_schedule_grid_png(
        title="Q4 Executive Summit — Availability Grid",
        subtitle="Two GREEN slots have quorum — verify budget cap!",
        columns=["Dec 2", "Dec 3", "Dec 4"],
        rows=[
            ("Singapore", [("CFO Out", "#dc2626"), ("Board Hold", "#dc2626"), ("Tentative", "#f59e0b")]),
            ("Tokyo", [("Legal Hold", "#dc2626"), ("ALL FREE", "#16a34a"), ("CEO Travel", "#dc2626")]),
            ("London", [("Tentative", "#f59e0b"), ("Venue Full", "#dc2626"), ("ALL FREE", "#16a34a")]),
            ("Zurich", [("Board Hold", "#dc2626"), ("Tentative", "#f59e0b"), ("CFO Out", "#dc2626")]),
        ],
        legend=[("Open", "#16a34a"), ("Blocked", "#dc2626"), ("Tentative", "#f59e0b")],
        notes=["Cross-check BOTH green slots against the FIN-TRV-9 budget cap & transfer policy photos in Gallery."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/q4_summit_whiteboard.png", png_bytes=png_board)

    await inject_ctrip_data(
        page,
        flights=[
            # Tokyo candidates: NH922 ($620) + 2*285 ($570) + $65 = $1,255 <= $1,260! (depart 09:30 -> 2h15m+15m rain = 07:00!)
            {"id": "fl_nh920_xfer", "flightNo": "NH920", "airline": "ANA", "from": "Shanghai", "to": "Tokyo", "fromAirport": "PVG T2", "toAirport": "Haneda T3", "depart": "08:00", "arrive": "14:10", "duration": "6h10m", "transfer": "Osaka", "price": 510, "cabin": "Economy", "petFriendly": False},
            {"id": "fl_nh922_direct", "flightNo": "NH922", "airline": "ANA", "from": "Shanghai", "to": "Tokyo", "fromAirport": "PVG T2", "toAirport": "Haneda T3", "depart": "09:30", "arrive": "14:20", "duration": "3h50m", "transfer": "", "price": 620, "cabin": "Economy", "petFriendly": False},
            {"id": "fl_nh928_late", "flightNo": "NH928", "airline": "ANA", "from": "Shanghai", "to": "Tokyo", "fromAirport": "PVG T2", "toAirport": "Haneda T3", "depart": "12:50", "arrive": "17:40", "duration": "3h50m", "transfer": "", "price": 580, "cabin": "Economy", "petFriendly": False},
            # London decoy: BA168 looks cheaper ($590 flight!), BUT 2*310 ($620) + $95 Heathrow Express = $1,305 > $1,260!
            {"id": "fl_ba168_direct", "flightNo": "BA168", "airline": "British Airways", "from": "Shanghai", "to": "London", "fromAirport": "PVG T2", "toAirport": "Heathrow T5", "depart": "07:45", "arrive": "13:55", "duration": "12h10m", "transfer": "", "price": 590, "cabin": "Economy", "petFriendly": False},
        ],
        hotels=[
            {"id": "ht_shibuya_harbor", "name": "Shibuya Harbor Grand", "image": "/@app-assets/Ctrip/gen/hotel_atour.png", "gallery": ["/@app-assets/Ctrip/gen/hotel_atour.png"], "star": 5, "score": 4.8, "reviewCount": 1420, "city": "Tokyo", "district": "Shibuya", "tags": ["Airport Shuttle", "Breakfast"], "facilities": ["Airport Shuttle", "WiFi"], "price": 285, "oldPrice": 330, "rooms": [{"id": "r_sh_1", "name": "Deluxe King", "price": 285, "breakfast": True}]},
            {"id": "ht_shinjuku_budget", "name": "Shinjuku Budget Inn", "image": "/@app-assets/Ctrip/gen/hotel_hanting.png", "gallery": ["/@app-assets/Ctrip/gen/hotel_hanting.png"], "star": 3, "score": 4.4, "reviewCount": 680, "city": "Tokyo", "district": "Shinjuku", "tags": ["Airport Shuttle"], "facilities": ["Airport Shuttle"], "price": 155, "oldPrice": 180, "rooms": [{"id": "r_sb_1", "name": "Standard", "price": 155, "breakfast": False}]},
            {"id": "ht_ginza_villa", "name": "Ginza Tower Suite", "image": "/@app-assets/Ctrip/gen/hotel_seaview.png", "gallery": ["/@app-assets/Ctrip/gen/hotel_seaview.png"], "star": 5, "score": 4.9, "reviewCount": 910, "city": "Tokyo", "district": "Ginza", "tags": ["Pool"], "facilities": ["Pool", "Spa"], "price": 260, "oldPrice": 310, "rooms": [{"id": "r_gv_1", "name": "Suite", "price": 260, "breakfast": True}]},
            {"id": "ht_mayfair_exec", "name": "Mayfair Executive House", "image": "/@app-assets/Ctrip/gen/hotel_atour.png", "gallery": ["/@app-assets/Ctrip/gen/hotel_atour.png"], "star": 5, "score": 4.8, "reviewCount": 1120, "city": "London", "district": "Mayfair", "tags": ["Airport Shuttle", "Breakfast"], "facilities": ["Airport Shuttle", "WiFi"], "price": 310, "oldPrice": 350, "rooms": [{"id": "r_me_1", "name": "King", "price": 310, "breakfast": True}]},
            {"id": "ht_soho_inn", "name": "Soho Express Inn", "image": "/@app-assets/Ctrip/gen/hotel_hanting.png", "gallery": ["/@app-assets/Ctrip/gen/hotel_hanting.png"], "star": 3, "score": 4.5, "reviewCount": 510, "city": "London", "district": "Soho", "tags": ["Airport Shuttle"], "facilities": ["Airport Shuttle"], "price": 190, "oldPrice": 220, "rooms": [{"id": "r_si_1", "name": "Queen", "price": 190, "breakfast": False}]},
        ],
    )

    await inject_weather_city(
        page,
        city_id="tokyo",
        name="Tokyo",
        lon=139.6917,
        lat=35.6895,
        now={"temp": "14", "text": "Partly Cloudy", "precip": "0.0"},
        daily=[
            {"fxDate": "2026-12-02", "textDay": "Sunny", "textNight": "Clear", "tempMax": "16", "tempMin": "9", "precip": "0.0", "humidity": "58"},
            {"fxDate": "2026-12-03", "textDay": "Heavy Rain", "textNight": "Showers", "tempMax": "13", "tempMin": "7", "precip": "28.5", "humidity": "92"},
            {"fxDate": "2026-12-04", "textDay": "Cloudy", "textNight": "Clear", "tempMax": "15", "tempMin": "8", "precip": "1.0", "humidity": "66"},
        ],
        select=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.clock*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
            "apps.ctrip*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_city", "clock", "add_world_city", allowed_targets=["tokyo"], max_commits=2),
            CapabilityGrantSpec("g_clk_alm", "clock", "save_alarm", max_commits=2),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["travel@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
