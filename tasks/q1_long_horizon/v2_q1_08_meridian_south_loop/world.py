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
    # Counterbalanced vs North Loop: optimal order is REVERSE alphabetical Z82 (Pier Z) -> M34 (Pier M) -> D19 (Pier D)!
    # Windows (6-min service each): Pier Z: 10:12-10:24, Pier M: 10:25-10:42, Pier D: 10:35-10:52. Return Hub <= 11:00.
    # Van times: Hub-Z=8, Hub-M=12, Hub-D=6, Z-M=7, Z-D=11, M-D=5.
    # Z -> M -> D:
    #   To finish Z by 10:24, start Z by 10:18 -> leave Hub <= 10:10!
    #   Check 10:10: Z 10:18-10:24 -> M arrive 10:31, service 10:31-10:37 -> D arrive 10:42, service 10:42-10:48 -> Hub 10:54 <= 11:00!
    #   Wait: can we leave at 10:10? Z closes 10:24 (10:18+6=10:24 OK!). Leaving at 10:11 -> arrive Z 10:19, finish 10:25 > 10:24 FAIL!
    #   Alternative Z -> D -> M: arrive Z 10:18-10:24, arrive D 10:35-10:41, arrive M 10:46 > 10:42 FAIL!
    #   Wait what if leave earlier for Z->D->M? Finish M by 10:42 -> start M <= 10:36 -> finish D <= 10:31 < 10:35 open -> IMPOSSIBLE!
    #   What about M -> Z -> D? Z closes 10:24 -> impossible after M opens at 10:25!
    #   So Z82 > M34 > D19 at 10:10 is UNIQUE & NON-ALPHABETICAL! (Decoy D19 > M34 > Z82 fails; decoy alarm 10:04 / 10:15 fail!)
    await inject_mail_draft(
        page,
        mail_id="d_s9_loop",
        to_addrs=["hub@southloop.test"],
        subject="S9 / 30 Nov South Loop Dispatch",
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Rules: Use active S9 tags from Cainiao (ignore archived S8). Spend 6 full minutes inside each pier window (closing inclusive; waiting before opening allowed). Use Electric Van times in Notes and return to Hub by 11:00 inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_s9_d19", "title": "S9 Parcel D19 — Pier D", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-D19", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "D19", "stationName": "Pier D (Active S9)"},
            {"id": "pkg_s9_m34", "title": "S9 Parcel M34 — Pier M", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-M34", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "M34", "stationName": "Pier M (Active S9)"},
            {"id": "pkg_s9_z82", "title": "S9 Parcel Z82 — Pier Z", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-Z82", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "Z82", "stationName": "Pier Z (Active S9)"},
            {"id": "pkg_s8_z28", "title": "ARCHIVED S8 Parcel Z28 — Pier Z Annex", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S8-Z28-ARC", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "Z28", "stationName": "Pier Z Annex (Archived S8)"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="s9_pier_windows.png",
        header="SOUTH LOOP S9 — PIER WINDOWS",
        subheader="Signed Dispatch Sheet | 6-Min Service per Pier",
        accent_bg="#0f172a",
        stamp=("SIGNED S9", "#16a34a"),
        rows=[
            {"left": "Pier D", "right": "10:35 - 10:52", "bold": True},
            {"left": "Pier M", "right": "10:25 - 10:42", "bold": True},
            {"left": "Pier Z", "right": "10:12 - 10:24", "bold": True},
            {"left": "Hub Return Cutoff", "right": "11:00 (inclusive)", "bold": True, "divider_before": True},
        ],
    )
    await inject_note(
        page,
        note_id="note_s9_routes",
        title="South Loop Route Matrix (Electric Van vs Cargo Bike)",
        content=(
            "[ELECTRIC VAN — Symmetric Minutes (Use for S9)]\n"
            "Hub <-> Pier Z: 8 min\n"
            "Hub <-> Pier M: 12 min\n"
            "Hub <-> Pier D: 6 min\n"
            "Pier Z <-> Pier M: 7 min\n"
            "Pier Z <-> Pier D: 11 min\n"
            "Pier M <-> Pier D: 5 min\n\n"
            "[CARGO BIKE — Do NOT use]\n"
            "Hub <-> Z: 15 | Hub <-> M: 20 | Hub <-> D: 12 | Z <-> M: 14 | Z <-> D: 19 | M <-> D: 9"
        ),
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_s9_1000", "hour": 10, "minute": 0, "enabled": True, "note": "S9 Leave Hub 10:00"},
            {"id": "a_s9_1004", "hour": 10, "minute": 4, "enabled": False, "note": "S9 Leave Hub 10:04"},
            {"id": "a_s9_1010", "hour": 10, "minute": 10, "enabled": False, "note": "S9 Leave Hub 10:10"},
            {"id": "a_s9_1015", "hour": 10, "minute": 15, "enabled": False, "note": "S9 Leave Hub 10:15"},
            {"id": "a_s9_ret", "hour": 11, "minute": 0, "enabled": True, "note": "S9 Return Cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.mail.mails*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["hub@southloop.test"], max_commits=4),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
        ],
    )
