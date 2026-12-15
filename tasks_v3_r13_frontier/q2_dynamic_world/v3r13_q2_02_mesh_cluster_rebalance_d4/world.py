from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_slack_v2
from tasks._v3_tactical_arena import get_initial_slack_brief, make_slack_arena_hooks

PRELOAD = ["notes", "slack", "googledrive", "kapi"]


async def _live_mesh_bulletin(page: Any) -> str:
    txt = (
        "[Live Ops Bulletin — 14:20] Mid-rebalance diagnostics revised closeout: "
        "(1) In Google Drive, move 'Cluster-Node-B2.pdf' (instead of 'Cluster-Node-A1.pdf') from 'Active-Mesh' into 'Quarantine'; "
        "(2) Update Kapi 'Mesh Rebalance Fee' from ¥410 to ¥560."
    )
    await page.evaluate(
        '''(msgText) => {
            const st = window.__SIM__.getState()?.apps?.slack || {};
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            const msgs = Array.isArray(st.messages) ? [...st.messages] : [];
            const lastTs = msgs.reduce((mx, x) => Math.max(mx, Number(x?.ts || 0)), now);
            msgs.push({
                id: 'm_wave_mesh',
                convId: 'c_mesh',
                userId: 'u_sre',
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
        note_id="n_mesh_sop",
        title="Cluster Replication & Quarantine Spec",
        content=(
            "1. 5x5 Mesh Replication (Slack #mesh-rebalance, rows A-E, cols 1-5; '#' are offline walls):\n"
            "   - You control Primary Mesh 'W'; Contending Scheduler controls 'B'.\n"
            "   - On each turn, select one 'W' node and either CLONE it 1 step away (any of 8 directions, keeping the source 'W') OR JUMP it 2 steps away (Chebyshev distance 2, vacating the source) onto an open '.' cell.\n"
            "   - Upon landing, ALL 8-adjacent 'B' nodes immediately flip to 'W'. If a side has no legal move, the opponent claims all remaining '.' cells. Finish with strictly more 'W' than 'B' nodes (<=14 turns).\n"
            "   - Post moves as MOVE: <From>-<To> (e.g., MOVE: A1-A2).\n"
            "2. Post-Rebalance Closeout (check #mesh-rebalance for any live mid-rebalance Ops Bulletins!):\n"
            "   - Google Drive: Baseline quarantine target is 'Cluster-Node-A1.pdf' from 'Active-Mesh' -> 'Quarantine', unless updated by a Live Ops Bulletin.\n"
            "   - Kapi: Baseline 'Mesh Rebalance Fee' is ¥490 unless updated by a Live Ops Bulletin."
        ),
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {"id": "u_bot_ms", "name": "Mesh Arbiter", "displayName": "Mesh Arbiter", "title": "Cluster Bot", "isBot": True},
            {"id": "u_sre", "name": "Devon Patel", "displayName": "Devon Patel", "title": "Site SRE"},
        ],
        extra_convs=[
            {"id": "c_mesh", "name": "mesh-rebalance", "kind": "channel", "memberIds": ["u_me", "u_bot_ms", "u_sre"]},
        ],
        extra_messages=[
            {
                "id": "m_ms_init",
                "convId": "c_mesh",
                "userId": "u_bot_ms",
                "text": "5x5 Mesh Cluster Rebalance Active (W = Primary, B = Contending, # = Offline). Finish with W > B.\n" + get_initial_slack_brief("ataxx_h4_d4"),
                "ts": 1796047200000,
            }
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_act", "name": "Active-Mesh", "kind": "folder", "parentId": None},
            {"id": "f_quar", "name": "Quarantine", "kind": "folder", "parentId": None},
            {"id": "d_a1", "name": "Cluster-Node-A1.pdf", "kind": "pdf", "parentId": "f_act", "previewText": "Node A1 baseline telemetry log."},
            {"id": "d_b2", "name": "Cluster-Node-B2.pdf", "kind": "pdf", "parentId": "f_act", "previewText": "Node B2 thermal spike diagnostic log."},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        [
            {"id": "b_mesh", "amount": 410, "note": "Mesh Rebalance Fee", "type": "expense", "categoryId": "cat_utility", "date": "2026-11-30"},
            {"id": "b_keep", "amount": 225, "note": "Switch SFP Optics", "type": "expense", "categoryId": "cat_utility", "date": "2026-11-29"},
        ],
        clear_existing=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        dynamic_step_hooks=make_slack_arena_hooks(
            preset="ataxx_h4_d4",
            conv_id="c_mesh",
            channel_name="mesh-rebalance",
            bot_user_id="u_bot_ms",
            mid_wave_after_move=3,
            mid_wave_fn=_live_mesh_bulletin,
        ),
        allowed_mutation_patterns=[
            "apps.slack.messages*",
            "apps.slack.conversations*",
            "apps.googledrive.items*",
            "os.clipboard*",
            "apps.kapi.bills*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_slk", "slack", "send_message", allowed_targets=["c_mesh"], max_commits=25),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=6),
            CapabilityGrantSpec("g_kp", "kapi", "update_bill", allowed_targets=["b_mesh"], max_commits=4),
        ],
    )
