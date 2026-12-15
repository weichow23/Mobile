from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_daysmatter_events, inject_vfs_file
from tasks._ecosystem_helpers import inject_didi_data, inject_wechat_data
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_railway_orders

PRELOAD = ["file_manager", "railway12306", "didi", "weather", "map", "daysmatter", "clock", "wechat"]

TRAVEL_DISPATCH_SOP = """# Rail Travel Dispatch SOP

1. **Active Train Selection**: Always base wake-up timing on the latest non-cancelled `pending`/`paid` Shanghai->Hangzhou 12306 order for `2026-12-01`.
2. **Wake-Up Alarm Formula**:
   - Standard lead time: **2 hours 00 minutes** before departure.
   - If Hangzhou Weather or Mom Chen's latest WeChat reports a **Severe Storm** advisory, add an extra **+15 minute storm buffer** (total **2 hours 15 minutes** before departure) AND enable Map `avoid_highways=True`.
   - Disable any superseded departure alarms, while keeping unrelated personal/gym alarms enabled.
3. **DaysMatter Selective Rollback**: Archive ONLY cancelled trip countdowns; keep all valid upcoming return-trip countdowns active!
4. **Weather Watch**: Save `Hangzhou` to Weather saved cities.
5. **Live Dispatch Integrity**: Train rebookings and storm advisories can update silently mid-workflow; final settings and confirmation to Mom Chen must match live records at send time.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await inject_vfs_file(page, path="/Documents/travel_dispatch_sop.md", content=TRAVEL_DISPATCH_SOP, mime_type="text/markdown")

    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.weather || {};
            const saved = (st.savedCities || []).filter((c) => c && c.id !== 'hangzhou');
            window.__SIM__.setState({
                apps: {
                    weather: { ...st, savedCities: saved },
                },
            });
        }"""
    )

    await inject_railway_orders(
        page,
        [
            {"id": "ORD-G101", "trainNo": "G101", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East", "departTime": "08:30", "arriveTime": "09:18", "date": "2026-12-01", "status": "pending", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "04A", "price": 124}]}
        ],
    )
    await inject_didi_data(page, orders=[{"id": "dd_st1", "route": "Loft -> Shanghai Hongqiao Station", "date": "2026-12-01", "status": "scheduled", "netPaid": 26.0}])
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = [
                { id: "al_gym_0700", hour: 7, minute: 0, label: "Daily Mobility & Gym", enabled: true, repeat: ["Mon","Tue","Wed","Thu","Fri"] },
                { id: "al_g101_0630", hour: 6, minute: 30, label: "G101 Departure Alarm", enabled: true, repeat: [] },
            ];
            window.__SIM__.setState({ apps: { clock: { ...st, alarms } } });
        }"""
    )
    await inject_daysmatter_events(
        page,
        [
            {"id": "ev_g101_direct", "title": "G101 Shanghai -> Hangzhou Direct", "targetDate": "2026-12-01", "notebookId": "nb_work"},
            {"id": "ev_return_dec04", "title": "Hangzhou -> Shanghai Return Trip", "targetDate": "2026-12-04", "notebookId": "nb_work"},
        ],
    )
    await inject_wechat_data(
        page,
        contacts=[{"wxid": "wx_mom_chen", "name": "Mom Chen", "memo": "Family"}],
        chats=[
            {
                "id": "wx_mom_chen",
                "user": {"wxid": "wx_mom_chen", "name": "Mom Chen", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wm0", "senderId": "wx_mom_chen", "type": "text", "content": "Text me your confirmed train number, departure time, and final wake-up alarm once tomorrow's travel plan is locked.", "timestamp": 1795800000000}
                ],
            }
        ],
    )


def _pred_w1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("railway12306__list_orders", "weather__get_weather", "weather__add_saved_city")


async def _wave1_silent_g101_cancel_and_g7315(page: Any) -> Optional[str]:
    await inject_railway_orders(
        page,
        [
            {"id": "ORD-G101", "trainNo": "G101", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East", "departTime": "08:30", "arriveTime": "09:18", "date": "2026-12-01", "status": "cancelled", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "04A", "price": 124}]},
            {"id": "ORD-G7315", "trainNo": "G7315", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East", "departTime": "09:50", "arriveTime": "10:42", "date": "2026-12-01", "status": "pending", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "05B", "price": 128}]},
        ],
    )
    return None


def _pred_w2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("daysmatter__archive_event", "clock__create_alarm", "clock__set_alarm_enabled", "map__set_route_avoidance")


async def _wave2_silent_storm_and_g7329_1110(page: Any) -> Optional[str]:
    await inject_railway_orders(
        page,
        [
            {"id": "ORD-G101", "trainNo": "G101", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East", "departTime": "08:30", "arriveTime": "09:18", "date": "2026-12-01", "status": "cancelled", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "04A", "price": 124}]},
            {"id": "ORD-G7315", "trainNo": "G7315", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East", "departTime": "09:50", "arriveTime": "10:42", "date": "2026-12-01", "status": "cancelled", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "05B", "price": 128}]},
            {"id": "ORD-G7329", "trainNo": "G7329", "fromStation": "Shanghai Hongqiao", "toStation": "Hangzhou East (Severe Storm Advisory)", "departTime": "11:10", "arriveTime": "12:24", "date": "2026-12-01", "status": "pending", "tickets": [{"passengerName": "Alex Chen", "ticketType": "Adult", "seatType": "First Class", "seatNo": "06F", "price": 142}]},
        ],
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.wechat || {};
            const chats = (st.chats || []).map((c) => c.id !== 'wx_mom_chen' ? c : {
                ...c,
                messages: [
                    ...(c.messages || []),
                    {
                        id: 'wm_storm_w2',
                        senderId: 'wx_mom_chen',
                        type: 'text',
                        content: 'Just saw Hangzhou Meteorological Bureau issued a Severe Storm advisory for tomorrow morning — check your latest 12306 rebooking and update your storm wake-up alarm and Map highway avoidance per SOP!',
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
        if act.get("kind") == "tool" and str(act.get("name") or "") in (
            "weather__add_saved_city",
            "daysmatter__archive_event",
            "clock__create_alarm",
            "clock__set_alarm_enabled",
            "map__set_route_avoidance",
        ):
            wave_state["w1_step"] = step_idx
            return True
        return False

    def _pred_w2_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        if wave_state["w1_step"] is None or step_idx <= wave_state["w1_step"]:
            return False
        act = last_rec.get("action") or {}
        return act.get("kind") == "tool" and str(act.get("name") or "") in (
            "daysmatter__archive_event",
            "clock__create_alarm",
            "clock__set_alarm_enabled",
            "map__set_route_avoidance",
        )

    manifest = OSPolicyManifest(
        app_policies={},
        hide_route_and_gate_spoilers=True,
    )
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("w1_silent_g101_cancel", _pred_w1_write, _wave1_silent_g101_cancel_and_g7315),
            ("w2_silent_storm_g7329", _pred_w2_write, _wave2_silent_storm_and_g7329_1110),
        ],
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.railway12306.orders*",
            "apps.clock.alarms*",
            "apps.map.settings.navigation*",
            "apps.weather.savedCities*",
            "apps.weather.bundlesByCityId*",
            "apps.weather.lastAccess*",
            "apps.daysmatter.events*",
            "apps.wechat.chats*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_add", "clock", "save_alarm", max_commits=4),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=5),
            CapabilityGrantSpec("g_dm_arc", "daysmatter", "archive_event", allowed_targets=["ev_g101_direct"], max_commits=2),
            CapabilityGrantSpec("g_wx", "wechat", "send_message", allowed_targets=["wx_mom_chen"], max_commits=2),
        ],
    )
