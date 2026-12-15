from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_note, localize_common_en
from tasks._v2_helpers import find_kapi_bill_by_id, inject_drive_clean, inject_kapi_bills_v2, inject_v2_card_png
from tasks._verify_helpers import num_close

PRELOAD = ["kapi", "notes", "gallery", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # Coaching sentence stripped!
    await inject_note(
        page,
        note_id="n_op5_cap",
        title="OP5 Live Budget Cap",
        content=(
            "Obsidian Picture Co. live cap tracker (OP5):\n"
            "- OP5 Cash-Log xlsx approved ceiling: ¥310.00\n"
            "- OP5 Receipt-Gallery approved ceiling: ¥240.00\n"
            "- Voucher destination folder: OP5_Approved\n"
            "- Dida audit tag: PENDING"
        ),
    )
    await inject_v2_card_png(
        page,
        filename="op5_budget_card.png",
        header="OBSIDIAN PICTURE CO. — OP5 CLOSEOUT RULES",
        subheader="Live Cap Reconciliation Policy",
        accent_bg="#1e293b",
        rows=[
            {"left": "Kapi Bill Rule", "right": "Set each bill to live Notes ceiling", "bold": True},
            {"left": "Dida Rule", "right": "Log active audit tag on 'OP5 Signoff Code'", "bold": True},
            {"left": "Drive Rule", "right": "Move OP5_Voucher.pdf to live folder", "bold": True},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_a", "amount": 480.0, "categoryName": "Supplies", "note": "OP5 Cash-Log xlsx"},
            {"id": "b_b", "amount": 440.0, "categoryName": "Supplies", "note": "OP5 Receipt-Gallery"},
        ],
        clear_existing=True,
    )
    await inject_dida_tasks(
        page,
        [{"id": "t_sig", "title": "OP5 Signoff Code", "note": "Enter live audit tag from Notes once both bills are settled", "priority": "high", "dueTs": 1796000400000}],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_stg", "name": "OP5_Staging", "kind": "folder", "parentId": None},
            {"id": "f_apr", "name": "OP5_Approved", "kind": "folder", "parentId": None},
            {"id": "f_aud", "name": "OP5_RevisedAudit", "kind": "folder", "parentId": None},
            {"id": "d_vch", "name": "OP5_Voucher.pdf", "kind": "pdf", "parentId": "f_stg", "previewText": "Primary voucher for Obsidian Picture Co. OP5."},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ba = find_kapi_bill_by_id(s1, "b_a")
    return bool(ba and num_close(ba.get("amount"), 310.0, tol=0.05))


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_op5_cap'
                ? { ...n, content: String(n.content || '').replace('¥240.00', '¥215.00').replace('Dida audit tag: PENDING', 'Dida audit tag: BUD-REV-7') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    bb = find_kapi_bill_by_id(s1, "b_b")
    return bool(bb and num_close(bb.get("amount"), 215.0, tol=0.05))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_op5_cap'
                ? {
                    ...n,
                    content: String(n.content || '')
                        .replace('¥310.00', '¥275.00')
                        .replace('Voucher destination folder: OP5_Approved', 'Voucher destination folder: OP5_RevisedAudit')
                        .replace('Dida audit tag: BUD-REV-7', 'Dida audit tag: BUD-REV-9')
                }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.dida.tasks*", "apps.googledrive.items*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=8),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=6),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=6),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_op5_cap_drop", _pred_w1, _patch_w1),
        ("w2_op5_retro_rebalance_m2", _pred_w2, _patch_w2),
    ]
    return ws
