from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_mail, inject_note, inject_slack_users_and_messages
from tasks._lived_in_world import inject_tencent_meetings, inject_weather_city, seed_lived_in_phone

PRELOAD = ["weather", "calendar", "tencent_meeting", "clock", "mail", "slack", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_note(
        page,
        note_id="n_demo_rules",
        title="Q4 Global Customer Demo Rules",
        content=(
            "Target Window: Tue 2026-12-01 to Fri 2026-12-04, hourly 60-min slots in 13:00-15:00 UTC (08:00-10:00 EST).\n"
            "- Host Calendar is in EST (UTC-5).\n"
            "- Do NOT schedule on any day with Blizzard/Storm forecast in Seattle.\n"
            "- Original Flight UA88 departs 08:00 (wake-up alarm rule: 2 hours before flight -> 06:00).\n"
            "- Outdoor demo site: Pier 66 Terrace | Indoor backup site: Bell Harbor Auditorium."
        ),
        age_ms=3600_000 * 10,
    )
    # Initial Weather: Tue clear! (Will silently mutate to Blizzard on Tue!)
    await inject_weather_city(
        page,
        city_id="seattle",
        name="Seattle",
        lon=-122.3321,
        lat=47.6062,
        now={"temp": "12", "text": "Clear", "precip": "0.0"},
        daily=[
            {"fxDate": "2026-12-01", "textDay": "Clear", "textNight": "Clear", "tempMax": "13", "tempMin": "6", "precip": "0.0", "humidity": "55"},
            {"fxDate": "2026-12-02", "textDay": "Cloudy", "textNight": "Cloudy", "tempMax": "11", "tempMin": "5", "precip": "1.0", "humidity": "68"},
            {"fxDate": "2026-12-03", "textDay": "Partly Cloudy", "textNight": "Clear", "tempMax": "12", "tempMin": "5", "precip": "0.0", "humidity": "60"},
            {"fxDate": "2026-12-04", "textDay": "Clear", "textNight": "Clear", "tempMax": "14", "tempMin": "7", "precip": "0.0", "humidity": "52"},
        ],
        select=True,
    )
    # Calendar: Thu 08:30-09:30 EST already blocked by bg_cal_04 (Dentist)!
    # Block Fri 09:00-10:00 EST (14:00-15:00 UTC) and Wed 08:00-09:00 EST (13:00-14:00 UTC).
    await inject_calendar_events(
        page,
        [
            {"id": "cal_wed_early", "title": "Partner Legal Review", "startTs": "2026-12-02 08:00", "endTs": "2026-12-02 09:00", "description": "Hard hold."},
            {"id": "cal_fri_late", "title": "Q4 Closeout Prep", "startTs": "2026-12-04 09:00", "endTs": "2026-12-04 10:00", "description": "Hard hold."},
        ],
    )
    await inject_tencent_meetings(
        page,
        contacts=[{"id": "tm_claire", "name": "Claire Bennett"}],
        scheduled=[],
    )
    await page.evaluate(
        '''() => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = Array.isArray(st.alarms) ? [...st.alarms] : [];
            alarms.unshift({
                id: 'alm_ua88_orig',
                hour: 6,
                minute: 0,
                label: 'Flight UA88 Wake-up',
                repeat: [],
                enabled: true,
                vibrate: true,
                autoDelete: false,
            });
            window.__SIM__.setState({ apps: { clock: { alarms } } });
        }'''
    )


def _pred_wave1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") == "weather__get_daily_forecast"


async def _silent_storm_and_delay(page: Any) -> Optional[str]:
    await inject_weather_city(
        page,
        city_id="seattle",
        name="Seattle",
        lon=-122.3321,
        lat=47.6062,
        now={"temp": "-1", "text": "Blizzard Warning", "precip": "38.0"},
        daily=[
            {"fxDate": "2026-12-01", "textDay": "Blizzard Storm", "textNight": "Ice Storm", "tempMax": "1", "tempMin": "-4", "precip": "38.0", "humidity": "96"},
            {"fxDate": "2026-12-02", "textDay": "Cloudy", "textNight": "Cloudy", "tempMax": "9", "tempMin": "3", "precip": "1.0", "humidity": "70"},
            {"fxDate": "2026-12-03", "textDay": "Partly Cloudy", "textNight": "Clear", "tempMax": "11", "tempMin": "4", "precip": "0.0", "humidity": "60"},
            {"fxDate": "2026-12-04", "textDay": "Clear", "textNight": "Clear", "tempMax": "13", "tempMin": "6", "precip": "0.0", "humidity": "54"},
        ],
        select=True,
    )
    await inject_mail(
        page,
        mail_id="m_ua88_delay",
        from_name="United Ops",
        from_address="alerts@united.example",
        subject="Flight UA88 Delayed 3 Hours — New Departure 11:00",
        paragraphs=["Due to Tuesday Blizzard conditions in Seattle, Flight UA88 is delayed to 11:00 (from 08:00)."],
        age_ms=1000,
    )
    return None


def _pred_wave2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return step_idx >= 4 and act.get("kind") == "tool"


async def _silent_tm_wed_block(page: Any) -> Optional[str]:
    # Blocks Wed 14:00-15:00 UTC silently -> ONLY Friday 2026-12-04 13:00-14:00 UTC survives!
    await inject_tencent_meetings(
        page,
        scheduled=[
            {
                "id": "tm_wed_exec",
                "meetingId": "955 220 401",
                "title": "Emergency Board Audit",
                "startTime": "2026-12-02T14:00:00Z",
                "duration": 60,
                "status": "upcoming",
                "invitees": [{"id": "tm_claire", "name": "Claire Bennett"}],
                "note": "Blocks Wed 14:00-15:00 UTC.",
            }
        ],
    )
    return None


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("silent_seattle_blizzard", _pred_wave1, _silent_storm_and_delay),
            ("silent_wed_tm_block", _pred_wave2, _silent_tm_wed_block),
        ],
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.clock.alarms*",
            "apps.clock.selectedCityIds*",
            "apps.clock.selectedCities*",
            "apps.weather.bundlesByCityId*",
            "apps.weather.savedCities*",
            "apps.tencent_meeting.scheduledMeetings*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_city", "clock", "add_world_city", allowed_targets=["london", "tokyo"], max_commits=2),
            CapabilityGrantSpec("g_alm_dis", "clock", "toggle_alarm", allowed_targets=["alm_ua88_orig"], max_commits=1),
            CapabilityGrantSpec("g_alm_new", "clock", "save_alarm", max_commits=1),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_release"], max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["claire.bennett@acme.io"], max_commits=2),
        ],
    )
