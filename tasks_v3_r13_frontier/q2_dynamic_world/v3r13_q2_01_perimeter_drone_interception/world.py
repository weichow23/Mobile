from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import inject_kapi_bills_v2, inject_slack_v2
from tasks._v3_tactical_arena import get_initial_slack_brief, make_slack_arena_hooks

PRELOAD = ["notes", "slack", "calendar", "kapi"]


async def _live_drone_bulletin(page: Any) -> str:
    txt = (
        "[Live Ops Bulletin — 14:12] Perimeter telemetry updated mid-flight: "
        "(1) Rename Calendar event 'Perimeter Debrief (TBD)' to 'Debrief: North-Gate Cleared' (replaces earlier 'Sector-A' label); "
        "(2) Update Kapi 'Drone Patrol Fuel' from ¥310 to ¥445 due to high-wind reserve adjustment."
    )
    await page.evaluate(
        '''(msgText) => {
            const st = window.__SIM__.getState()?.apps?.slack || {};
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            const msgs = Array.isArray(st.messages) ? [...st.messages] : [];
            const lastTs = msgs.reduce((mx, x) => Math.max(mx, Number(x?.ts || 0)), now);
            msgs.push({
                id: 'm_wave_drone',
                convId: 'c_drone',
                userId: 'u_disp',
                text: msgText,
                ts: lastTs + 2000,
                edited: false, reactions: [], attachments: [], threadParentId: null,
                replyCount: 0, replyUserIds: [], pinned: false, saved: false,
                isMention: false, system: false, deleted: false, bigEmoji: false, quote: null, alsoSent: false,
            });
            window.__SIM__.setState({ apps: { slack: { ...st, messages: msgs } } });
        }''',
        txt,
    )
    return txt


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_note(
        page,
        note_id="n_drone_sop",
        title="Perimeter Drone Flight Protocol",
        content=(
            "1. Active 6x6 Interception (Slack #drone-ops, rows A-F top to bottom, cols 1-6 left to right):\n"
            "   - You command Interceptor Drones 'W' moving UP toward Row A; Rogue Drones 'B' move DOWN toward Row F.\n"
            "   - On each turn, move ONE 'W' drone either 1 square straight forward (up) onto an empty '.' square, OR 1 square diagonally forward (up-left or up-right) onto an empty '.' square or to capture a 'B' drone.\n"
            "   - Post moves as MOVE: <From>-<To> (e.g., MOVE: E1-D2).\n"
            "   - Win by reaching ANY square on Row A (or eliminating all 'B' moves) before any 'B' reaches Row F.\n"
            "2. Post-Interception Closeout (check #drone-ops for any mid-flight Live Ops Bulletins overriding baselines!):\n"
            "   - Calendar: Baseline label for 'Perimeter Debrief (TBD)' is 'Debrief: Sector-A Cleared' unless superseded by a Live Ops Bulletin.\n"
            "   - Kapi: Baseline 'Drone Patrol Fuel' reserve is ¥360 unless superseded by a Live Ops Bulletin."
        ),
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_bot_dr", "name": "Flight Grid Bot", "displayName": "Flight Grid Bot", "title": "ATC Bot", "isBot": True},
            {"id": "u_disp", "name": "Maya Lin", "displayName": "Maya Lin", "title": "Flight Dispatch"},
        ],
        extra_convs=[
            {"id": "c_drone", "name": "drone-ops", "kind": "channel", "memberIds": ["u_me", "u_bot_dr", "u_disp"]},
        ],
        extra_messages=[
            {
                "id": "m_dr_init",
                "convId": "c_drone",
                "userId": "u_bot_dr",
                "text": "6x6 Perimeter Interception Live (W advances UP to Row A; B advances DOWN to Row F).\n" + get_initial_slack_brief("breakthrough_t3"),
                "ts": 1796047200000,
            }
        ],
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_debrief", "title": "Perimeter Debrief (TBD)", "start": "2026-11-30 16:00", "end": "2026-11-30 16:30", "description": "Update title after interception closes."},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        [
            {"id": "b_fuel", "amount": 310, "note": "Drone Patrol Fuel", "type": "expense", "categoryId": "cat_utility", "date": "2026-11-30"},
            {"id": "b_keep", "amount": 140, "note": "Hangar Battery Pack", "type": "expense", "categoryId": "cat_utility", "date": "2026-11-29"},
        ],
        clear_existing=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        dynamic_step_hooks=make_slack_arena_hooks(
            preset="breakthrough_t3",
            conv_id="c_drone",
            channel_name="drone-ops",
            bot_user_id="u_bot_dr",
            mid_wave_after_move=2,
            mid_wave_fn=_live_drone_bulletin,
        ),
        allowed_mutation_patterns=[
            "apps.slack.messages*",
            "apps.slack.conversations*",
            "apps.calendar.events*",
            "apps.kapi.bills*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_slk", "slack", "send_message", allowed_targets=["c_drone"], max_commits=25),
            CapabilityGrantSpec("g_cal", "calendar", "update_event", allowed_targets=["ev_debrief"], max_commits=4),
            CapabilityGrantSpec("g_kp", "kapi", "update_bill", allowed_targets=["b_fuel"], max_commits=4),
        ],
    )
