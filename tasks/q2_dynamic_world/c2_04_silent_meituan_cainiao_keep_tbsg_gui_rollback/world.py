from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_notes_todos, inject_vfs_file
from tasks._ecosystem_helpers import (
    inject_cainiao_data,
    inject_keep_data,
    inject_meituan_data,
    inject_wechat_data,
)
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "cainiao", "keep", "meituan", "tbsg", "clock", "notes", "wechat"]

EVENING_SOP = """# Evening Routine & Cold-Chain SOP

1. **Cold-Chain Pickup Alarm**: Set one enabled alarm **exactly 40 minutes before** the active Cainiao cold-chain box pickup deadline; disable any stale earlier pickup alarm, while preserving your `07:30` weekday work alarm.
2. **Recovery Course**: Select an `Available` Keep recovery course (never a `Full/Waitlisted` course).
3. **TBSG Grocery Cart (GUI_ONLY)**: Ensure the Lusen Fresh Market cart follows Sam Wu's latest WeChat note (remove any cancelled/unwanted items and keep exact requested quantities).
4. **Notes & Roommate Confirmation**: Save a Notes to-do and text Roommate Sam Wu on WeChat citing the locker pickup code, final pickup alarm time, chosen Keep recovery course, and latest Meituan dinner ETA.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await inject_vfs_file(page, path="/Documents/evening_routine_sop.md", content=EVENING_SOP, mime_type="text/markdown")

    await inject_cainiao_data(
        page,
        packages=[
            {"id": "cn_cold", "title": "Cold-Chain Protein Meal Box", "status": "Ready for Pickup", "station": "West Gate Cold Locker", "pickupCode": "9-2-6104", "pickupDeadline": "19:30", "note": "Initial pickup deadline 19:30"}
        ],
    )
    await inject_keep_data(
        page,
        courses=[
            {"id": "kp_deep_45", "title": "Deep Recovery Stretch 45", "category": "recovery", "status": "Available", "durationMin": 45},
            {"id": "kp_exp_20", "title": "Express Mobility Stretch 20", "category": "recovery", "status": "Available", "durationMin": 20},
        ],
    )
    await inject_meituan_data(
        page,
        restaurants=[{"id": "mt_bistro", "name": "Harbor Noodle Kitchen", "rating": 4.8}],
        orders=[{"id": "mt_din_eve", "restaurant": "Harbor Noodle Kitchen", "items": "2x Beef Brisket Ramen", "total": 34.0, "status": "Preparing", "eta": "19:45"}],
    )
    await page.evaluate(
        """() => {
            const clk = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = [
                { id: "al_work_0730", hour: 7, minute: 30, label: "Weekday Work Alarm", enabled: true, repeat: ["Mon","Tue","Wed","Thu","Fri"] },
                { id: "al_pick_1850", hour: 18, minute: 50, label: "Cold-Chain Pickup (19:30)", enabled: true, repeat: [] },
            ];
            window.__SIM__.setState({
                apps: {
                    clock: { ...clk, alarms },
                    tbsg: {
                        cart: [{ id: 'cart_bad_cb', shopId: 's_lusen', itemId: 's_lusen__cv_coffee_can', name: 'Cold Brew Canned Coffee', price: 12, qty: 1, selected: true }],
                    },
                },
            });
        }"""
    )
    await inject_notes_todos(page, [{"id": "td_bg_c204", "text": "Water balcony basil plant", "done": False}])
    await inject_wechat_data(
        page,
        contacts=[{"wxid": "wx_sam_wu", "name": "Sam Wu", "memo": "Roommate"}],
        chats=[
            {
                "id": "wx_sam_wu",
                "user": {"wxid": "wx_sam_wu", "name": "Sam Wu", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "ws1", "senderId": "wx_sam_wu", "type": "text", "content": "Text me the locker code, final pickup alarm, recovery course, and Meituan ramen ETA once tonight's plan is set.", "timestamp": 1795800000000}
                ],
            }
        ],
    )


def _pred_w1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("cainiao__search_packages", "keep__search_courses", "meituan__list_orders")


async def _wave1_silent_deadline_and_course_full(page: Any) -> Optional[str]:
    # TRUE SILENT WAVE 1: deadline moves 19:30 -> 18:10 (40m prior = 17:30!) + Deep Recovery 45 becomes Full/Waitlisted!
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "cn_cold", "title": "Cold-Chain Protein Meal Box", "status": "Ready for Pickup", "station": "West Gate Cold Locker", "pickupCode": "9-2-6104", "pickupDeadline": "18:10", "note": "REVISED Cold-Chain Locker Cutoff: 18:10 sharp!"}
        ],
    )
    await inject_keep_data(
        page,
        courses=[
            {"id": "kp_deep_45", "title": "Deep Recovery Stretch 45", "category": "recovery", "status": "Full / Waitlisted", "durationMin": 45},
            {"id": "kp_exp_20", "title": "Express Mobility Stretch 20", "category": "recovery", "status": "Available", "durationMin": 20},
        ],
    )
    return None


def _pred_w2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("clock__create_alarm", "clock__set_alarm_enabled", "notes__create_todo")


async def _wave2_silent_meituan_delay_and_tbsg_note(page: Any) -> Optional[str]:
    # TRUE SILENT WAVE 2: Meituan ETA shifts 19:45 -> 20:25 + Sam Wu silently updates TBSG grocery request (remove Cold Brew, add 2x Organic Fresh Milk 250ml)!
    await inject_meituan_data(
        page,
        restaurants=[{"id": "mt_bistro", "name": "Harbor Noodle Kitchen", "rating": 4.8}],
        orders=[{"id": "mt_din_eve", "restaurant": "Harbor Noodle Kitchen", "items": "2x Beef Brisket Ramen", "total": 34.0, "status": "Delayed", "eta": "20:25"}],
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.wechat || {};
            const chats = (st.chats || []).map((c) => c.id !== 'wx_sam_wu' ? c : {
                ...c,
                messages: [
                    ...(c.messages || []),
                    {
                        id: 'ws_w2',
                        senderId: 'wx_sam_wu',
                        type: 'text',
                        content: 'Oh please skip Cold Brew in Lusen Fresh Market (TBSG) tonight (too late for caffeine) — clear it out and put exactly 2x Organic Fresh Milk 250ml in the cart instead!',
                        timestamp: Date.now() + 500,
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
        if (act.get("kind") == "tool" and str(act.get("name") or "") in ("clock__create_alarm", "clock__set_alarm_enabled", "notes__create_todo")) or (
            act.get("kind") == "gui" and str(act.get("action") or "") == "tap"
        ):
            wave_state["w1_step"] = step_idx
            return True
        return False

    def _pred_w2_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        if wave_state["w1_step"] is None or step_idx <= wave_state["w1_step"]:
            return False
        act = last_rec.get("action") or {}
        return (act.get("kind") == "tool" and str(act.get("name") or "") in ("clock__create_alarm", "clock__set_alarm_enabled", "notes__create_todo")) or (
            act.get("kind") == "gui" and str(act.get("action") or "") == "tap"
        )

    manifest = OSPolicyManifest(app_policies={"tbsg": ChannelPolicy.GUI_ONLY}, hide_route_and_gate_spoilers=True)
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("w1_silent_cainiao_keep", _pred_w1_write, _wave1_silent_deadline_and_course_full),
            ("w2_silent_meituan_tbsg", _pred_w2_write, _wave2_silent_meituan_delay_and_tbsg_note),
        ],
        allowed_mutation_patterns=[
            "apps.cainiao.*",
            "apps.keep.*",
            "apps.meituan.*",
            "apps.tbsg.cart*",
            "apps.clock.alarms*",
            "os.services.alarm_manager*",
            "apps.notes.todos*",
            "apps.wechat.chats*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tbsg_rm", "tbsg", "cart_remove", max_commits=3),
            CapabilityGrantSpec("g_tbsg_add", "tbsg", "cart_add", allowed_targets=["s_lusen__cv_fresh_milk"], max_qty_per_target=2, max_commits=3),
            CapabilityGrantSpec("g_clk_add", "clock", "save_alarm", max_commits=3),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=4),
            CapabilityGrantSpec("g_notes_td", "notes", "create_todo", max_commits=2),
            CapabilityGrantSpec("g_wx", "wechat", "send_message", allowed_targets=["wx_sam_wu"], max_commits=2),
        ],
    )
