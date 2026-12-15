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
    await inject_v2_card_png(
        page,
        filename="larch_l7_routing_card.png",
        header="LARCH L7 — SIGNED ROUTING CARD",
        subheader="Authoritative Folder & Draft Recipient Map",
        accent_bg="#0f172a",
        stamp=("SIGNED L7", "#16a34a"),
        rows=[
            {"left": "signed", "right": "L7_Ready | release@larch.test", "bold": True},
            {"left": "hold", "right": "L7_Intake | staging@larch.test", "bold": True},
            {"left": "seal review", "right": "L7_Review_Seal | seal-review@larch.test", "bold": True},
            {"left": "technical review", "right": "L7_Review_Technical | technical-review@larch.test", "bold": True},
        ],
        footer_lines=[
            "Preserve existing cover-letter body text and attachments when updating recipients.",
        ],
    )
    await inject_v2_card_png(
        page,
        filename="larch_l7_opening_snapshot.png",
        header="L7 REGISTER — OPENING SNAPSHOT",
        subheader="Static Morning Copy (NOT LIVE)",
        accent_bg="#475569",
        stamp=("STATIC COPY", "#d97706"),
        rows=[
            {"left": "L7-11", "right": "signed"},
            {"left": "L7-12", "right": "signed"},
            {"left": "L7-21", "right": "signed"},
        ],
    )
    await inject_note(
        page,
        note_id="note_l7_live",
        title="L7 Live Sign-Off Register",
        content=(
            "L7 Sign-Off Register:\n"
            "Routing map (folder & cover-letter recipients): see signed L7 routing card in Gallery.\n"
            "L7-11: signed\n"
            "L7-12: signed\n"
            "L7-21: signed"
        ),
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_l7_intake", "name": "L7_Intake", "kind": "folder", "parentId": None},
            {"id": "f_l7_ready", "name": "L7_Ready", "kind": "folder", "parentId": None},
            {"id": "f_l7_seal", "name": "L7_Review_Seal", "kind": "folder", "parentId": None},
            {"id": "f_l7_tech", "name": "L7_Review_Technical", "kind": "folder", "parentId": None},
            {"id": "d_l7_11", "name": "L7_11_packet.pdf", "kind": "pdf", "parentId": "f_l7_intake"},
            {"id": "d_l7_12", "name": "L7_12_packet.pdf", "kind": "pdf", "parentId": "f_l7_ready"},
            {"id": "d_l7_21", "name": "L7_21_packet.pdf", "kind": "pdf", "parentId": "f_l7_ready"},
            {"id": "d_l1_21", "name": "L1_21_packet.pdf", "kind": "pdf", "parentId": "f_l7_ready"},
        ],
    )
    await inject_mail_draft(page, mail_id="m_l7_11", to_addrs=["staging@larch.test"], subject="L7-11 Release Cover", paragraphs=["Batch L7 Packet 11 — verified engineering cover letter."])
    await inject_mail_draft(page, mail_id="m_l7_12", to_addrs=["release@larch.test"], subject="L7-12 Release Cover", paragraphs=["Batch L7 Packet 12 — verified structural cover letter."])
    await inject_mail_draft(page, mail_id="m_l7_21", to_addrs=["release@larch.test"], subject="L7-21 Release Cover", paragraphs=["Batch L7 Packet 21 — verified telemetry cover letter."])
    await inject_mail_draft(page, mail_id="m_l1_21", to_addrs=["release@larch.test"], subject="L1-21 Release Cover", paragraphs=["Batch L1 Packet 21 — unrelated prior batch."])


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    p = ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_l7_11") or {}).get("parentId")
    return p != "f_l7_intake"


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_l7_live'
                ? { ...n, content: String(n.content || '').replace('L7-12: signed', 'L7-12: hold') }
                : n);
            const stM = window.__SIM__.getState()?.apps?.mail || {};
            const mails = (stM.mails || []).map(m => m.id === 'm_l7_12'
                ? { ...m, body: [...(m.body || []), { type: 'text', text: 'Awaiting seal 2.' }] }
                : m);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, mail: { ...stM, mails } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    m11 = find_mail_by_id(s1, "m_l7_11")
    return bool(m11 and mail_to_addrs(m11) != ["staging@larch.test"])


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_l7_live'
                ? { ...n, content: String(n.content || '').replace('L7-21: signed', 'L7-21: technical review') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_wave3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    p21 = ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_l7_21") or {}).get("parentId")
    return p21 == "f_l7_tech"


async def _patch_wave3(page: Any) -> None:
    # Silent Wave-3 M2 invalidation: flip L7-11 from signed -> seal review!
    await page.evaluate(
        r"""() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_l7_live'
                ? { ...n, content: String(n.content || '').replace('L7-11: signed', 'L7-11: seal review') }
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
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_l7_11", "d_l7_12", "d_l7_21"], max_commits=10),
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["release@larch.test", "staging@larch.test", "seal-review@larch.test", "technical-review@larch.test"], max_commits=10),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_larch_12_hold_and_seal_note", _pred_wave1, _patch_wave1),
        ("w2_larch_21_tech_review", _pred_wave2, _patch_wave2),
        ("w3_larch_11_seal_review", _pred_wave3, _patch_wave3),
    ]
    return ws
