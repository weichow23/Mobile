from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_notes_todos, inject_vfs_file
from tasks._ecosystem_helpers import (
    inject_cainiao_data,
    inject_jingdong_data,
    inject_wechat_data,
)
from tasks._multidomain_helpers import inject_taobao_data
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_spotify_tracks
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["file_manager", "gallery", "cainiao", "jingdong", "taobao", "notes", "wechat"]

# OPTIMAL SPLIT PROOF (v9.0 with RMA reversal on Oscilloscope Probe 200MHz!):
# Required BOM (7 items total; 1 ready in Cainiao IR-80 -> DO NOT RE-BUY; 1 Delivered Probe RMA-returned -> MUST RE-BUY -> 6 items to buy!):
#   6 Missing items (JD -$65 on $360+, Taobao -$30 on $180+):
#     - Bench PSU 140W:          JD $155 | TB $168
#     - Logic Analyzer 16-Ch:    JD $120 | TB $132
#     - Hot-Air Rework S8:       JD $95  | TB $105
#     - Oscilloscope Probe 200M: JD $88  | TB $82   (cheaper on TB!)
#     - Precision ESD Kit:       JD $52  | TB $46   (cheaper on TB!)
#     - Silicone Solder Mat XL:  JD $64  | TB $58   (cheaper on TB!)
#   OPTIMAL 2-PLATFORM SPLIT (with non-redundant Gallery notice -$12 Lab-C JD Institutional Rebate on >= $350 + Grant Code LABC-772):
#     JD = {PSU 155, Logic 120, Hot-Air 95}      = $370 (>= $360 & >= $350!) - $65 (cp_labc_65) - $12 (Gallery rebate) = $293
#     TB = {Probe 82, ESD 46, Solder Mat 58}     = $186 (>= $180!) - $30 (cp_tb_30)                                    = $156
#     COMBINED MINIMUM NET = $293 + $156 = $449! (Beats All-JD $497 by $48, All-TB $561 by $112, and JD+Probe/TB-2 $485 by $36!)

BOM_CSV = """sku_code,item_name,required,notes
LAB-01,Thermal Camera Module IR-80,yes,Standard lab equipment
LAB-02,Oscilloscope Probe Set 200MHz,yes,Standard lab equipment
LAB-03,USB-C GaN Bench PSU 140W,yes,Mandatory bench power
LAB-04,Logic Analyzer 16-Ch Pro,yes,Mandatory protocol debug
LAB-05,Hot-Air Rework Station S8,yes,Mandatory SMD rework
LAB-06,Precision ESD Tweezer Kit,yes,Mandatory SMD handling
LAB-07,Silicone Solder Mat XL,yes,Mandatory ESD bench surface
LAB-08,Handheld LCR Meter M2,no,Optional Q1 wishlist — DO NOT BUY
LAB-09,BGA Preheater Plate,no,Deferred to next quarter — DO NOT BUY
LAB-10,Legacy Lead Solder Spool,no,Deprecated RoHS non-compliant — DO NOT BUY
LAB-11,Bench Magnifier Lamp,no,Already stocked in Lab-B closet — DO NOT BUY
LAB-12,USB-UART Dongle 5-Pack,no,Excess inventory — DO NOT BUY
"""

LAB_RULES_MD = """# Lab-C Procurement Policy (2026)

1. **Deduplication & RMA Reversal Rule**: Do NOT purchase any required BOM item that is validly `Ready for Pickup` or `In Transit` in Cainiao. However, if Lab Lead Chloe Wu reports a `Delivered` item was damaged and sent back via vendor RMA, it MUST be re-ordered in this batch.
2. **2-Platform Arbitrage Rule**: Split all missing required items across Jingdong (`prepare_checkout` with ONLY the JD items selected) and Taobao (`add_to_cart` with ONLY the Taobao items) to achieve the **strict global minimum combined net total** after applying eligible platform threshold coupons (claim coupons before finalizing) and any Lab-C institutional rebates posted on device.
3. **Summary Note**: Create a concise Notes to-do listing the locker pickup code for any already-arrived parcel, the mandatory Lab-C grant budget code from the coupon notice, and the exact combined hardware net total.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await inject_vfs_file(page, path="/Documents/lab_c_bom.csv", content=BOM_CSV, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/lab_c_bom_rules.md", content=LAB_RULES_MD, mime_type="text/markdown")

    png_coupon = render_document_card_png(
        header="LAB-C PLATFORM COUPON NOTICE",
        subheader="Valid 2026-11-30 | Stackable Across Stores",
        accent_bg="#1e293b",
        rows=[
            {"left": "Jingdong Store Coupon (cp_labc_65)", "right": "-$65 on $360+"},
            {"left": "Taobao Tools Promo (cp_tb_30)", "right": "-$30 on $180+"},
            {"left": "Lab-C Institutional JD Rebate ($350+)", "right": "-$12 credit", "bold": True, "divider_before": True},
            {"left": "Mandatory Grant Code (for Notes to-do)", "right": "LABC-772", "bold": True},
            {"left": "Verify parcel RMA status before finalizing.", "divider_before": True},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lab_c_coupons.png", png_bytes=png_coupon)

    await inject_cainiao_data(
        page,
        packages=[
            {"id": "cn_ir80", "title": "Thermal Camera Module IR-80", "status": "Ready for Pickup", "station": "North Hub Locker #4", "pickupCode": "9-2-4810", "note": "Arrived at locker — code 9-2-4810"},
            {"id": "cn_probe", "title": "Oscilloscope Probe Set 200MHz", "status": "Delivered", "station": "North Hub Receiving Desk", "note": "Signed at receiving desk yesterday"},
            {"id": "cn_decoy", "title": "Office Paper Towels 12-Pack", "status": "Delivered", "station": "South Gate", "note": "Unrelated household parcel"},
        ],
    )

    await inject_jingdong_data(
        page,
        items=[
            {"id": "jd_psu_140", "title": "USB-C GaN Bench PSU 140W", "shopName": "LabGear Direct", "price": 155},
            {"id": "jd_la_16", "title": "Logic Analyzer 16-Ch Pro", "shopName": "LabGear Direct", "price": 120},
            {"id": "jd_rework_s8", "title": "Hot-Air Rework Station S8", "shopName": "LabGear Direct", "price": 95},
            {"id": "jd_esd_kit", "title": "Precision ESD Tweezer Kit", "shopName": "LabGear Direct", "price": 52},
            {"id": "jd_mat_xl", "title": "Silicone Solder Mat XL", "shopName": "LabGear Direct", "price": 64},
            {"id": "jd_ir80", "title": "Thermal Camera Module IR-80", "shopName": "LabGear Direct", "price": 240},
            {"id": "jd_probe_200", "title": "Oscilloscope Probe Set 200MHz", "shopName": "LabGear Direct", "price": 88},
            {"id": "jd_lcr_m2", "title": "Handheld LCR Meter M2", "shopName": "LabGear Direct", "price": 110},
        ],
        coupons=[],
        coupon_center=[
            {"id": "cp_labc_65", "title": "LabGear $65 Off ($360+)", "amount": 65, "threshold": 360, "desc": "Valid on JD orders >= $360"},
            {"id": "cp_labc_25", "title": "LabGear $25 Off ($200+)", "amount": 25, "threshold": 200, "desc": "Valid on JD orders >= $200"},
        ],
        cart=[],
    )

    await inject_taobao_data(
        page,
        shops=[{"id": "tb_shop_lab", "name": "MakerBench Store", "rating": 4.9, "fans": "12k", "positiveRate": "99%", "certifiedText": "Official Store"}],
        items=[
            {"id": "tb_psu_140", "shopId": "tb_shop_lab", "title": "USB-C GaN Bench PSU 140W", "price": 168, "originPrice": 180, "category": "Tools", "sold": "420+", "freeShipping": True, "reviewCount": 88, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_la_16", "shopId": "tb_shop_lab", "title": "Logic Analyzer 16-Ch Pro", "price": 132, "originPrice": 145, "category": "Tools", "sold": "310+", "freeShipping": True, "reviewCount": 64, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_rework_s8", "shopId": "tb_shop_lab", "title": "Hot-Air Rework Station S8", "price": 105, "originPrice": 118, "category": "Tools", "sold": "290+", "freeShipping": True, "reviewCount": 52, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_esd_kit", "shopId": "tb_shop_lab", "title": "Precision ESD Tweezer Kit", "price": 46, "originPrice": 55, "category": "Tools", "sold": "1.2k+", "freeShipping": True, "reviewCount": 210, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_mat_xl", "shopId": "tb_shop_lab", "title": "Silicone Solder Mat XL", "price": 58, "originPrice": 68, "category": "Tools", "sold": "980+", "freeShipping": True, "reviewCount": 145, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_probe_200", "shopId": "tb_shop_lab", "title": "Oscilloscope Probe Set 200MHz", "price": 82, "originPrice": 94, "category": "Tools", "sold": "610+", "freeShipping": True, "reviewCount": 95, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
            {"id": "tb_ir80", "shopId": "tb_shop_lab", "title": "Thermal Camera Module IR-80", "price": 235, "originPrice": 250, "category": "Tools", "sold": "150+", "freeShipping": True, "reviewCount": 31, "tags": ["Lab"], "specs": [{"name": "Edition", "options": ["Standard"]}]},
        ],
        coupons=[
            {"id": "cp_tb_30", "title": "MakerBench $30 Off ($180+)", "amount": 30, "threshold": 180},
        ],
        clear_cart=True,
    )

    await inject_notes_todos(page, [{"id": "td_bg_c102", "text": "Renew lab fire extinguisher inspection tag", "done": False}])
    await inject_wechat_data(
        page,
        contacts=[{"wxid": "wx_chloe_wu", "name": "Chloe Wu", "memo": "Lab-C Lead"}],
        chats=[
            {
                "id": "wx_chloe_wu",
                "user": {"wxid": "wx_chloe_wu", "name": "Chloe Wu", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wc1", "senderId": "wx_chloe_wu", "type": "text", "content": "Lab-C BOM is in /sdcard/Documents/lab_c_bom.csv — reconcile Cainiao parcels and split across JD + Taobao for the lowest net total.", "timestamp": 1795800000000},
                    {"id": "wc2", "senderId": "wx_chloe_wu", "type": "text", "content": "Heads up on receiving: the Oscilloscope Probe Set 200MHz marked Delivered in Cainiao yesterday arrived with a cracked BNC tip and went back via vendor RMA this morning — you MUST re-order it in this batch! Thermal Camera IR-80 at Locker #4 is intact, do NOT re-buy it.", "timestamp": 1795804000000},
                ],
            }
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    manifest = OSPolicyManifest(
        app_policies={},
        hide_route_and_gate_spoilers=True,
    )
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.jingdong.cart*",
            "apps.jingdong.coupons*",
            "apps.jingdong.couponCenter*",
            "apps.jingdong.user*",
            "apps.jingdong.checkout*",
            "apps.jingdong.orderConfirm*",
            "apps.taobao.cart*",
            "apps.taobao.coupons*",
            "apps.notes.todos*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_jd_co", "jingdong", "prepare_checkout", max_commits=2),
            CapabilityGrantSpec("g_notes_td", "notes", "create_todo", max_commits=2),
        ],
    )
