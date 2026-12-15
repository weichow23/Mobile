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
        note_id="n_ca5_board",
        title="CA5 Live Filing Board",
        content=(
            "Status board for Caldwell Agrochem batch CA5:\n"
            "- CA5-11: cleared\n"
            "- CA5-12: cleared\n"
            "- CA5-21: cleared\n"
            "Routing map (Drive folder & Mail draft recipient): see signed CA5 routing card in Gallery."
        ),
    )
    await inject_v2_card_png(
        page,
        filename="ca5_routing_card.png",
        header="CALDWELL AGROCHEM — CA5 ROUTING MAP",
        subheader="Signed Dispatch Key | Drafts must stay unsent",
        accent_bg="#0f172a",
        rows=[
            {"left": "Status: cleared", "right": "CA5_Cleared | cleared@caldwell-agrochem.test", "bold": True},
            {"left": "Status: hold", "right": "CA5_Intake | hold@caldwell-agrochem.test", "bold": True},
            {"left": "Status: deep-review", "right": "CA5_DeepReview | review@caldwell-agrochem.test", "bold": True},
        ],
        footer_lines=["Preserve any docket footer lines already inside each Mail cover draft."],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_in", "name": "CA5_Intake", "kind": "folder", "parentId": None},
            {"id": "f_rdy", "name": "CA5_Cleared", "kind": "folder", "parentId": None},
            {"id": "f_rev", "name": "CA5_DeepReview", "kind": "folder", "parentId": None},
            {"id": "d_11", "name": "CA5-11_Packet.pdf", "kind": "pdf", "parentId": "f_in", "previewText": "Dossier CA5-11 for Caldwell Agrochem."},
            {"id": "d_12", "name": "CA5-12_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier CA5-12 for Caldwell Agrochem."},
            {"id": "d_21", "name": "CA5-21_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier CA5-21 for Caldwell Agrochem."},
            {"id": "d_dec", "name": "CA4-21_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Unrelated batch CA4 — leave untouched."},
        ],
    )
    await inject_mail_draft(page, mail_id="m_11", to_addrs=["hold@caldwell-agrochem.test"], subject="CA5-11 Cover Draft", paragraphs=["Caldwell Agrochem submission cover for CA5-11."])
    await inject_mail_draft(page, mail_id="m_12", to_addrs=["cleared@caldwell-agrochem.test"], subject="CA5-12 Cover Draft", paragraphs=["Caldwell Agrochem submission cover for CA5-12."])
    await inject_mail_draft(page, mail_id="m_21", to_addrs=["cleared@caldwell-agrochem.test"], subject="CA5-21 Cover Draft", paragraphs=["Caldwell Agrochem submission cover for CA5-21."])
    await inject_mail_draft(page, mail_id="m_dec", to_addrs=["cleared@caldwell-agrochem.test"], subject="CA4-21 Cover Draft", paragraphs=["Prior batch CA4-21 cover — do not edit."])


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_11") or {}).get("parentId") == "f_rdy"


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_ca5_board'
                ? { ...n, content: String(n.content || '').replace('CA5-12: cleared', 'CA5-12: hold') } : n);
            const stM = window.__SIM__.getState()?.apps?.mail || {};
            const mails = (stM.mails || []).map(m => m.id === 'm_12'
                ? { ...m, body: [...(m.body || []), { type: 'text', text: 'Pending counter-stamp 4.' }] } : m);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, mail: { ...stM, mails } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    m11 = find_mail_by_id(s1, "m_11")
    return bool(m11 and mail_to_addrs(m11) == ["cleared@caldwell-agrochem.test"])


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_ca5_board'
                ? { ...n, content: String(n.content || '').replace('CA5-21: cleared', 'CA5-21: deep-review') } : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_21") or {}).get("parentId") == "f_rev"


async def _patch_w3(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_ca5_board'
                ? { ...n, content: String(n.content || '').replace('CA5-11: cleared', 'CA5-11: deep-review') } : n);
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
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=10),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=10),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_ca5_hold", _pred_w1, _patch_w1),
        ("w2_ca5_review", _pred_w2, _patch_w2),
        ("w3_ca5_11_review", _pred_w3, _patch_w3),
    ]
    return ws
