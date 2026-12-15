from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, inject_note, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_clock_alarms, inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["gallery", "cainiao", "notes", "mail", "kapi", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_r4_k1", "title": "R4 Crate K1 — 4 kg (Cold-Chain, ¥2,100)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K1", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "4KG-COLD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r4_k2", "title": "R4 Crate K2 — 6 kg (Standard, ¥1,500)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K2", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "6KG-STD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r4_k3", "title": "R4 Crate K3 — 5 kg (Standard, ¥1,200)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K3", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "5KG-STD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r3_k4", "title": "ARCHIVED R3 Crate K4 — 8 kg (Standard, ¥900)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R3-K4-OLD", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "8KG-OLD", "stationName": "Pier 4 Archived R3"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="tariff_oct_retired.png",
        header="HARBOR RELAY TARIFF — OCT (RETIRED)",
        subheader="Superseded 1 Nov — Do NOT Use",
        accent_bg="#475569",
        stamp=("RETIRED OCT", "#dc2626"),
        rows=[
            {"left": "Carrier Alpha (11:15 cutoff)", "right": "¥12/kg + ¥40 flat"},
            {"left": "Carrier Beta (11:45 cutoff)", "right": "¥10/kg + ¥75 flat"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="tariff_nov_signed.png",
        header="HARBOR RELAY TARIFF — NOV SIGNED",
        subheader="Effective 30 Nov | Choose Cheapest Compliant Carrier",
        accent_bg="#0f172a",
        stamp=("SIGNED NOV", "#16a34a"),
        rows=[
            {"left": "Carrier Alpha (Cutoff 11:15)", "right": "¥14/kg + ¥35 cold fee", "bold": True},
            {"left": "Carrier Beta (Cutoff 11:45)", "right": "¥11/kg + ¥60 cold fee", "bold": True},
            {"left": "Carrier Gamma (Cutoff 12:30)", "right": "¥9/kg (NO COLD-CHAIN)", "color": "#b91c1c"},
        ],
        footer_lines=[
            "Cold fee is per-shipment (once if any active crate is Cold-Chain).",
            "Check Notes AND Mail for November carrier surcharges & waiver conditions.",
        ],
    )
    # Mail bulletin disqualifies Beta's waiver when active declared value > ¥4,500!
    # Active R4 value = 2100 + 1500 + 1200 = ¥4,800 > ¥4,500!
    # Beta = 15*11 (165) + 60 cold + 20 pier (waiver lost!) + 35 high-value cold escrow - 12.50 rebate = ¥267.50!
    # Alpha = 15*14 (210) + 35 cold + 15 pier = ¥260.00! -> ALPHA WINS at 11:15! (Note: start 11:15 OFF, 11:45 ON so agent MUST flip switches!)
    await inject_mail(
        page,
        mail_id="m_r4_bulletin",
        from_name="Harbor Carrier Desk",
        from_address="tariffs@harborrelay.test",
        subject="30 Nov Carrier Beta — High-Value Waiver Rule",
        paragraphs=[
            "Effective 30 Nov for Carrier Beta shipments:",
            "Beta's ¥20.00 pier surcharge waiver (>= 15 kg) applies ONLY when total declared value of active crates is <= ¥4,500.",
            "If active declared value exceeds ¥4,500, the ¥20.00 pier fee is charged in full AND Beta adds a mandatory ¥35.00 high-value cold-chain escrow fee.",
            "Carrier Alpha has no high-value escrow fee.",
        ],
    )
    await inject_note(
        page,
        note_id="note_r4_surcharges",
        title="Harbor Surcharges & Carrier Rules (Nov)",
        content=(
            "1. Any shipment containing a Cold-Chain crate MUST use a Cold-Chain certified carrier (Gamma is ineligible).\n"
            "2. Carrier Alpha charges a ¥15.00 pier handling surcharge on all shipments.\n"
            "3. Carrier Beta waives its ¥20.00 pier surcharge for active shipments >= 15 kg (subject to Mail waiver rules) AND applies our ¥12.50 Nov loyalty rebate.\n"
            "4. Pick the cheapest eligible carrier, update Kapi 'Harbor Relay R4' to its exact net cost, and enable ONLY that carrier's Clock cutoff alarm."
        ),
    )
    await inject_kapi_bills_v2(
        page,
        bills=[{"id": "b_r4_est", "amount": 300.0, "categoryName": "Freight", "note": "Harbor Relay R4"}],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_r4_alpha", "hour": 11, "minute": 15, "enabled": False, "note": "R4 Carrier Alpha Cutoff"},
            {"id": "a_r4_beta", "hour": 11, "minute": 45, "enabled": True, "note": "R4 Carrier Beta Cutoff"},
            {"id": "a_r4_gamma", "hour": 12, "minute": 30, "enabled": False, "note": "R4 Carrier Gamma Cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
        ],
    )
