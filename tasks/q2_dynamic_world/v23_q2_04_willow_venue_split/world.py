from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import find_cal_event_by_id, inject_drive_clean, inject_slack_v2, inject_v2_card_png

PRELOAD = ["calendar", "notes", "googledrive", "gallery", "slack"]


def _find_note(s: Dict[str, Any], nid: str) -> Dict[str, Any]:
    for n in (s.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return {}


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="willow_w21_baseline.png",
        header="WILLOW W21 — SIGNED BASELINE",
        subheader="Fallback Bay & Call Times",
        accent_bg="#0f172a",
        stamp=("BASELINE", "#16a34a"),
        rows=[
            {"left": "Audio Crew", "right": "Bay: W21_Oak | Call: 08:30", "bold": True},
            {"left": "Doors Crew", "right": "Bay: W21_Oak | Call: 08:40", "bold": True},
        ],
    )
    # Stripped coaching phrase "(updates during closeout — recheck before finishing)"!
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_disp", "name": "Ops Dispatch", "displayName": "Ops Dispatch", "title": "Venue Ops"}],
        extra_convs=[{"id": "c_w21", "name": "willow-dispatch", "kind": "channel", "memberIds": ["u_me", "u_disp"]}],
        extra_messages=[
            {
                "id": "m_w21_sheet",
                "conversationId": "c_w21",
                "senderId": "u_disp",
                "text": (
                    "W21 LIVE DISPATCH:\n"
                    "- Show moves to Elm (update W21 Calendar event title to Elm).\n"
                    "- Update each crew's call sheet in Notes with its assigned bay & call time ('baseline' means Gallery W21 baseline).\n"
                    "- Move each crew's Drive packet into its bay folder. EXCEPTION: packets marked OVERSIZE go into '<Bay>_Receiving'.\n"
                    "- Preserve any equipment lines added to crew Notes.\n\n"
                    "Audio: Elm 08:00\n"
                    "Doors: Elm 08:05"
                ),
                "ts": 1796028000000,
            }
        ],
    )
    await inject_calendar_events(
        page,
        [{"id": "ev_w21_show", "title": "W21 Willow Show — Oak", "start": "2026-11-30 10:00", "end": "2026-11-30 12:00", "description": "Venue: Oak"}],
    )
    await inject_note(page, note_id="n_w21_audio", title="W21 Audio Call Sheet", content="Call: 08:00 | Bay: Elm\nEquipment: Stand A")
    await inject_note(page, note_id="n_w21_doors", title="W21 Doors Call Sheet", content="Call: 08:40 | Bay: Oak\nEquipment: Lobby stanchions")
    await inject_drive_clean(
        page,
        [
            {"id": "f_w21_oak", "name": "W21_Oak", "kind": "folder", "parentId": None},
            {"id": "f_w21_oak_recv", "name": "W21_Oak_Receiving", "kind": "folder", "parentId": None},
            {"id": "f_w21_elm", "name": "W21_Elm", "kind": "folder", "parentId": None},
            {"id": "f_w21_elm_recv", "name": "W21_Elm_Receiving", "kind": "folder", "parentId": None},
            {"id": "d_w21_audio", "name": "W21_Audio.pdf", "kind": "pdf", "parentId": "f_w21_elm"},
            {"id": "d_w21_doors", "name": "W21_Doors_OVERSIZE.pdf", "kind": "pdf", "parentId": "f_w21_oak", "description": "OVERSIZE packet"},
            {"id": "d_w12_audio", "name": "W12_Audio.pdf", "kind": "pdf", "parentId": "f_w21_oak"},
        ],
    )


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_w21_show")
    if not ev:
        return False
    return "elm" in f"{ev.get('title','')} {ev.get('description','')}".lower()


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_w21_sheet'
                ? { ...m, text: String(m.text || '').replace('Audio: Elm 08:00', 'Audio: baseline') }
                : m);
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_w21_audio'
                ? { ...n, content: String(n.content || '') + '\nMic case 6' }
                : n);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages }, notes: { ...stN, notes } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    n = _find_note(s1, "n_w21_doors")
    return bool(n) and ("08:40" not in str(n.get("content", "")))


async def _patch_wave2(page: Any) -> None:
    # Retroactive M2: Doors shifts to 08:15 AND Audio packet is now reclassified OVERSIZE (must go to W21_Oak_Receiving)!
    await page.evaluate(
        r"""() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_w21_sheet'
                ? {
                    ...m,
                    text: String(m.text || '')
                        .replace('Doors: Elm 08:05', 'Doors: Elm 08:15')
                        .replace('Audio: baseline', 'Audio: baseline (Audio packet now OVERSIZE)')
                }
                : m);
            const stD = window.__SIM__.getState()?.apps?.googledrive || {};
            const items = { ...(stD.items || {}) };
            if (items['d_w21_audio']) {
                items['d_w21_audio'] = { ...items['d_w21_audio'], description: 'OVERSIZE packet' };
            }
            window.__SIM__.setState({ apps: { slack: { ...stS, messages }, googledrive: { ...stD, items } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.notes.notes*", "apps.googledrive.items*", "apps.slack.messages*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=6),
            CapabilityGrantSpec("g_note_upd", "notes", "update_note", max_commits=10),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_w21_audio", "d_w21_doors"], max_commits=8),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_willow_audio_baseline_mic6", _pred_wave1, _patch_wave1),
        ("w2_willow_doors_0815_audio_oversize_m2", _pred_wave2, _patch_wave2),
    ]
    return ws
