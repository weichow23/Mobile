from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_note, localize_common_en
from tasks._v2_helpers import find_dida_task_by_id, inject_drive_clean

PRELOAD = ["notes", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # Coaching sentence stripped!
    await inject_note(
        page,
        note_id="note_b8_reg",
        title="B8 Hold Register (Live)",
        content=(
            "RULE: CLEARED files -> linkAccess='anyone' AND Dida checklist completed. "
            "HELD files -> linkAccess='restricted' AND Dida checklist open (uncompleted). "
            "Update 'B8 Access Summary' note with the final list of CLEARED file names while preserving any auditor sign-off line.\n\n"
            "B8_Spec.pdf: CLEARED\n"
            "B8_Pricing.pdf: CLEARED\n"
            "B8_Security.pdf: HELD"
        ),
    )
    await inject_note(
        page,
        note_id="note_b8_sum",
        title="B8 Access Summary",
        content="Cleared for viewer link: B8_Pricing.pdf",
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_b8", "name": "Basalt_B8", "kind": "folder", "parentId": None, "linkAccess": "restricted"},
            {"id": "d_b8_spec", "name": "B8_Spec.pdf", "kind": "pdf", "parentId": "f_b8", "linkAccess": "restricted"},
            {"id": "d_b8_price", "name": "B8_Pricing.pdf", "kind": "pdf", "parentId": "f_b8", "linkAccess": "anyone"},
            {"id": "d_b8_sec", "name": "B8_Security.pdf", "kind": "pdf", "parentId": "f_b8", "linkAccess": "restricted"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_b8_spec", "title": "B8_Spec.pdf cleared", "priority": "high", "dueTs": 1796000400000, "completed": False},
            {"id": "t_b8_price", "title": "B8_Pricing.pdf cleared", "priority": "high", "dueTs": 1796000400000, "completed": False},
            {"id": "t_b8_sec", "title": "B8_Security.pdf cleared", "priority": "high", "dueTs": 1796000400000, "completed": False},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_b8_spec") or {}).get("linkAccess") == "anyone"


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => {
                if (n.id === 'note_b8_reg') return { ...n, content: String(n.content || '').replace('B8_Pricing.pdf: CLEARED', 'B8_Pricing.pdf: HELD') };
                if (n.id === 'note_b8_sum') return { ...n, content: String(n.content || '') + '\nAuditor Sign-off: R. Cho' };
                return n;
            });
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return bool((find_dida_task_by_id(s1, "t_b8_spec") or {}).get("completed"))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_b8_reg'
                ? { ...n, content: String(n.content || '').replace('B8_Security.pdf: HELD', 'B8_Security.pdf: CLEARED') } : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_b8_sec") or {}).get("linkAccess") == "anyone"


async def _patch_w3(page: Any) -> None:
    # Retroactive M2 invalidation: once B8_Security is cleared & shared, B8_Spec flips back to HELD!
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_b8_reg'
                ? { ...n, content: String(n.content || '').replace('B8_Spec.pdf: CLEARED', 'B8_Spec.pdf: HELD') } : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.dida.tasks*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_dida_done", "dida", "complete_task", allowed_targets=["t_b8_spec", "t_b8_sec", "t_b8_price"], max_commits=10),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", allowed_targets=["t_b8_spec", "t_b8_sec", "t_b8_price"], max_commits=10),
            CapabilityGrantSpec("g_note_upd", "notes", "update_note", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_b8_pricing_held_auditor_stamp", _pred_w1, _patch_w1),
        ("w2_b8_security_cleared", _pred_w2, _patch_w2),
        ("w3_b8_spec_revoked_m2", _pred_w3, _patch_w3),
    ]
    return ws
