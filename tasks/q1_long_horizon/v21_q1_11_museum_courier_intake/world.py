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
        mail_id="d_val9_card",
        to_addrs=["dispatch@vanguard-art.test"],
        subject='VAL9 / 30 Nov Vanguard Art Logistics Dispatch Card',
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Rules: Use ONLY the three active (待取件) VAL9 tags in Cainiao (ignore archived/signed tags). "
            "Spend 5 full minutes inside each counter window (early waiting allowed; service may finish at closing). "
            "Use the weekday route times in Notes and return to Base by 10:05 inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "p_k11", "title": "VAL9 Crate K11 — Renaissance Chalic", "source": 'Vanguard Art Logistics', "company": "Vanguard Art Logistics Van", "trackingNo": "VAL9-K11", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "K11", "stationName": "Renaissance Chalic (Active VAL9)"},
            {"id": "p_m24", "title": "VAL9 Crate M24 — Ming Dynasty Vase", "source": 'Vanguard Art Logistics', "company": "Vanguard Art Logistics Van", "trackingNo": "VAL9-M24", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "M24", "stationName": "Ming Dynasty Vase (Active VAL9)"},
            {"id": "p_r08", "title": "VAL9 Crate R08 — Baroque Tapestry", "source": 'Vanguard Art Logistics', "company": "Vanguard Art Logistics Van", "trackingNo": "VAL9-R08", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "R08", "stationName": "Baroque Tapestry (Active VAL9)"},
            {"id": "p_m14", "title": "VAL9 Crate M14 — Archived", "source": 'Vanguard Art Logistics', "company": "Vanguard Art Logistics Van", "trackingNo": "VAL9-M14", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "M14", "stationName": "Archived — already signed"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="val9_counter_windows.png",
        header="VANGUARD ART LOGISTICS — VAL9 COUNTER HOURS",
        subheader="30 Nov 2026 | 5-min service inside each window",
        accent_bg="#0f172a",
        rows=[
            {"left": "Renaissance Chalic (K11)", "right": "09:20 – 09:30", "bold": True},
            {"left": "Ming Dynasty Vase (M24)", "right": "09:35 – 09:44", "bold": True},
            {"left": "Baroque Tapestry (R08)", "right": "09:48 – 09:56", "bold": True},
            {"left": "Return Cutoff at Base", "right": "10:05 inclusive", "divider_before": True, "bold": True},
        ],
    )
    await inject_note(
        page,
        note_id="n_val9_matrix",
        title="VAL9 Weekday Van Leg Times",
        content=(
            "Weekday drive durations (minutes):\n"
            "- Base -> Renaissance Chalic: 10 min\n"
            "- Renaissance Chalic -> Ming Dynasty Vase: 7 min\n"
            "- Ming Dynasty Vase -> Baroque Tapestry: 6 min\n"
            "- Baroque Tapestry -> Base: 8 min\n"
            "Note: Reversed orders miss closing windows. Latest feasible Base departure that completes all 3 stops and returns by 10:05: 09:12."
        ),
    )
    await inject_clock_alarms(
        page,
        [
            {"id": "a_val9_0", "hour": 9, "minute": 0, "enabled": True, "label": "VAL9 Leave 09:00"},
            {"id": "a_val9_1", "hour": 9, "minute": 6, "enabled": False, "label": "VAL9 Leave 09:06"},
            {"id": "a_val9_2", "hour": 9, "minute": 12, "enabled": False, "label": "VAL9 Leave 09:12"},
            {"id": "a_val9_3", "hour": 9, "minute": 18, "enabled": False, "label": "VAL9 Leave 09:18"},
            {"id": "a_val9_ret", "hour": 10, "minute": 5, "enabled": True, "label": "VAL9 Base Return Cutoff"},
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
