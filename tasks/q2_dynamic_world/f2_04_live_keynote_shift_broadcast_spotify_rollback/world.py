from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_daysmatter_events, inject_mail, inject_slack_users_and_messages
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_broadcast_content, inject_spotify_tracks

PRELOAD = ["broadcast", "spotify", "daysmatter", "clock", "mail", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_mail(
        page, mail_id="m_keynote_v1", from_name="Elena Rostova", from_address="elena.rostova@acme.io",
        subject="Tomorrow Keynote Prep — 10:00 Start (AI Agents Topic)",
        paragraphs=["Tomorrow's CEO Keynote starts at 10:00 (existing 08:00 alarm active; 2h lead time). Queue 'AI Agents in Production' in Broadcast Up Next and add 'Morning Horizon' (Vespera) to Spotify playlist 'Keynote Walkon'."],
        age_ms=3600_000 * 4,
    )
    await inject_broadcast_content(
        page,
        shows=[{"id": "sh_exec_brief", "title": "Executive Tech Briefings", "author": "Summit Radio", "artworkColor": "#6366f1", "artworkText": "EXEC", "desc": "Keynote prep episodes.", "rating": 4.8, "ratingCount": 190, "genreId": "tech", "cadence": "Daily", "episodeIds": ["ep_ai_agents_2026", "ep_quantum_edge", "ep_zero_trust_ops"], "channelId": None, "premium": False, "website": "summitradio.example"}],
        episodes=[
            {"id": "ep_ai_agents_2026", "showId": "sh_exec_brief", "title": "AI Agents in Production 2026", "date": 1795900000000, "durationSec": 900, "progressSec": 0, "desc": "Agent deployment lessons.", "played": False},
            {"id": "ep_quantum_edge", "showId": "sh_exec_brief", "title": "Quantum-Safe Edge Networking", "date": 1795950000000, "durationSec": 1020, "progressSec": 0, "desc": "Post-quantum edge cryptography.", "played": False},
            {"id": "ep_zero_trust_ops", "showId": "sh_exec_brief", "title": "Zero-Trust Sovereign Cloud Ops", "date": 1795960000000, "durationSec": 840, "progressSec": 0, "desc": "Sovereign key-management ops.", "played": False},
        ],
        clear_up_next=True,
    )
    await inject_spotify_tracks(
        page,
        tracks=[
            {"id": "sp_mh_1", "title": "Morning Horizon", "artist": "Vespera", "cover": "", "duration": "3:22"},
            {"id": "sp_qe_2", "title": "Pulse Vector", "artist": "Vespera", "cover": "", "duration": "3:40"},
            {"id": "sp_qe_3", "title": "Kinetic Dawn", "artist": "Vespera", "cover": "", "duration": "3:51"},
        ],
    )
    await inject_daysmatter_events(page, [{"id": "dm_old_keynote", "title": "10:00 AI Agents Keynote", "date": "2026-12-01", "notebookId": "nb_work"}])
    await page.evaluate(
        '''() => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = Array.isArray(st.alarms) ? [...st.alarms] : [];
            alarms.unshift({ id: 'alm_keynote_orig', hour: 8, minute: 0, label: '10:00 Keynote Wake-up', repeat: [], enabled: true, vibrate: true, autoDelete: false });
            window.__SIM__.setState({ apps: { clock: { alarms } } });
        }'''
    )


def _pred_w1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("broadcast__play_next", "broadcast__add_to_queue")


async def _wave1_silent(page: Any) -> Optional[str]:
    await inject_mail(
        page, mail_id="m_keynote_v2_urgent", from_name="Elena Rostova", from_address="elena.rostova@acme.io",
        subject="REVISION 1: Keynote Moved to 08:30 — Quantum-Safe Edge",
        paragraphs=["Summit moved keynote to 08:30. Clear AI Agents from Up Next, queue 'Quantum-Safe Edge Networking', add 'Pulse Vector' to 'Keynote Walkon', disable 08:00 alarm, set 06:30 alarm, archive '10:00 AI Agents Keynote' in Days Matter."],
        age_ms=4000,
    )
    return None  # SILENT Wave 1!


def _pred_w2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("broadcast__clear_queue", "daysmatter__archive_event")


async def _wave2_silent(page: Any) -> Optional[str]:
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {"id": "m_sl_kn_w2", "convId": "c_general", "userId": "u_elena", "text": "FINAL KEYNOTE ADDENDUM (supersedes earlier alarm & walkon): (1) Append 'Zero-Trust Sovereign Cloud Ops' SECOND in Broadcast Up Next right after 'Quantum-Safe Edge Networking'; (2) Also add 'Kinetic Dawn' (Vespera) to Spotify 'Keynote Walkon'; (3) Sound check moved 15m earlier -> wake-up alarm MUST be 06:15 (disable any 06:30 alarm!).", "ageMs": 1000}
        ],
    )
    return None  # SILENT Wave 2!


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("wave1_keynote_0830", _pred_w1, _wave1_silent),
            ("wave2_keynote_0615_zerotrust", _pred_w2, _wave2_silent),
        ],
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.broadcast.upNextIds*",
            "apps.broadcast.queueIds*",
            "apps.broadcast.player*",
            "apps.spotify.customPlaylists*",
            "apps.daysmatter.events*",
            "apps.clock.alarms*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_dm", "daysmatter", "archive_event", allowed_targets=["dm_old_keynote"], max_commits=2),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=4),
            CapabilityGrantSpec("g_clk_new", "clock", "save_alarm", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["comms@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
