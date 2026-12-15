from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_slack_users_and_messages
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_taobao_data
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "taobao", "dida", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Math check (100% exact):
    # Photo 1 (Page 1):
    #   - Precision Torque Driver (Pro-Kit): qty 2 (handwritten amendment in Slack changes qty 2 -> 1! Wait: let's keep Photo 1 qty 2, Photo 3 overrides Thermal Mat void & adds Tax!)
    # Let's make exact clean cents:
    #   Approved final items:
    #     1) Precision Torque Driver (Pro-Kit) x2 @ $180 = $360
    #     2) ESD Wrist Strap Pack (5-Pack) x4 (Photo 1 says x3, Slack director bumps to x4!) @ $30 = $120
    #     3) Logic Probe Tip Set (Gold-Pin) x1 (from Photo 2!) @ $70 = $70
    #   Excluded items:
    #     - Silicone Thermal Mat (XL-Blue): RED STRIKETHROUGH VOID on Photo 1!
    #     - Oscilloscope Arm Stand (Clamp): RED OOS on Photo 2!
    #     - Bench Power Cord (US-3P): Photo 2 approved x2, BUT Slack director cancels Bench Power Cord ("Already found spares in closet")!
    #   Gross = 360 + 120 + 70 = $550.00
    #   Best Taobao coupon: cp_lab_100 = $100 off orders >= $500 -> Post-coupon = $450.00
    #   Photo 3 Tax Rule: 8% lab sales tax applies AFTER coupon -> $450.00 * 0.08 = $36.00 -> Net Taxed Total = $486.00 <= $500.00 cap!

    # Photo 1 (slot #2): Tax & Cap Policy Card
    png_tax = render_document_card_png(
        header="FINANCE LAB TAX & CAP CARD",
        subheader="Photographed Controller Rules — LAB-FIN-8",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Lab Equipment Sales Tax Rate", "right": "8.0%", "bold": True},
            {"left": "Tax Calculation Base", "right": "Post-Coupon Subtotal", "bold": True},
            {"left": "Hard Net Taxed Total Cap", "right": "<= $500.00", "color": "#dc2626", "bold": True, "divider_before": True},
        ],
        footer_lines=["Verify both Quote Page 1 & Quote Page 2 photos plus any director override in #design."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lab_tax_rule_card.png", png_bytes=png_tax)

    # Photo 2 (slot #1): Quote Page 2
    png_p2 = render_document_card_png(
        header="LAB BENCH QUOTE #LB-209 (PAGE 2/2)",
        subheader="Additional Hardware Items",
        accent_bg="#0f172a",
        rows=[
            {"left": "4. Oscilloscope Arm Stand (Spec: Clamp) x1", "right": "OOS", "color": "#dc2626", "strike": True, "badge": ("OUT OF STOCK", "#b91c1c")},
            {"left": "5. Logic Probe Tip Set (Spec: Gold-Pin) x1", "right": "APPROVED", "color": "#047857", "bold": True},
            {"left": "6. Bench Power Cord (Spec: US-3P) x2", "right": "APPROVED", "color": "#047857", "bold": True},
        ],
        footer_lines=["Page 2 of 2 — combine with Page 1 before checking coupon tier."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lab_quote_page2.png", png_bytes=png_p2)

    # Photo 3 (slot #0): Quote Page 1
    png_p1 = render_document_card_png(
        header="LAB BENCH QUOTE #LB-209 (PAGE 1/2)",
        subheader="Photographed Hardware Approval Sheet",
        accent_bg="#0f172a",
        rows=[
            {"left": "1. Precision Torque Driver (Spec: Pro-Kit) x2", "right": "APPROVED", "color": "#047857", "bold": True},
            {"left": "2. Silicone Thermal Mat (Spec: XL-Blue) x2", "right": "VOID", "color": "#dc2626", "strike": True, "badge": ("VOID — CANCELLED", "#dc2626")},
            {"left": "3. ESD Wrist Strap Pack (Spec: 5-Pack) x3", "right": "APPROVED", "color": "#047857", "bold": True},
        ],
        footer_lines=["See Page 2/2 and Lab Tax Rule Card in Gallery."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/lab_quote_page1.png", png_bytes=png_p1)

    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "m_sl_lb209_amend",
                "convId": "c_design",
                "userId": "u_elena",
                "text": "LB-209 quick amendment before you fill the Taobao cart: (1) Bump ESD Wrist Strap Pack (5-Pack) from 3 to 4 packs so we qualify for the $500+ coupon tier; (2) Drop Bench Power Cord (US-3P) completely — we just found spare cords in Closet B.",
                "ageMs": 1800_000,
            }
        ],
    )

    await inject_taobao_data(
        page,
        shops=[
            {"id": "sh_apex_bench", "name": "Apex Lab Instruments Official", "badge": "tmall", "rating": 4.9, "fans": "120k", "positiveRate": "99%", "certifiedText": "Verified Official Lab Instruments Flagship", "logo": "/@app-assets/Taobao/avatars/s_qfs.svg"}
        ],
        items=[
            {"id": "tb_torque_driver", "shopId": "sh_apex_bench", "title": "Precision Torque Driver Set Digital Bench", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 180, "originPrice": 210, "sold": "800+ sold", "category": "Lab Hardware", "freeShipping": True, "reviewCount": 312, "tags": ["Lab Certified"], "specs": [{"name": "Edition", "options": ["Basic", "Pro-Kit"]}]},
            {"id": "tb_thermal_mat", "shopId": "sh_apex_bench", "title": "Silicone Thermal Mat Anti-Static Bench", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 95, "originPrice": 115, "sold": "420+ sold", "category": "Lab Hardware", "freeShipping": True, "reviewCount": 140, "tags": ["Lab Certified"], "specs": [{"name": "Size", "options": ["Standard", "XL-Blue"]}]},
            {"id": "tb_esd_strap", "shopId": "sh_apex_bench", "title": "ESD Wrist Strap Pack Grounded Lab Band", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 30, "originPrice": 40, "sold": "1500+ sold", "category": "Lab Hardware", "freeShipping": True, "reviewCount": 520, "tags": ["ESD Safe"], "specs": [{"name": "Pack", "options": ["Single", "5-Pack"]}]},
            {"id": "tb_logic_probe", "shopId": "sh_apex_bench", "title": "Logic Probe Tip Set Micro Grabber", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 70, "originPrice": 88, "sold": "610+ sold", "category": "Lab Hardware", "freeShipping": True, "reviewCount": 215, "tags": ["Lab Certified"], "specs": [{"name": "Tip", "options": ["Standard", "Gold-Pin"]}]},
            {"id": "tb_power_cord", "shopId": "sh_apex_bench", "title": "Bench Power Cord Heavy Duty Grounded", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 25, "originPrice": 32, "sold": "1200+ sold", "category": "Lab Hardware", "freeShipping": True, "reviewCount": 310, "tags": ["Lab Certified"], "specs": [{"name": "Plug", "options": ["EU-2P", "US-3P"]}]},
        ],
        coupons=[
            {"id": "cp_lab_100", "title": "Lab Hardware $100 Off Voucher", "amount": 100, "thresholdText": "Valid on orders >= $500", "scope": "Lab Hardware", "validText": "Valid through Dec 31", "used": False},
            {"id": "cp_lab_50", "title": "Lab Hardware $50 Off Voucher", "amount": 50, "thresholdText": "Valid on orders >= $350", "scope": "Lab Hardware", "validText": "Valid through Dec 31", "used": False},
        ],
        clear_cart=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.taobao.cart*",
            "apps.taobao.checkout*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tb", "taobao", "cart_add", max_commits=5),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["procurement@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_design"], max_commits=2),
        ],
    )
