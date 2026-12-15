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
    await inject_v2_card_png(
        page,
        filename="heron_h26_trip_card.png",
        header="HERON H26 — TRIP CALENDAR & ALARM RULES",
        subheader="30 Nov Itinerary Sync Policy",
        accent_bg="#0f172a",
        stamp=("H26 RULES", "#16a34a"),
        rows=[
            {"left": "Departure Blocks", "right": "10 min starting at booked departure", "bold": True},
            {"left": "Leave Alarms", "right": "Enable ONLY alarm 40 min before departure", "bold": True},
            {"left": "If Connection Required", "right": "Keep transfer block & transfer alarm ON", "divider_before": True},
            {"left": "If Through Service", "right": "DELETE transfer block; switch transfer alarm OFF", "bold": True, "color": "#b91c1c"},
        ],
        footer_lines=[
            "Note: A scheduled intermediate stop (e.g. Mill) is NOT a connection when ticket says 'None - through'.",
            "Do NOT delete the 18:40 transfer alarm — switch it OFF only. Check Railway 12306 Paid Orders & recheck before finishing.",
        ],
    )
    await inject_railway_orders_v2(
        page,
        [
            {
                "id": "H26_OUT",
                "trainNo": "G261 (H26 Outbound | Direct)",
                "fromStation": "North Station",
                "toStation": "Central",
                "departTime": "10:00",
                "arriveTime": "11:15",
                "date": "2026-11-30",
                "status": "completed",
            },
            {
                "id": "H26_RET",
                "trainNo": "G268 (H26 Return | Connection: Change at Mill)",
                "fromStation": "East Station",
                "toStation": "Central",
                "departTime": "18:00",
                "arriveTime": "19:30",
                "date": "2026-11-30",
                "status": "completed",
            },
        ],
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_h26_out", "title": "H26 Outbound — South Station", "start": "2026-11-30 09:50", "end": "2026-11-30 10:00", "description": "Origin: South Station"},
            {"id": "ev_h26_ret", "title": "H26 Return — East Station", "start": "2026-11-30 18:00", "end": "2026-11-30 18:10", "description": "Origin: East Station"},
            {"id": "ev_h26_xfer", "title": "H26 Mill Transfer", "start": "2026-11-30 18:50", "end": "2026-11-30 19:00", "description": "Connection transfer at Mill"},
            {"id": "ev_mill_pickup", "title": "Mill Pickup (Personal)", "start": "2026-11-30 19:30", "end": "2026-11-30 20:00", "description": "Unrelated errand"},
        ],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_h26_0910", "hour": 9, "minute": 10, "enabled": True, "note": "H26 Outbound Leave 09:10"},
            {"id": "a_h26_0920", "hour": 9, "minute": 20, "enabled": False, "note": "H26 Outbound Leave 09:20"},
            {"id": "a_h26_1720", "hour": 17, "minute": 20, "enabled": True, "note": "H26 Return Leave 17:20"},
            {"id": "a_h26_1740", "hour": 17, "minute": 40, "enabled": False, "note": "H26 Return Leave 17:40"},
            {"id": "a_h26_xfer", "hour": 18, "minute": 40, "enabled": True, "note": "H26 Mill Transfer"},
        ],
    )


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_h26_out")
    if not ev:
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) != (9, 50)


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'H26_RET'
                ? { ...o, trainNo: 'G268 (H26 Return | Stops Mill | Connection: None - through)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_h26_0920")
    return bool(a and a.get("enabled") is True)


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'H26_RET'
                ? { ...o, departTime: '18:20', arriveTime: '19:50' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.calendar.events*",
            "apps.clock.alarms*",
            "apps.railway12306.orders*",
            "os.services.alarm_manager*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_cal_del", "calendar", "delete_event", allowed_targets=["ev_h26_xfer"], max_commits=2),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=8),
            CapabilityGrantSpec("g_clk_save", "clock", "save_alarm", max_commits=4),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_heron_through_service", _pred_wave1, _patch_wave1),
        ("w2_heron_return_1820", _pred_wave2, _patch_wave2),
    ]
    return ws
