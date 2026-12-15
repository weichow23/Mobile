from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import find_cal_event_by_id, inject_drive_clean, inject_slack_v2, inject_v2_card_png

PRELOAD = ["calendar", "notes", "googledrive", "gallery", "slack"]


def _find_note(state: Dict[str, Any], nid: str) -> Optional[Dict[str, Any]]:
    for n in (state.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return None


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_calendar_events(
        page,
        [{"id": "ev_tg4_show", "title": "TG4 Thornbury Grand Hotel Session — Hall_North", "start": "2026-11-30 10:00", "end": "2026-11-30 12:00", "description": "Primary venue Hall_North"}],
    )
    await inject_note(page, note_id="n_av", title="TG4 AV Call Sheet", content="Call: 08:30 | Hall: Hall_North\nGear: Console 2")
    await inject_note(page, note_id="n_reg", title="TG4 Desk Call Sheet", content="Call: 08:40 | Hall: Hall_North\nGear: Check-in banners (OVERSIZE)")
    await inject_v2_card_png(
        page,
        filename="tg4_dock_rule.png",
        header="THORNBURY GRAND HOTEL — TG4 VENUE ROUTING",
        subheader="Signed Facilities Rule",
        accent_bg="#1e293b",
        rows=[
            {"left": "Standard Hall Packets", "right": "File under hall folder (TG4_Hall_North / TG4_Hall_South)", "bold": True},
            {"left": "OVERSIZE Gear Packets", "right": "File under TG4_Hall_South_Dock when moved to Hall_South", "bold": True},
        ],
        footer_lines=["Preserve any gear lines appended to Notes during updates."],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_old", "name": 'TG4_Hall_North', "kind": "folder", "parentId": None},
            {"id": "f_new", "name": 'TG4_Hall_South', "kind": "folder", "parentId": None},
            {"id": "f_rcv", "name": 'TG4_Hall_South_Dock', "kind": "folder", "parentId": None},
            {"id": "d_av", "name": "TG4_AV_Packet.pdf", "kind": "pdf", "parentId": "f_new", "previewText": "Standard AV packet."},
            {"id": "d_reg", "name": "TG4_Desk_OVERSIZE.pdf", "kind": "pdf", "parentId": "f_old", "previewText": "Oversize banner packet."},
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_p0", "name": 'Cressida Mbeki', "displayName": 'Cressida Mbeki', "title": 'Events Director'}],
        extra_convs=[{"id": "c_tg4", "name": 'summit-floor-ops-tg4', "kind": "channel", "memberIds": ["u_me", "u_p0"]}],
        extra_messages=[
            {"id": "m_sheet", "convId": "c_tg4", "userId": "u_p0", "text": "TG4 live dispatch -> Main session moves to Hall_South. AV: Hall_South 08:05 | Desk: Hall_South 08:05. Check back for live revisions.", "ts": 1796026000000},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_tg4_show")
    return bool(ev and "hall_south" in str(ev.get("title", "")).lower())


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_sheet'
                ? { ...m, text: String(m.text || '').replace('AV: Hall_South 08:05', 'AV: baseline (Hall_North 08:30)') }
                : m);
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_av'
                ? { ...n, content: String(n.content || '') + String.fromCharCode(10) + 'Cable trunk 9' }
                : n);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages }, notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    n = _find_note(s1, "n_reg")
    return bool(n and "08:40" not in str(n.get("content", "")))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_sheet'
                ? { ...m, text: String(m.text || '').replace('Desk: Hall_South 08:05', 'Desk: Hall_South 08:15') }
                : m);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.notes.notes*", "apps.googledrive.items*", "apps.slack.messages*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_note", "notes", "update_note", max_commits=8),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=4),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_tg4_av_revert", _pred_w1, _patch_w1),
        ("w2_tg4_desk_time", _pred_w2, _patch_w2),
    ]
    return ws
