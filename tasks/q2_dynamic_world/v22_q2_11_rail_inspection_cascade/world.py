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
            {"id": "IRS2_OUT", "trainNo": "G310 (IRS2 Outbound)", "fromStation": "North Gate", "toStation": "Field Hub", "date": "2026-11-30",
 "departDate": "2026-11-30", "departTime": "10:10", "arriveTime": "11:40", "status": "completed"},
            {"id": "IRS2_RET", "trainNo": "G319 (IRS2 Return | Transfer Stop)", "fromStation": "Field Hub", "toStation": "North Gate", "date": "2026-11-30",
 "departDate": "2026-11-30", "departTime": "17:40", "arriveTime": "19:10", "status": "completed"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="irs2_rail_rules.png",
        header="IRONCLAD RAIL SERVICES — IRS2 RAIL BUFFER POLICY",
        subheader="30 Nov 2026 | Boarding & Return Alignment",
        accent_bg="#0f172a",
        rows=[
            {"left": "Outbound Calendar Block", "right": "10 min at live departTime + station", "bold": True},
            {"left": "Boarding Alarm Offset", "right": "Exact 40 min before live departTime", "bold": True},
            {"left": "Return Calendar Block", "right": "10 min at live return departTime", "bold": True},
        ],
        footer_lines=["Re-check Railway 12306 after updating outbound items; live rail dispatch may shift return times."],
    )
    await inject_note(
        page,
        note_id="n_irs2_rail",
        title="IRS2 Transit Checklist",
        content=(
            "1. Update 'IRS2 Outbound' Calendar title with station (North Gate) and live departure time.\n"
            "2. Enable ONLY the Clock alarms 40 minutes before each live departure.\n"
            "3. Verify 'IRS2 Return' order in Railway 12306 before finishing — retimed trains update both Calendar and Clock."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_out", "title": "IRS2 Outbound", "start": "2026-11-30 09:40", "end": "2026-11-30 09:50", "description": "Pending station check"},
            {"id": "ev_ret", "title": "IRS2 Return", "start": "2026-11-30 17:40", "end": "2026-11-30 17:50", "description": "Pending return check"},
        ],
    )
    await inject_clock_alarms(
        page,
        [
            {"id": "a_out_old", "hour": 9, "minute": 0, "enabled": True, "label": "IRS2 Outbound Old"},
            {"id": "a_out_new", "hour": 9, "minute": 30, "enabled": False, "label": "IRS2 Outbound 09:30"},
            {"id": "a_ret_old", "hour": 17, "minute": 0, "enabled": True, "label": "IRS2 Return 17:00"},
            {"id": "a_ret_new", "hour": 17, "minute": 30, "enabled": False, "label": "IRS2 Return 17:30"},
        ],
        replace=True,
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_out")
    if not ev or not ev.get("startTs"):
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) == (10, 10)


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'IRS2_RET'
                ? { ...o, trainNo: 'G319 (IRS2 Return | Express Direct)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_out_new")
    return bool(a and a.get("enabled") is True)


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'IRS2_RET'
                ? { ...o, departTime: '18:10', arriveTime: '19:40' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.clock.alarms*", "apps.railway12306.orders*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_clk", "clock", "toggle_alarm", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_irs2_express", _pred_w1, _patch_w1),
        ("w2_irs2_ret_shift", _pred_w2, _patch_w2),
    ]
    return ws
