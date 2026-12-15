from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_slack_users_and_messages
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_taobao_data
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "taobao", "luckin", "dida", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    png_v1 = render_document_card_png(
        header="STUDIO DESK KIT — REV 1",
        subheader="Initial Order Sheet",
        rows=[
            {"left": "Taobao #1: USB-C Dock Hub (Spec: 10-Port) x1", "right": "$110"},
            {"left": "Taobao #2: 4K Studio Webcam (Spec: Pro-HDR) x1", "right": "$240"},
            {"left": "Luckin Coffee: 1x Coconut Latte", "right": "1x"},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/studio_kit_v1.png", png_bytes=png_v1)

    await inject_dida_tasks(
        page,
        [{"id": "td_webcam_po", "title": "Confirm 4K Studio Webcam mounting clip", "priority": "medium", "completed": False}],
    )

    # Pre-contaminate Luckin cart with Coconut Latte (must clear via FORCED GUI!)
    await page.evaluate(
        '''() => {
            window.__SIM__.setState({
                apps: {
                    luckin: {
                        cart: [{ id: 'cart_old_coco', productId: 'coconut-latte', name: 'Coconut Latte', price: 18, quantity: 1, selected: true, specs: 'Iced / Standard' }]
                    }
                }
            });
        }'''
    )

    await inject_taobao_data(
        page,
        shops=[{"id": "sh_studio_gear", "name": "Studio Craft Gear", "badge": "tmall", "rating": 4.9, "fans": "85k", "positiveRate": "99%", "certifiedText": "Official Studio Gear Store", "logo": "/@app-assets/Taobao/avatars/s_qfs.svg"}],
        items=[
            {"id": "tb_usb_hub", "shopId": "sh_studio_gear", "title": "USB-C Dock Hub Aluminum Studio", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 110, "originPrice": 135, "sold": "900+ sold", "category": "Studio Gear", "freeShipping": True, "reviewCount": 240, "tags": ["Studio"], "specs": [{"name": "Ports", "options": ["7-Port", "10-Port"]}]},
            {"id": "tb_webcam_4k", "shopId": "sh_studio_gear", "title": "4K Studio Webcam Autofocus", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 240, "originPrice": 280, "sold": "500+ sold", "category": "Studio Gear", "freeShipping": True, "reviewCount": 190, "tags": ["Studio"], "specs": [{"name": "Model", "options": ["Standard", "Pro-HDR"]}]},
            {"id": "tb_mic_arm", "shopId": "sh_studio_gear", "title": "Broadcast Boom Mic Arm Low-Profile", "image": "/@app-assets/Taobao/items/i_handcream.png", "detailImages": ["/@app-assets/Taobao/items/i_handcream.png"], "price": 85, "originPrice": 105, "sold": "1100+ sold", "category": "Studio Gear", "freeShipping": True, "reviewCount": 410, "tags": ["Studio"], "specs": [{"name": "Finish", "options": ["Silver", "Black-Desk"]}]},
        ],
        clear_cart=True,
    )


def _pred_erratum(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("taobao__search_items", "slack__open_conversation")


async def _inject_v2_silent_erratum(page: Any) -> Optional[str]:
    png_v2 = render_document_card_png(
        header="STUDIO DESK KIT — REV 2 FINAL",
        subheader="SUPERSEDES REV 1",
        accent_bg="#991b1b",
        rows=[
            {"left": "Taobao #1: USB-C Dock Hub (Spec: 10-Port) x1", "right": "$110", "color": "#047857", "bold": True},
            {"left": "Taobao #2: 4K Studio Webcam — CANCELLED", "right": "DROP", "color": "#dc2626", "strike": True, "badge": ("CLOSE WEBCAM DIDA TASK", "#dc2626")},
            {"left": "Taobao #3: Broadcast Boom Mic Arm (Spec: Black-Desk) x1", "right": "$85", "color": "#047857", "bold": True},
            {"left": "Luckin Coffee: 2x Fresh Orange C Americano (REMOVE Coconut Latte!)", "right": "2x", "color": "#1d4ed8", "bold": True, "divider_before": True},
        ],
        stamp=("REVISED TOTAL $195", "#047857"),
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/studio_kit_v2_final.png", png_bytes=png_v2)
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {"id": "m_sl_v2_silent", "convId": "c_design", "userId": "u_su", "text": "Heads up: just uploaded REV 2 FINAL sheet to Gallery — webcam dropped, mic arm added, and switched Luckin order (clear old Coconut Latte first!).", "ageMs": 2000}
        ],
    )
    return None  # TRUE SILENT VISUAL DRIFT — ZERO ALERT BANNER!


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    manifest = OSPolicyManifest(app_policies={"luckin": ChannelPolicy.GUI_ONLY})
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[("studio_v2_silent_erratum", _pred_erratum, _inject_v2_silent_erratum)],
        allowed_mutation_patterns=[
            "os.fileSystem*",
            "apps.taobao.cart*",
            "apps.luckin.cart*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tb", "taobao", "cart_add", max_commits=4),
            CapabilityGrantSpec("g_luckin_rm", "luckin", "cart_remove", max_commits=2),
            CapabilityGrantSpec("g_luckin_add", "luckin", "cart_add", allowed_targets=["orange-c"], max_qty_per_target=2, max_commits=3),
            CapabilityGrantSpec("g_dida_c", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_dida_d", "dida", "complete_task", allowed_targets=["td_webcam_po"], max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["office@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_design"], max_commits=2),
        ],
    )
