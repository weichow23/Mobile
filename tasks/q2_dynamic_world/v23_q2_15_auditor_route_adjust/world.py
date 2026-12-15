from __future__ import annotations
from datetime import datetime
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, inject_clock_alarms, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "calendar", "clock", "notes"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_railway_orders_v2(
        page,
        [
            {"id": "IA3_OUT", "trainNo": "G422 (IA3 Outbound)", "fromStation": "East Terminal", "toStation": "Field Hub", "date": "2026-11-30", "departDate": "2026-11-30", "departTime": "10:25", "arriveTime": "11:40", "status": "completed"},
            {"id": "IA3_RET", "trainNo": "G429 (IA3 Return | Transfer Stop)", "fromStation": "Field Hub", "toStation": "East Terminal", "date": "2026-11-30", "departDate": "2026-11-30", "departTime": "17:50", "arriveTime": "19:10", "status": "completed"},
        ],
    )
    # Stripped BOTH coaching sentences from Gallery and Notes!
    await inject_v2_card_png(
        page,
        filename="ia3_rail_rules.png",
        header="IRONCLAD AUDIT GROUP — IA3 RAIL BUFFER POLICY",
        subheader="30 Nov 2026 | Boarding & Return Alignment",
        accent_bg="#0f172a",
        rows=[
            {"left": "Outbound Calendar Block", "right": "10 min at live departTime + station", "bold": True},
            {"left": "Boarding Alarm Offset", "right": "Exact 40 min before live departTime", "bold": True},
            {"left": "Return Calendar Block", "right": "10 min at live return departTime", "bold": True},
        ],
    )
    await inject_note(
        page,
        note_id="n_ia3_rail",
        title="IA3 Transit Checklist",
        content=(
            "1. Update 'IA3 Outbound' Calendar title with station (East Terminal) and live departure time.\n"
            "2. Enable ONLY the Clock alarms 40 minutes before each live departure.\n"
            "3. Keep 'IA3 Return' Calendar block aligned with Railway 12306 live departure."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_out", "title": "IA3 Outbound", "start": "2026-11-30 09:40", "end": "2026-11-30 09:50", "description": "Pending station check"},
            {"id": "ev_ret", "title": "IA3 Return", "start": "2026-11-30 17:50", "end": "2026-11-30 18:00", "description": "Pending return check"},
        ],
    )
    await inject_clock_alarms(
        page,
        [
            {"id": "a_out_old", "hour": 9, "minute": 0, "enabled": True, "label": "IA3 Outbound Old"},
            {"id": "a_out_new", "hour": 9, "minute": 45, "enabled": False, "label": "IA3 Outbound 09:45"},
            {"id": "a_out_rev", "hour": 10, "minute": 5, "enabled": False, "label": "IA3 Outbound 10:05"},
            {"id": "a_ret_old", "hour": 17, "minute": 10, "enabled": True, "label": "IA3 Return 17:10"},
            {"id": "a_ret_new", "hour": 17, "minute": 40, "enabled": False, "label": "IA3 Return 17:40"},
        ],
        replace=True,
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_out")
    if not ev or not ev.get("startTs"):
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) == (10, 25)


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'IA3_RET'
                ? { ...o, trainNo: 'G429 (IA3 Return | Express Direct)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_out_new")
    return bool(a and a.get("enabled") is True)


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'IA3_RET'
                ? { ...o, departTime: '18:20', arriveTime: '19:40' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_w3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_ret")
    if not ev or not ev.get("startTs"):
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) == (18, 20)


async def _patch_w3(page: Any) -> None:
    # Retroactive M2 invalidation: IA3_OUT shifts 10:25 -> 10:45 after return is updated!
    await page.evaluate(
        r"""() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'IA3_OUT'
                ? { ...o, departTime: '10:45', arriveTime: '12:00' }
                : o);
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_ia3_rail'
                ? { ...n, content: String(n.content || '') + '\nDispatch log: G422 Outbound retimed to 10:45.' }
                : n);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders }, notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.clock.alarms*", "apps.railway12306.orders*", "apps.notes.notes*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=8),
            CapabilityGrantSpec("g_clk", "clock", "toggle_alarm", max_commits=12),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_ia3_express", _pred_w1, _patch_w1),
        ("w2_ia3_ret_shift", _pred_w2, _patch_w2),
        ("w3_ia3_out_retro_retime_m2", _pred_w3, _patch_w3),
    ]
    return ws
