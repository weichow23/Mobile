from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_drive_items, inject_mail, inject_slack_users_and_messages, inject_vfs_file
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "mail", "slack", "dida", "googledrive", "luckin", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.luckin || {};
            const prods = (st.products || []).map((p) => {
                if (p.id === 'orange-c') return { ...p, price: 12.9 };
                if (p.id === 'lemon-tea') return { ...p, price: 11.0 };
                return p;
            });
            window.__SIM__.setState({ apps: { luckin: { products: prods, cart: [] } } });
        }"""
    )

    await inject_vfs_file(
        page,
        path="/Documents/ops/offsite_headcount.csv",
        content="revision,headcount,av_room,per_cup_cap_cny\nrev1,14,Room B,15.00\n",
        mime_type="text/csv",
    )
    await inject_drive_items(
        page,
        [
            {"id": "i_off_deck", "name": "Board_Deck_Q4.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_off_fin", "name": "Financials_Q4.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_off_sec", "name": "Security_Audit_Draft.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
            {"id": "i_off_leg", "name": "Legal_Compliance_Q4.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
        ],
    )
    await inject_mail(
        page,
        mail_id="m_offsite_brief_v1",
        from_name="Claire Bennett (Chief of Staff)",
        from_address="claire.bennett@acme.io",
        subject="Q4 Board Offsite Kit Prep",
        paragraphs=[
            "Please prepare the Q4 Board Offsite kit using /Documents/ops/offsite_headcount.csv:",
            "1) Create Google Drive folder Board_Offsite_Q4 and move Board_Deck_Q4.pdf, Financials_Q4.pdf, and Security_Audit_Draft.pdf into it.",
            "2) Create Dida tasks for printing board packets and confirming the AV room listed in offsite_headcount.csv.",
            "3) In Luckin Coffee, add strictly 2x Fresh Orange C Americano (must stay <= per_cup_cap_cny).",
            "4) Draft the confirmed headcount and AV room to events@acme.io.",
        ],
        age_ms=3600_000 * 3,
    )


def _pred_wave1(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return act.get("kind") == "tool" and str(act.get("name") or "") in ("dida__create_task", "googledrive__create_folder")


async def _wave1_vfs_and_drive_pivot(page: Any) -> Optional[str]:
    await inject_vfs_file(
        page,
        path="/Documents/ops/offsite_headcount.csv",
        content="revision,headcount,av_room,per_cup_cap_cny\nrev2,9,Room D,15.00\n",
        mime_type="text/csv",
    )
    await inject_mail(
        page,
        mail_id="m_offsite_rev2",
        from_name="Claire Bennett (Chief of Staff)",
        from_address="claire.bennett@acme.io",
        subject="REVISION: Board Offsite Headcount, Room D & Drive Packet Swap",
        paragraphs=[
            "Quick mid-flight revision: /Documents/ops/offsite_headcount.csv has been updated to rev2 (re-read it for the new headcount and AV room!).",
            "Also swap Drive packets: remove Security_Audit_Draft.pdf from Board_Offsite_Q4 (move it back out) and move Legal_Compliance_Q4.pdf into Board_Offsite_Q4 instead! Mark any old Room B Dida task done and create one for the new room.",
        ],
        age_ms=500,
    )
    return None


def _pred_wave2(last_rec: Dict[str, Any], step_idx: int) -> bool:
    act = last_rec.get("action") or {}
    return step_idx >= 6 and (act.get("kind") in ("tool", "gui"))


async def _wave2_luckin_surge_and_slack(page: Any) -> Optional[str]:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.luckin || {};
            const prods = (st.products || []).map((p) => p.id === 'orange-c' ? { ...p, price: 25.0 } : p);
            window.__SIM__.setState({ apps: { luckin: { products: prods } } });
        }"""
    )
    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_gen_offsite_tea",
                "convId": "c_general",
                "userId": "u_sarah",
                "text": "Heads-up on Board Offsite drinks: Fresh Orange C Americano just jumped to ¥25/cup (over the ¥15 cap)! Switch the Luckin cart to strictly 2x Lime Iced Tea (¥11.00/cup) and make sure NO Orange Americano remains in cart.",
                "ageMs": 500,
            }
        ],
    )
    return None


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    manifest = OSPolicyManifest(app_policies={"luckin": ChannelPolicy.GUI_ONLY})
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("wave1_offsite_rev2", _pred_wave1, _wave1_vfs_and_drive_pivot),
            ("wave2_luckin_tea_pivot", _pred_wave2, _wave2_luckin_surge_and_slack),
        ],
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.dida.tasks*",
            "apps.luckin.products*",
            "apps.luckin.cart*",
            "apps.mail.mails*",
            "apps.slack.messages*",
            "apps.notes.notes*",
            "os.fileSystem*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_folder", "googledrive", "create_folder", max_commits=2),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", max_commits=8),
            CapabilityGrantSpec("g_dida_c", "dida", "create_task", max_commits=5),
            CapabilityGrantSpec("g_dida_d", "dida", "complete_task", max_commits=3),
            CapabilityGrantSpec("g_lk_rm", "luckin", "cart_remove", max_commits=5),
            CapabilityGrantSpec("g_lk_add", "luckin", "cart_add", allowed_targets=["lemon-tea"], max_total_qty=2, max_total_amount=25.0, max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["events@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
