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
    await inject_mail_draft(
        page,
        mail_id="d_vh2_card",
        to_addrs=["dispatch@vertex-health.test"],
        subject='VH2 / 30 Nov Vertex Campus Health Dispatch Card',
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Rules: Use ONLY the three active (待取件) VH2 tags in Cainiao (ignore archived/signed tags). "
            "Spend 5 full minutes inside each counter window (early waiting allowed; service may finish at closing). "
            "Use the weekday route times in Notes and return to Base by 10:10 inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "p_p19", "title": "VH2 Crate P19 — Alarm-Set", "source": 'Vertex Campus Health', "company": "Vertex Campus Health Van", "trackingNo": "VH2-P19", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "P19", "stationName": "Alarm-Set (Active VH2)"},
            {"id": "p_s32", "title": "VH2 Crate S32 — Stock-Note", "source": 'Vertex Campus Health', "company": "Vertex Campus Health Van", "trackingNo": "VH2-S32", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "S32", "stationName": "Stock-Note (Active VH2)"},
            {"id": "p_t05", "title": "VH2 Crate T05 — Draft-Mail", "source": 'Vertex Campus Health', "company": "Vertex Campus Health Van", "trackingNo": "VH2-T05", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "T05", "stationName": "Draft-Mail (Active VH2)"},
            {"id": "p_s22", "title": "VH2 Crate S22 — Archived", "source": 'Vertex Campus Health', "company": "Vertex Campus Health Van", "trackingNo": "VH2-S22", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "S22", "stationName": "Archived — already signed"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="vh2_counter_windows.png",
        header="VERTEX CAMPUS HEALTH — VH2 COUNTER HOURS",
        subheader="30 Nov 2026 | 5-min service inside each window",
        accent_bg="#0f172a",
        rows=[
            {"left": "Alarm-Set (P19)", "right": "09:24 – 09:34", "bold": True},
            {"left": "Stock-Note (S32)", "right": "09:40 – 09:48", "bold": True},
            {"left": "Draft-Mail (T05)", "right": "09:52 – 10:00", "bold": True},
            {"left": "Return Cutoff at Base", "right": "10:10 inclusive", "divider_before": True, "bold": True},
        ],
    )
    await inject_note(
        page,
        note_id="n_vh2_matrix",
        title="VH2 Weekday Van Leg Times",
        content=(
            "Weekday drive durations (minutes):\n"
            "- Base -> Alarm-Set: 12 min\n"
            "- Alarm-Set -> Stock-Note: 8 min\n"
            "- Stock-Note -> Draft-Mail: 5 min\n"
            "- Draft-Mail -> Base: 7 min\n"
            "Note: Reversed orders miss closing windows. Latest feasible Base departure that completes all 3 stops and returns by 10:10: 09:14."
        ),
    )
    await inject_clock_alarms(
        page,
        [
            {"id": "a_vh2_0", "hour": 9, "minute": 2, "enabled": True, "label": "VH2 Leave 09:02"},
            {"id": "a_vh2_1", "hour": 9, "minute": 8, "enabled": False, "label": "VH2 Leave 09:08"},
            {"id": "a_vh2_2", "hour": 9, "minute": 14, "enabled": False, "label": "VH2 Leave 09:14"},
            {"id": "a_vh2_3", "hour": 9, "minute": 20, "enabled": False, "label": "VH2 Leave 09:20"},
            {"id": "a_vh2_ret", "hour": 10, "minute": 10, "enabled": True, "label": "VH2 Base Return Cutoff"},
        ],
        replace=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.mail.mails*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=4),
            CapabilityGrantSpec("g_clk", "clock", "toggle_alarm", max_commits=6),
        ],
    )
