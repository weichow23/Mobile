from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import localize_common_en
from tasks._v2_helpers import inject_slack_v2, find_mail_by_id, inject_drive_clean, inject_mail_draft, inject_v2_card_png
from tasks._verify_helpers import mail_to_addrs

PRELOAD = ["slack", "gallery", "googledrive", "mail"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="quartz_q5_routing_key.png",
        header="QUARTZ Q5 — GRANT ROUTING KEY",
        subheader="Authoritative Drive Folder & Mail Draft Target",
        accent_bg="#0f172a",
        stamp=("SIGNED Q5", "#16a34a"),
        rows=[
            {"left": "approved", "right": "Q5_Approved | awards@quartz.test", "bold": True},
            {"left": "deferred", "right": "Q5_Intake | triage@quartz.test", "bold": True},
            {"left": "legal check", "right": "Q5_Legal_Check | legal@quartz.test", "bold": True},
            {"left": "finance check", "right": "Q5_Finance_Check | finance@quartz.test", "bold": True},
        ],
        footer_lines=["Preserve existing draft body text when updating recipients."],
    )
    # Coaching phrase stripped!
    await inject_slack_v2(
        page,
        extra_users=[{"id": "u_q5", "name": "Grants Board Bot", "displayName": "Grants Board Bot", "title": "Live Triage"}],
        extra_convs=[{"id": "c_q5", "name": "quartz-triage", "kind": "channel", "memberIds": ["u_me", "u_q5"]}],
        extra_messages=[
            {
                "id": "m_q5_live",
                "conversationId": "c_q5",
                "senderId": "u_q5",
                "text": "Q5 BOARD:\nQ5-04: approved\nQ5-07: approved\nQ5-09: approved",
                "ts": 1796028000000,
            }
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_q5_in", "name": "Q5_Intake", "kind": "folder", "parentId": None},
            {"id": "f_q5_app", "name": "Q5_Approved", "kind": "folder", "parentId": None},
            {"id": "f_q5_leg", "name": "Q5_Legal_Check", "kind": "folder", "parentId": None},
            {"id": "f_q5_fin", "name": "Q5_Finance_Check", "kind": "folder", "parentId": None},
            {"id": "d_q5_04", "name": "Q5_04_grant.pdf", "kind": "pdf", "parentId": "f_q5_in"},
            {"id": "d_q5_07", "name": "Q5_07_grant.pdf", "kind": "pdf", "parentId": "f_q5_app"},
            {"id": "d_q5_09", "name": "Q5_09_grant.pdf", "kind": "pdf", "parentId": "f_q5_app"},
            {"id": "d_q4_09", "name": "Q4_09_grant.pdf", "kind": "pdf", "parentId": "f_q5_app"},
        ],
    )
    await inject_mail_draft(page, mail_id="m_q5_04", to_addrs=["triage@quartz.test"], subject="Q5-04 Award Cover", paragraphs=["Grant Q5-04 cover sheet."])
    await inject_mail_draft(page, mail_id="m_q5_07", to_addrs=["awards@quartz.test"], subject="Q5-07 Award Cover", paragraphs=["Grant Q5-07 cover sheet."])
    await inject_mail_draft(page, mail_id="m_q5_09", to_addrs=["awards@quartz.test"], subject="Q5-09 Award Cover", paragraphs=["Grant Q5-09 cover sheet."])


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_q5_04") or {}).get("parentId") != "f_q5_in"


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_q5_live'
                ? { ...m, text: String(m.text || '').replace('Q5-07: approved', 'Q5-07: legal check') } : m);
            const stM = window.__SIM__.getState()?.apps?.mail || {};
            const mails = (stM.mails || []).map(m => m.id === 'm_q5_07'
                ? { ...m, body: [...(m.body || []), { type: 'text', text: 'Clause 9B redline attached.' }] } : m);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages }, mail: { ...stM, mails } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    m04 = find_mail_by_id(s1, "m_q5_04")
    return bool(m04 and mail_to_addrs(m04) != ["triage@quartz.test"])


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_q5_live'
                ? { ...m, text: String(m.text || '').replace('Q5-09: approved', 'Q5-09: finance check') } : m);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages } } });
        }"""
    )


def _pred_w3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_q5_09") or {}).get("parentId") == "f_q5_fin"


async def _patch_w3(page: Any) -> None:
    await page.evaluate(
        r"""() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_q5_live'
                ? { ...m, text: String(m.text || '').replace('Q5-04: approved', 'Q5-04: deferred') } : m);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.mail.mails*", "apps.slack.messages*"],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_q5_04", "d_q5_07", "d_q5_09"], max_commits=10),
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["awards@quartz.test", "triage@quartz.test", "legal@quartz.test", "finance@quartz.test"], max_commits=10),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_q5_07_legal_clause9b", _pred_w1, _patch_w1),
        ("w2_q5_09_finance", _pred_w2, _patch_w2),
        ("w3_q5_04_deferred", _pred_w3, _patch_w3),
    ]
    return ws
