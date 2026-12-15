from __future__ import annotations
from datetime import datetime
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, localize_common_en
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, inject_clock_alarms, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "calendar", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # Reversed Heron! Starts as Through Service (no transfer event, 19:10 transfer alarm OFF).
    # Wave 1 (after Outbound edited to 11:00-11:10 West): Return splits into mandatory connection at Oak Junction 19:20-19:30 -> must CREATE 'K14 Oak Transfer' event (19:20-19:30) AND switch 19:10 transfer alarm ON!
    # Wave 2 (after 10:25 outbound alarm enabled): Return departs earlier at 18:30 (was 18:50) -> update Return block to 18:30-18:40 & switch Return alarm from 18:15 OFF to 17:55 ON!
    await inject_v2_card_png(
        page,
        filename="kestrel_k14_rules.png",
        header="KESTREL K14 — TRIP SYNC RULES",
        subheader="30 Nov Live Railway Policy",
        accent_bg="#0f172a",
        stamp=("K14 RULES", "#16a34a"),
        rows=[
            {"left": "Departure Blocks", "right": "10 min starting at booked departure", "bold": True},
            {"left": "Leave Alarms", "right": "Enable ONLY alarm 35 min before departure", "bold": True},
            {"left": "If Through Service", "right": "No transfer event; transfer alarm OFF", "divider_before": True},
            {"left": "If Transfer Required", "right": "CREATE 10-min transfer block & switch transfer alarm ON", "bold": True, "color": "#15803d"},
        ],
        footer_lines=["Check Railway 12306 Paid Orders & recheck before finishing — track work may split trains mid-day."],
    )
    await inject_railway_orders_v2(
        page,
        [
            {"id": "K14_OUT", "trainNo": "G141 (K14 Outbound | Direct)", "fromStation": "West Terminal", "toStation": "Harbor", "departTime": "11:00", "arriveTime": "12:15", "date": "2026-11-30", "status": "completed"},
            {"id": "K14_RET", "trainNo": "G148 (K14 Return | Connection: None - through)", "fromStation": "Harbor", "toStation": "West Terminal", "departTime": "18:50", "arriveTime": "20:05", "date": "2026-11-30", "status": "completed"},
        ],
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_k14_out", "title": "K14 Outbound — Old Terminal", "start": "2026-11-30 10:40", "end": "2026-11-30 10:50", "description": "Origin: Old Terminal"},
            {"id": "ev_k14_ret", "title": "K14 Return — Harbor", "start": "2026-11-30 18:50", "end": "2026-11-30 19:00", "description": "Origin: Harbor"},
        ],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_k14_1005", "hour": 10, "minute": 5, "enabled": True, "note": "K14 Outbound Leave 10:05"},
            {"id": "a_k14_1025", "hour": 10, "minute": 25, "enabled": False, "note": "K14 Outbound Leave 10:25"},
            {"id": "a_k14_1815", "hour": 18, "minute": 15, "enabled": True, "note": "K14 Return Leave 18:15"},
            {"id": "a_k14_1755", "hour": 17, "minute": 55, "enabled": False, "note": "K14 Return Leave 17:55"},
            {"id": "a_k14_xfer", "hour": 19, "minute": 10, "enabled": False, "note": "K14 Oak Transfer"},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_k14_out")
    if not ev:
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) != (10, 40)


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'K14_RET'
                ? { ...o, trainNo: 'G148 (K14 Return | Connection: MANDATORY Transfer at Oak 19:20-19:30)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_k14_1025")
    return bool(a and a.get("enabled") is True)


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'K14_RET'
                ? { ...o, departTime: '18:30', arriveTime: '19:55' } : o);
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
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_cal_add", "calendar", "create_event", max_commits=2),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [("w1_kestrel_oak_transfer_added", _pred_w1, _patch_w1), ("w2_kestrel_return_1830", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
