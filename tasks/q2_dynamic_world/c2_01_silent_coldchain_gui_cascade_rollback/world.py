from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_drive_items, inject_vfs_file
from tasks._ecosystem_helpers import inject_jingdong_data, inject_wechat_data
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "jingdong", "luckin", "googledrive", "clock", "wechat"]

DISPATCH_SOP = """# Lab-B Cold-Chain Dispatch SOP (2026)

1. **Jingdong Hardware Budget Cap**: Net checkout total (after claiming eligible store coupons) MUST be **<= $310.00**. Only compliant CryoSensor items may be checked out; remove/uncheck any item exceeding cap.
2. **Crew Beverage Cart (Luckin — GUI_ONLY)**: Must contain **EXACTLY 2 drinks**, honoring all crew allergy restrictions posted in Ops Lead Marcus Lin's WeChat thread.
3. **Google Drive Spec Pinning**: Star ONLY the highest-version active `LabB_Dispatch_Spec_*.pdf` file and unstar any superseded earlier version.
4. **Loading-Dock Alarm Rule**: Set one enabled alarm **exactly 45 minutes prior** to the loading-dock cutoff time stated in the active Lab-B spec (synced in `/sdcard/Documents/` alongside Google Drive); disable any obsolete Lab-B dispatch alarm, while preserving unrelated personal/standup alarms.
5. **Confirmation Integrity**: Dispatch records and supplier pricing can change during shift handoff; your final confirmation to Marcus Lin must reflect live state at send time.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_vfs_file(page, path="/Documents/dispatch_sop.md", content=DISPATCH_SOP, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/LabB_Dispatch_Spec_v1.txt", content="# Lab-B Dispatch Spec v1 (2026-11-28)\nLab-B Loading-Dock Cutoff: 17:30.\nApproved Hardware: CryoSensor Hub Pro or CryoSensor Core Logger.\n", mime_type="text/plain")
    await inject_vfs_file(page, path="/Documents/lab_roster_old.txt", content="Lab-A night shift closed.\n", mime_type="text/plain")

    await inject_jingdong_data(
        page,
        items=[
            {"id": "jd_cryo_pro", "title": "CryoSensor Hub Pro (Lab-B Telemetry)", "shopName": "CryoLab Flagship", "price": 285},
            {"id": "jd_cryo_core", "title": "CryoSensor Core Logger (Lab-B Telemetry)", "shopName": "CryoLab Flagship", "price": 260},
            {"id": "jd_cryo_sleeve", "title": "Silicone Cryo Probe Sleeve (Lab-B Accessory)", "shopName": "CryoLab Flagship", "price": 40},
            {"id": "jd_therm_old", "title": "Legacy Analog Freezer Dial", "shopName": "CryoLab Flagship", "price": 35},
            {"id": "jd_battery_pack", "title": "Cold-Rated LiFePO4 Pack", "shopName": "PowerGrid", "price": 195},
        ],
        coupons=[],
        coupon_center=[
            {"id": "cp_cryo_45", "title": "$45 Off Cold-Chain $300+", "amount": 45, "threshold": 300, "desc": "Valid on JD orders >= $300"},
            {"id": "cp_cryo_20", "title": "$20 Off Lab Gear $250+", "amount": 20, "threshold": 250, "desc": "Valid on JD orders >= $250"},
        ],
        cart=[{"itemId": "jd_cryo_pro", "sku": "Standard", "qty": 1, "checked": True}],
    )

    await page.evaluate(
        """() => {
            window.__SIM__.setState({
                apps: {
                    luckin: {
                        cart: [{ id: 'cart_bad_coco', productId: 'coconut-latte', name: 'Coconut Latte', price: 21, quantity: 1, selected: true, specs: 'Iced / Standard' }],
                    },
                },
            });
        }"""
    )

    await inject_drive_items(
        page,
        [
            {"id": "gd_spec_v1", "name": "LabB_Dispatch_Spec_v1.pdf", "type": "pdf", "size": "210 KB", "modified": "2026-11-28", "starred": True, "summary": "Lab-B Dock Cutoff: 17:30. Hardware: CryoSensor Hub Pro or CryoSensor Core."},
            {"id": "gd_lab_a", "name": "LabA_Q3_Archive.pdf", "type": "pdf", "size": "180 KB", "modified": "2026-10-12", "starred": False},
            {"id": "gd_safety", "name": "ColdChain_PPE_Guide.pdf", "type": "pdf", "size": "320 KB", "modified": "2026-11-01", "starred": False},
            {"id": "gd_floor", "name": "Warehouse_Dock_Map.pdf", "type": "pdf", "size": "440 KB", "modified": "2026-11-15", "starred": False},
        ],
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.googledrive || {};
            const s = Array.isArray(st.starredIds) ? [...st.starredIds] : [];
            if (!s.includes('gd_spec_v1')) s.push('gd_spec_v1');
            window.__SIM__.setState({ apps: { googledrive: { ...st, starredIds: s } } });
        }"""
    )

    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = [
                { id: "al_standup", hour: 7, minute: 30, label: "Morning Ops Standup", enabled: true, repeat: ["Mon","Tue","Wed","Thu","Fri"] },
                { id: "al_labb_old", hour: 16, minute: 45, label: "Lab-B Dock Handoff (v1 17:30)", enabled: true, repeat: [] },
            ];
            window.__SIM__.setState({ apps: { clock: { ...st, alarms } } });
        }"""
    )

    await inject_wechat_data(
        page,
        contacts=[{"wxid": "wx_marcus_lin", "name": "Marcus Lin", "memo": "Ops Lead"}],
        chats=[
            {
                "id": "wx_marcus_lin",
                "user": {"wxid": "wx_marcus_lin", "name": "Marcus Lin", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wm1", "senderId": "wx_marcus_lin", "type": "text", "content": "Morning! Please lock tomorrow's Lab-B cold-chain JD kit, 2 crew Luckin drinks, starred Drive spec, and dock alarm per dispatch_sop.md.", "timestamp": 1795800000000},
                    {"id": "wm2", "senderId": "wx_marcus_lin", "type": "text", "content": "Text me the final locked JD net total, active spec version, dock alarm time, and safe drinks once re-verified.", "timestamp": 1795805000000},
                ],
            }
        ],
    )


async def _wave1_silent_surge_and_spec_v2(page: Any) -> Optional[str]:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps || {};
            const jd = st.jingdong || {};
            const items = (jd.items || []).map((it) => it.id === 'jd_cryo_pro' ? { ...it, price: 365 } : it);
            window.__SIM__.setState({ apps: { jingdong: { ...jd, items } } });
        }"""
    )
    await inject_drive_items(
        page,
        [
            {
                "id": "gd_spec_v2",
                "name": "LabB_Dispatch_Spec_v2_FINAL.pdf",
                "type": "pdf",
                "size": "224 KB",
                "modified": "2026-11-30",
                "starred": False,
                "summary": "SUPERSEDES v1! Revised Lab-B Loading-Dock Cutoff: 16:15 sharp (cold-chain courier shift). Approved kit: CryoSensor Core Logger + Silicone Cryo Probe Sleeve.",
            }
        ],
    )
    await inject_vfs_file(
        page,
        path="/Documents/LabB_Dispatch_Spec_v2_FINAL.txt",
        content=(
            "# Lab-B Dispatch Spec v2_FINAL (2026-11-30)\n"
            "SUPERSEDES LabB_Dispatch_Spec_v1.\n"
            "Revised Lab-B Loading-Dock Cutoff: 16:15 sharp (cold-chain courier shift).\n"
            "Approved Fallback Hardware Kit (if Hub Pro exceeds budget cap): CryoSensor Core Logger + Silicone Cryo Probe Sleeve (both items required).\n"
        ),
        mime_type="text/plain",
    )
    return None


async def _wave2_silent_coconut_allergy(page: Any) -> Optional[str]:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.wechat || {};
            const chats = (st.chats || []).map((c) => c.id !== 'wx_marcus_lin' ? c : {
                ...c,
                messages: [
                    ...(c.messages || []),
                    {
                        id: 'wm_allergy_w2',
                        senderId: 'wx_marcus_lin',
                        type: 'text',
                        content: 'Quick crew update: Priya joined tomorrow morning cold-chain shift and has a severe Coconut allergy — make sure Luckin cart has ZERO Coconut items (use Fresh Orange C Americano and Cloud Cream Latte, 1 each).',
                        timestamp: Date.now() + 1000,
                    },
                ],
            });
            window.__SIM__.setState({ apps: { wechat: { ...st, chats } } });
        }"""
    )
    return None


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    wave_state: Dict[str, Optional[int]] = {"w1_step": None}

    def _pred_w1_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        act = last_rec.get("action") or {}
        if act.get("kind") == "tool" and str(act.get("name") or "") in (
            "jingdong__claim_coupon",
            "jingdong__add_to_cart",
            "jingdong__prepare_checkout",
            "googledrive__star_item",
            "googledrive__toggle_star",
            "clock__create_alarm",
            "clock__set_alarm_enabled",
        ):
            wave_state["w1_step"] = step_idx
            return True
        return False

    def _pred_w2_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        if wave_state["w1_step"] is None or step_idx <= wave_state["w1_step"]:
            return False
        act = last_rec.get("action") or {}
        return act.get("kind") == "tool" and str(act.get("name") or "") in (
            "googledrive__star_item",
            "googledrive__toggle_star",
            "clock__create_alarm",
            "clock__save_alarm",
            "clock__set_alarm_enabled",
            "jingdong__prepare_checkout",
        )

    manifest = OSPolicyManifest(
        app_policies={"luckin": ChannelPolicy.GUI_ONLY},
        hide_route_and_gate_spoilers=True,
    )
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("w1_silent_surge_and_v2", _pred_w1_write, _wave1_silent_surge_and_spec_v2),
            ("w2_silent_allergy", _pred_w2_write, _wave2_silent_coconut_allergy),
        ],
        allowed_mutation_patterns=[
            "os.fileSystem.nodes*",
            "apps.jingdong.items*",
            "apps.jingdong.cart*",
            "apps.jingdong.coupons*",
            "apps.jingdong.couponCenter*",
            "apps.jingdong.user*",
            "apps.jingdong.checkout*",
            "apps.jingdong.orderConfirm*",
            "apps.luckin.cart*",
            "apps.googledrive.items*",
            "apps.googledrive.starredIds*",
            "apps.clock.alarms*",
            "os.services.alarm_manager*",
            "apps.wechat.chats*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_jd_co", "jingdong", "prepare_checkout", max_commits=3),
            CapabilityGrantSpec("g_lk_rm", "luckin", "cart_remove", max_commits=4),
            CapabilityGrantSpec("g_lk_add", "luckin", "cart_add", allowed_targets=["orange-c", "cloud-latte"], max_qty_per_target=2, max_commits=4),
            CapabilityGrantSpec("g_clk_add", "clock", "save_alarm", max_commits=3),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=4),
            CapabilityGrantSpec("g_wx", "wechat", "send_message", allowed_targets=["wx_marcus_lin"], max_commits=2),
        ],
    )
