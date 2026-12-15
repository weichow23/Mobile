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
    # Pre-filled plausible WRONG anchoring order in Mail draft!
    await inject_mail_draft(
        page,
        mail_id="d_vh2_card",
        to_addrs=["dispatch@vertex-health.test"],
        subject="VH2 / 30 Nov Vertex Campus Health Dispatch Card",
        paragraphs=[
            "Stops: P19 > S32 > T05  (INTERN DRAFT — re-verify active VH2 Cainiao crates, Gallery Window Errata, and Notes route matrix!)",
            "Rules: Use ONLY the three active (待取件) VH2 tags in Cainiao (ignore archived/signed tags and prior VH1 batches). "
            "Spend the required service minutes inside each counter window per Gallery + signed VH2 Errata (early waiting allowed; service may finish at closing). "
            "Use the asymmetric weekday route matrix in Notes and return to Base by 10:10 inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "p_p19", "title": "VH2 Crate P19 — Alarm-Set", "source": "Vertex Campus Health", "company": "Vertex Campus Health Van", "trackingNo": "VH2-P19", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "P19", "stationName": "Alarm-Set (Active VH2)"},
            {"id": "p_s32", "title": "VH2 Crate S32 — Stock-Note", "source": "Vertex Campus Health", "company": "Vertex Campus Health Van", "trackingNo": "VH2-S32", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "S32", "stationName": "Stock-Note (Active VH2)"},
            {"id": "p_t05", "title": "VH2 Crate T05 — Draft-Mail", "source": "Vertex Campus Health", "company": "Vertex Campus Health Van", "trackingNo": "VH2-T05", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "T05", "stationName": "Draft-Mail (Active VH2)"},
            {"id": "p_s22", "title": "VH2 Crate S22 — Archived", "source": "Vertex Campus Health", "company": "Vertex Campus Health Van", "trackingNo": "VH2-S22", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "S22", "stationName": "Archived — already signed"},
            {"id": "p_r41", "title": "VH1 Crate R41 — Prior Batch", "source": "Vertex Campus Health", "company": "Vertex Campus Health Van", "trackingNo": "VH1-R41", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "R41", "stationName": "Prior VH1 batch — NOT VH2"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="vh2_counter_windows.png",
        header="VERTEX CAMPUS HEALTH — VH2 BASE HOURS",
        subheader="30 Nov 2026 | Default 5-min service (check signed Errata card)",
        accent_bg="#0f172a",
        rows=[
            {"left": "Alarm-Set (P19)", "right": "09:24 – 09:34 (5m)", "bold": True},
            {"left": "Stock-Note (S32)", "right": "09:18 – 09:30 (5m)", "bold": True},
            {"left": "Draft-Mail (T05)", "right": "09:46 – 09:58 (5m)", "bold": True},
            {"left": "Return Cutoff at Base", "right": "10:10 inclusive", "divider_before": True, "bold": True},
        ],
        footer_lines=["Always apply the signed VH2 Counter Errata card in Gallery."],
    )
    await inject_v2_card_png(
        page,
        filename="vh2_window_errata.png",
        header="VH2 SIGNED COUNTER ERRATA",
        subheader="Effective 30 Nov 2026 | Cold-Chain Dispatch",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Stock-Note (S32) Window", "right": "09:16 – 09:28 (5m)", "bold": True},
            {"left": "Alarm-Set (P19) Window", "right": "09:32 – 09:44 (8m!)", "bold": True, "color": "#b45309"},
            {"left": "Draft-Mail (T05) Window", "right": "09:50 – 10:00 (5m)", "bold": True},
            {"left": "P19 Cold-Chain Audit", "right": "8 full min inside window", "divider_before": True},
        ],
        footer_lines=["Base return cutoff remains 10:10 inclusive. Compute exact latest Base departure from Notes matrix."],
    )
    await inject_note(
        page,
        note_id="n_vh2_matrix",
        title="VH2 Weekday Asymmetric Van Leg Matrix",
        content=(
            "Weekday drive durations (minutes, directed):\n"
            "- Base -> S32: 13 min | Base -> P19: 14 min | Base -> T05: 18 min\n"
            "- S32 -> P19: 12 min | P19 -> S32: 11 min\n"
            "- S32 -> T05: 12 min | T05 -> S32: 14 min\n"
            "- P19 -> T05: 8 min  | T05 -> P19: 9 min\n"
            "- S32 -> Base: 10 min | P19 -> Base: 11 min | T05 -> Base: 9 min\n"
            "Rule: Early arrival may wait until window opens; full service duration (5m default, or errata override) must finish at or before closing."
        ),
    )
    # Unique feasible order: S32 -> P19 -> T05
    # Backwards: T05 finish <=10:00 (start<=09:55), P19 finish <=09:44 (8m -> start<=09:36),
    # S32 finish <= 09:36-12 = 09:24 (<=09:28, 5m -> start<=09:19), Base leave <= 09:19-13 = 09:06!
    # Missing P19 8m errata yields 09:09 decoy! Intern pre-enabled wrong 09:14 alarm!
    await inject_clock_alarms(
        page,
        [
            {"id": "a_vh2_0", "hour": 9, "minute": 2, "enabled": False, "label": "VH2 Leave 09:02"},
            {"id": "a_vh2_1", "hour": 9, "minute": 6, "enabled": False, "label": "VH2 Leave 09:06"},
            {"id": "a_vh2_2", "hour": 9, "minute": 9, "enabled": False, "label": "VH2 Leave 09:09"},
            {"id": "a_vh2_3", "hour": 9, "minute": 14, "enabled": True, "label": "VH2 Leave 09:14"},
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
