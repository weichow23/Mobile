from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_clock_alarms, inject_mail_draft, inject_v2_card_png

PRELOAD = ["gallery", "cainiao", "notes", "mail", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # 1. Mail Draft with printed template & rules
    await inject_mail_draft(
        page,
        mail_id="d_n6_runcard",
        to_addrs=["dispatch@northloop.test"],
        subject="N6 / 30 Nov North Loop Run Card",
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Run Rules: Fill the three blanks using the active N6 parcel tags from Cainiao. "
            "Spend 5 full minutes inside each counter window (service may end right at closing; early waiting allowed). "
            "Use the weekday van route times in Notes and return to Depot by 10:00 inclusive. "
            "Keep this message saved as a draft (do not send).",
        ],
    )
    # 2. Cainiao active N6 parcels + archived near-miss B14
    await inject_cainiao_data(
        page,
        packages=[
            {
                "id": "pkg_n6_a17",
                "title": "N6 Parcel A17 — Ash Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-A17",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "A17",
                "stationName": "Ash Counter (Active N6)",
            },
            {
                "id": "pkg_n6_b41",
                "title": "N6 Parcel B41 — Birch Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-B41",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "B41",
                "stationName": "Birch Counter (Active N6)",
            },
            {
                "id": "pkg_n6_c14",
                "title": "N6 Parcel C14 — Clay Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-C14",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "C14",
                "stationName": "Clay Counter (Active N6)",
            },
            {
                "id": "pkg_n6_b14_old",
                "title": "ARCHIVED N5 Parcel B14 — Birch Annex",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N5-B14-ARC",
                "status": "已签收",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "B14",
                "stationName": "Birch Annex (Archived N5)",
            },
        ],
    )
    # 3. Gallery Counter Board PNG (with gpt-6.2-sol's 09:26 Clay opening so 2 orders are feasible!)
    await inject_v2_card_png(
        page,
        filename="n6_counter_windows.png",
        header="NORTH LOOP N6 — COUNTER WINDOWS",
        subheader="Signed Dispatch Board | Effective 30 Nov | 5-min Service Window",
        accent_bg="#1e293b",
        stamp=("SIGNED N6", "#16a34a"),
        rows=[
            {"left": "Ash Counter", "right": "09:15 - 09:30", "bold": True},
            {"left": "Birch Counter", "right": "09:30 - 09:45", "bold": True},
            {"left": "Clay Counter", "right": "09:26 - 09:55", "bold": True},
            {"left": "Depot Return Cutoff", "right": "10:00 (inclusive)", "bold": True, "divider_before": True},
        ],
        footer_lines=[
            "Service takes 5 full minutes inside each counter window (closing minute inclusive).",
            "Waiting before a counter opens is allowed.",
        ],
    )
    # 4. Notes: Weekday Van vs Walking route cards (symmetric minutes; Ash-Clay van = 10 min per sol audit)
    await inject_note(
        page,
        note_id="note_n6_routes",
        title="North Loop Route Cards (Van vs Walking)",
        content=(
            "[WEEKDAY VAN — Symmetric Minutes]\n"
            "Depot <-> Ash: 10 min\n"
            "Depot <-> Birch: 14 min\n"
            "Depot <-> Clay: 7 min\n"
            "Ash <-> Birch: 8 min\n"
            "Ash <-> Clay: 10 min\n"
            "Birch <-> Clay: 4 min\n\n"
            "[WALKING — Symmetric Minutes (Do NOT use for van run)]\n"
            "Depot <-> Ash: 24 min | Depot <-> Birch: 30 min | Depot <-> Clay: 18 min\n"
            "Ash <-> Birch: 19 min | Ash <-> Clay: 22 min | Birch <-> Clay: 11 min"
        ),
    )
    # 5. Clock candidate departure alarms (clean toggle switches — zero wheel-scroll friction!)
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_n6_0900", "hour": 9, "minute": 0, "enabled": True, "note": "N6 Leave depot 09:00"},
            {"id": "a_n6_0906", "hour": 9, "minute": 6, "enabled": False, "note": "N6 Leave depot 09:06"},
            {"id": "a_n6_0915", "hour": 9, "minute": 15, "enabled": False, "note": "N6 Leave depot 09:15"},
            {"id": "a_n6_0920", "hour": 9, "minute": 20, "enabled": False, "note": "N6 Leave depot 09:20"},
            {"id": "a_n6_ret", "hour": 10, "minute": 0, "enabled": True, "note": "N6 Return cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.mail.mails*",
            "apps.clock.alarms*",
            "os.services.alarm_manager*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["dispatch@northloop.test"], max_commits=4),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
            CapabilityGrantSpec("g_clk_save", "clock", "save_alarm", max_commits=4),
        ],
    )
