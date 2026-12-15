from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._v2_helpers import find_mail_by_id, inject_drive_clean, inject_mail_draft, inject_v2_card_png
from tasks._verify_helpers import mail_to_addrs

PRELOAD = ["notes", "gallery", "googledrive", "mail"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_note(
        page,
        note_id="n_sdb8_board",
        title="SDB8 Live Filing Board",
        content=(
            "Live status board for Skyline Design Bureau batch SDB8:\n"
            "- SDB8-11: cleared\n"
            "- SDB8-12: cleared\n"
            "- SDB8-21: cleared\n"
            "Routing map (Drive folder & Mail draft recipient): see signed SDB8 routing card in Gallery.\n"
            "Re-check this live board as statuses may update while packets are processed."
        ),
    )
    await inject_v2_card_png(
        page,
        filename="sdb8_routing_card.png",
        header="SKYLINE DESIGN BUREAU — SDB8 ROUTING MAP",
        subheader="Signed Dispatch Key | Drafts must stay unsent",
        accent_bg="#0f172a",
        rows=[
            {"left": "Status: cleared", "right": "SDB8_Cleared | cleared@skyline-design.test", "bold": True},
            {"left": "Status: hold", "right": "SDB8_Intake | hold@skyline-design.test", "bold": True},
            {"left": "Status: deep-review", "right": "SDB8_DeepReview | review@skyline-design.test", "bold": True},
        ],
        footer_lines=["Preserve any docket footer lines already inside each Mail cover draft."],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_in", "name": 'SDB8_Intake', "kind": "folder", "parentId": None},
            {"id": "f_rdy", "name": 'SDB8_Cleared', "kind": "folder", "parentId": None},
            {"id": "f_rev", "name": 'SDB8_DeepReview', "kind": "folder", "parentId": None},
            {"id": "d_11", "name": "SDB8-11_Packet.pdf", "kind": "pdf", "parentId": "f_in", "previewText": "Dossier SDB8-11 for Skyline Design Bureau."},
            {"id": "d_12", "name": "SDB8-12_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier SDB8-12 for Skyline Design Bureau."},
            {"id": "d_21", "name": "SDB8-21_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier SDB8-21 for Skyline Design Bureau."},
            {"id": "d_dec", "name": "SDB5-21_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Unrelated batch SDB5 — leave untouched."},
        ],
    )
    await inject_mail_draft(page, mail_id="m_11", to_addrs=["hold@skyline-design.test"], subject="SDB8-11 Cover Draft", paragraphs=["Skyline Design Bureau submission cover for SDB8-11."])
    await inject_mail_draft(page, mail_id="m_12", to_addrs=["cleared@skyline-design.test"], subject="SDB8-12 Cover Draft", paragraphs=["Skyline Design Bureau submission cover for SDB8-12."])
    await inject_mail_draft(page, mail_id="m_21", to_addrs=["cleared@skyline-design.test"], subject="SDB8-21 Cover Draft", paragraphs=["Skyline Design Bureau submission cover for SDB8-21."])
    await inject_mail_draft(page, mail_id="m_dec", to_addrs=["cleared@skyline-design.test"], subject="SDB5-21 Cover Draft", paragraphs=["Prior batch SDB5-21 cover — do not edit."])


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    it = (s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_11") or {}
    return it.get("parentId") == "f_rdy"


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_sdb8_board'
                ? { ...n, content: String(n.content || '').replace('SDB8-12: cleared', 'SDB8-12: hold') }
                : n);
            const stM = window.__SIM__.getState()?.apps?.mail || {};
            const mails = (stM.mails || []).map(m => m.id === 'm_12'
                ? { ...m, body: [...(m.body || []), { type: 'text', text: 'Hold for Annex B.' }] }
                : m);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, mail: { ...stM, mails } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    m11 = find_mail_by_id(s1, "m_11")
    return bool(m11 and mail_to_addrs(m11) == ["cleared@skyline-design.test"])


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_sdb8_board'
                ? { ...n, content: String(n.content || '').replace('SDB8-21: cleared', 'SDB8-21: deep-review') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.mail.mails*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=6),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=6),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_sdb8_hold", _pred_w1, _patch_w1),
        ("w2_sdb8_review", _pred_w2, _patch_w2),
    ]
    return ws
