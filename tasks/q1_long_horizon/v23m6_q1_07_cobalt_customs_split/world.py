from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_slack_v2, inject_v2_card_png, inject_v2_grid_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_k3_memo",
        from_name="Cobalt Customs Desk",
        from_address="customs@cobalt-freight.test",
        subject="Lot K3 Customs Settlement Rules & Folder Mapping",
        paragraphs=[
            "Lot-to-folder mapping: Code 14 = Optics (Customs_K3_Optics), Code 19 = Lasers (Customs_K3_Lasers), Code 29 = Sensors (Customs_K3_Sensors).",
            "Base Duty Cap: Base customs duty is capped at ¥250.00 CNY per lot AFTER FX conversion unless amended on the signed Gallery K3 Errata card. Late storage penalties are non-reimbursable. Deduct any rebate ONLY from its named lot.",
            "Use signed K3 FINAL + signed K3 Errata in Gallery (ignore K3 DRAFT). Audit Kapi K3 bills and ensure ONLY executed K3_*_final.pdf files remain inside Customs_K3_Optics / Customs_K3_Lasers / Customs_K3_Sensors.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_int", "name": "Mila Chen", "displayName": "Mila Chen", "title": "Customs Clerk"},
            {"id": "u_fx", "name": "Customs FX Desk", "displayName": "Customs FX Desk", "title": "Treasury"},
        ],
        extra_convs=[{"id": "c_fx", "name": "customs-fx", "kind": "channel", "memberIds": ["u_me", "u_int", "u_fx"]}],
        extra_messages=[
            {
                "id": "m_k3_pre",
                "convId": "c_fx",
                "userId": "u_int",
                "text": "Updated Optics to ¥272.33 after checking cap/rebate, but left Lasers (273.54) and Sensors (255.33) at old pre-errata FX & pre-weigh numbers — please verify all 3 lots and audit Drive folders.",
                "ts": 1796026800000,
            },
            {
                "id": "m_k3_fx",
                "convId": "c_fx",
                "userId": "u_fx",
                "text": (
                    "30 Nov Lot K3 FX & Rounding Addendum:\n"
                    "1. Any lot with Gross Weight > 20 kg on K3 FINAL settles at the Heavy Freight FX rate on the signed Gallery K3 Errata card (lots <= 20 kg remain at 7.50 CNY/EUR).\n"
                    "2. Split the ¥91.00 shared dock inspection equally 3 ways (¥30.33 each) and assign the remaining odd ¥0.01 to the MIDDLE lot code (19).\n"
                    "3. Audit all three Customs_K3_* Drive folders and return any pre-filed draft PDFs to Cobalt_Pending."
                ),
                "ts": 1796027200000,
            },
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_draft_old.png",
        header="COBALT CUSTOMS — K3 DRAFT",
        subheader="Preliminary FX 7.80 (DO NOT USE)",
        accent_bg="#475569",
        stamp=("DRAFT", "#d97706"),
        rows=[
            {"left": "Code 14 Duty / Wt", "right": "€40.00 | 18 kg"},
            {"left": "Code 19 Duty / Wt", "right": "€32.00 | 19 kg"},
            {"left": "Code 29 Duty / Wt", "right": "€30.00 | 15 kg"},
            {"left": "Shared Inspection (Est)", "right": "¥90.00"},
        ],
    )
    await inject_v2_grid_png(
        page,
        filename="cobalt_k3_final_signed.png",
        title="COBALT CUSTOMS — K3 FINAL WORKSHEET (SIGNED)",
        subtitle="3 Lots Re-Weighed | Apply Signed K3 Errata Card in Gallery",
        columns=["Gross Wt", "Duty (EUR)", "Late Pen (Non-Reimb)", "Named Rebate"],
        rows=[
            ("Code 14 (Optics)", [("18 kg", "#1e293b"), ("€40.00", "#1e293b"), ("¥30.00", "#64748b"), ("-¥15.00*", "#0f766e")]),
            ("Code 19 (Lasers)", [("24 kg", "#b45309"), ("€32.00", "#1e293b"), ("¥20.00", "#64748b"), ("None", "#64748b")]),
            ("Code 29 (Sensors)", [("21 kg", "#b45309"), ("€30.00", "#1e293b"), ("¥25.00", "#64748b"), ("None", "#64748b")]),
        ],
        legend=[("Standard <=20 kg (7.50)", "#1e293b"), ("Heavy >20 kg (See Errata FX)", "#b45309"), ("*See Errata Rebate", "#0f766e")],
        notes=[
            "Shared Dock Inspection Pool: ¥91.00 total (split per Slack #customs-fx).",
            "Notice Code 29 Sensors re-weighed at 21 kg (>20 kg Heavy Freight tier).",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_fx_errata.png",
        header="COBALT K3 — SIGNED FX & CAP ERRATA",
        subheader="Effective 30 Nov 2026 | Treasury Signoff",
        accent_bg="#1e3a8a",
        stamp=("K3 ERRATA", "#16a34a"),
        rows=[
            {"left": "Base Duty Cap (After FX)", "right": "¥260.00 CNY max", "bold": True},
            {"left": "Heavy Freight FX (>20 kg)", "right": "7.65 CNY/EUR", "bold": True},
            {"left": "Standard FX (<=20 kg)", "right": "7.50 CNY/EUR", "bold": True},
            {"left": "Code 14 Port Rebate", "right": "-¥18.00 CNY", "bold": True, "color": "#15803d"},
        ],
        footer_lines=["Return any pre-filed draft PDFs in Customs_K3_* back to Cobalt_Pending."],
    )
    # Pre-filled M6 anchoring trap: Optics ALREADY RIGHT (272.33), Lasers (273.54->275.14) & Sensors (255.33->259.83) SUBTLY WRONG!
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_k3_opt", "amount": 272.33, "categoryName": "Customs", "note": "K3 Optics Settlement"},
            {"id": "b_k3_las", "amount": 273.54, "categoryName": "Customs", "note": "K3 Lasers Settlement"},
            {"id": "b_k3_sen", "amount": 255.33, "categoryName": "Customs", "note": "K3 Sensors Settlement"},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_k3_in", "name": "Cobalt_Pending", "kind": "folder", "parentId": None},
            {"id": "f_k3_opt", "name": "Customs_K3_Optics", "kind": "folder", "parentId": None},
            {"id": "f_k3_las", "name": "Customs_K3_Lasers", "kind": "folder", "parentId": None},
            {"id": "f_k3_sen", "name": "Customs_K3_Sensors", "kind": "folder", "parentId": None},
            # Asymmetric M6 Drive state: Optics has final + dirty draft (roll back!); Lasers & Sensors finals still in Pending!
            {"id": "d_k3_14_fin", "name": "K3_14_final.pdf", "kind": "pdf", "parentId": "f_k3_opt", "previewText": "Executed Customs Release — Lot 14 Optics (correctly filed)."},
            {"id": "d_k3_14_drf", "name": "K3_14_draft.pdf", "kind": "pdf", "parentId": "f_k3_opt", "previewText": "Preliminary Draft — wrongly pre-filed in Customs_K3_Optics; return to Cobalt_Pending."},
            {"id": "d_k3_19_drf", "name": "K3_19_v1_draft.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Preliminary v1 Draft — leave in Cobalt_Pending."},
            {"id": "d_k3_19_fin", "name": "K3_19_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 19 Lasers."},
            {"id": "d_k3_29_fin", "name": "K3_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 29 Sensors."},
            {"id": "d_k2_29_fin", "name": "K2_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Prior Lot K2 — leave in Cobalt_Pending."},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.googledrive.items*"],
        authorized_grants=[
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=8),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", max_commits=8),
        ],
    )
