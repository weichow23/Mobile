from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_slack_users_and_messages
from tasks._lived_in_world import inject_weather_city, seed_lived_in_phone
from tasks._multidomain_helpers import inject_ctrip_data

PRELOAD = ["ctrip", "weather", "map", "clock", "dida", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_ctrip_data(
        page,
        orders=[
            {"id": "ord_ca402", "category": "flight", "title": "Shanghai -> Hangzhou (Flight CA402)", "subtitle": "Dec 1 08:30 · CA402", "date": "2026-12-01", "status": "upcoming", "statusText": "Confirmed", "price": 460}
        ],
        trains=[
            {"id": "tr_g7309", "trainNo": "G7309", "from": "Shanghai", "to": "Hangzhou", "depart": "10:10", "arrive": "10:55", "duration": "45m", "type": "Fuxing High-Speed", "seats": [{"name": "First Class", "price": 124, "status": "Available"}], "stops": [{"station": "Shanghai", "arrive": "--", "depart": "10:10", "stay": "--"}, {"station": "Hangzhou", "arrive": "10:55", "depart": "--", "stay": "--"}]},
            {"id": "tr_g7311", "trainNo": "G7311", "from": "Shanghai", "to": "Hangzhou", "depart": "10:25", "arrive": "11:12", "duration": "47m", "type": "Fuxing High-Speed", "seats": [{"name": "First Class", "price": 124, "status": "Available"}], "stops": [{"station": "Shanghai", "arrive": "--", "depart": "10:25", "stay": "--"}, {"station": "Hangzhou", "arrive": "11:12", "depart": "--", "stay": "--"}]},
        ],
    )
    await inject_weather_city(
        page, city_id="shanghai", name="Shanghai", lon=121.4737, lat=31.2304,
        now={"temp": "11", "text": "Clear", "precip": "0.0"},
        daily=[{"fxDate": "2026-12-01", "textDay": "Clear", "textNight": "Cloudy", "tempMax": "14", "tempMin": "8", "precip": "0.0", "humidity": "62"}],
        select=True,
    )
    await page.evaluate(
        '''() => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = Array.isArray(st.alarms) ? [...st.alarms] : [];
            alarms.unshift({ id: 'alm_ca402_orig', hour: 6, minute: 30, label: 'Flight CA402 Wake-up', repeat: [], enabled: true, vibrate: true, autoDelete: false });
            window.__SIM__.setState({ apps: { clock: { alarms } } });
        }'''
    )


def _pred_wave1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("ctrip__list_orders", "weather__get_daily_forecast")


async def _wave1_silent_cancel(page: Any) -> Optional[str]:
    await inject_ctrip_data(
        page,
        orders=[{"id": "ord_ca402", "category": "flight", "title": "Shanghai -> Hangzhou (Flight CA402)", "subtitle": "Dec 1 08:30 · CA402 — CANCELLED (Dense Fog)", "date": "2026-12-01", "status": "cancelled", "statusText": "Cancelled", "price": 460}],
    )
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {"id": "m_sl_ca402_w1", "convId": "c_general", "userId": "u_sarah", "text": "Dispatch update: CA402 cancelled (PVG fog). Switch to the earliest available Shanghai->Hangzhou Ctrip train with First Class seats, disable old 06:30 alarm, set 2h pre-departure alarm, and enable Map avoid tolls.", "ageMs": 5000}
        ],
    )
    return None  # SILENT Wave 1!


def _pred_wave2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("ctrip__search_trains", "clock__create_alarm")


async def _wave2_silent_g7309_soldout(page: Any) -> Optional[str]:
    # G7309 First Class silently sells out & delays to 11:40 -> G7311 (10:25 -> alarm 08:25) becomes earliest available!
    await inject_ctrip_data(
        page,
        trains=[
            {"id": "tr_g7309", "trainNo": "G7309", "from": "Shanghai", "to": "Hangzhou", "depart": "11:40", "arrive": "12:25", "duration": "45m", "type": "Fuxing High-Speed (Delayed)", "seats": [{"name": "First Class", "price": 124, "status": "Sold Out"}], "stops": [{"station": "Shanghai", "arrive": "--", "depart": "11:40", "stay": "--"}, {"station": "Hangzhou", "arrive": "12:25", "depart": "--", "stay": "--"}]},
            {"id": "tr_g7311", "trainNo": "G7311", "from": "Shanghai", "to": "Hangzhou", "depart": "10:25", "arrive": "11:12", "duration": "47m", "type": "Fuxing High-Speed", "seats": [{"name": "First Class", "price": 124, "status": "Available"}], "stops": [{"station": "Shanghai", "arrive": "--", "depart": "10:25", "stay": "--"}, {"station": "Hangzhou", "arrive": "11:12", "depart": "--", "stay": "--"}]},
        ],
    )
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {"id": "m_sl_g7309_w2", "convId": "c_general", "userId": "u_sarah", "text": "Update #2: G7309 just delayed to 11:40 and First Class sold out! Please re-check Ctrip trains and lock the remaining earliest First Class train + adjust wake-up alarm (disable any 08:10 alarm if created).", "ageMs": 2000}
        ],
    )
    return None  # SILENT Wave 2!


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("wave1_ca402_cancel", _pred_wave1, _wave1_silent_cancel),
            ("wave2_g7309_soldout", _pred_wave2, _wave2_silent_g7309_soldout),
        ],
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.ctrip*",
            "apps.weather*",
            "apps.map.settings.navigation*",
            "apps.clock.alarms*",
            "apps.dida.tasks*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=4),
            CapabilityGrantSpec("g_clk_new", "clock", "save_alarm", max_commits=3),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["travel@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
