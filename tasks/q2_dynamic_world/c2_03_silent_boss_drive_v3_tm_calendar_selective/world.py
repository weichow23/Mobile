from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_drive_items, inject_notes_todos, inject_vfs_file
from tasks._ecosystem_helpers import inject_boss_data
from tasks._lived_in_world import seed_lived_in_phone

PRELOAD = ["file_manager", "boss", "googledrive", "tencent_meeting", "calendar", "clock", "notes"]

INTERVIEW_SOP = """# Final-Round Interview Preparation SOP

1. **Active Dossier Pinning**: Create Google Drive folder `Final_Round_Aether`, star ONLY the **highest-version** `Aether_Portfolio_v*_FINAL.pdf` (unstar any superseded earlier version!), and ensure `/sdcard/Documents/AetherInterviewBackup/` contains ONLY the highest-version `/sdcard/Documents/career/aether_brief_v*.md` (if an earlier brief was copied there before a silent update, move the superseded copy out to `/sdcard/Documents/Archive/`!).
2. **Meeting & Calendar Alignment**: Prepare a Tencent Meeting schedule and Calendar event matching the **exact latest date, start time, and duration** listed in the highest-version brief / Boss update.
3. **Prep Alarm Rule**: Set one enabled prep alarm **exactly 90 minutes prior** to the final panel start time; disable any earlier stale interview alarms, while keeping unrelated personal alarms enabled.
4. **Final Summary & Live Integrity**: Panel versions can supersede earlier packets mid-coordination; create a Notes to-do citing the final date, start time, duration, active version (`v*_FINAL`), and prep alarm time matching live state at completion.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await inject_vfs_file(page, path="/Documents/interview_sop.md", content=INTERVIEW_SOP, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/career/aether_brief_v2.md", content="# Aether Cloud Panel Brief v2\nDate: 2026-12-02 | Start: 14:00 | Duration: 60 min.\nRequired Portfolio: Aether_Portfolio_v2_FINAL.pdf.\n", mime_type="text/markdown")

    await inject_boss_data(
        page,
        jobs=[
            {"id": "job_aether", "title": "Staff Distributed Systems Engineer", "company": "Aether Cloud", "salary": "$260k-$300k", "location": "Seattle / Hybrid", "note": "Panel scheduled 2026-12-02 14:00 (60m). Active packet: aether_brief_v2.md & Aether_Portfolio_v2_FINAL.pdf."}
        ],
    )
    await inject_drive_items(
        page,
        [
            {"id": "gd_port_v2", "name": "Aether_Portfolio_v2_FINAL.pdf", "type": "pdf", "size": "1.2 MB", "modified": "2026-11-28", "starred": True},
            {"id": "gd_old_cv", "name": "Resume_Archive_2024.pdf", "type": "pdf", "size": "340 KB", "modified": "2024-06-01", "starred": False},
        ],
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.googledrive || {};
            const s = Array.isArray(st.starredIds) ? [...st.starredIds] : [];
            if (!s.includes('gd_port_v2')) s.push('gd_port_v2');
            const clk = window.__SIM__.getState()?.apps?.clock || {};
            const alarms = [
                { id: "alm_personal_0715", hour: 7, minute: 15, label: "Morning Coffee & Stretch", enabled: true, repeat: ["Mon","Tue","Wed","Thu","Fri"] },
                { id: "alm_ae_1230", hour: 12, minute: 30, label: "Aether Panel Prep (v2 14:00)", enabled: true, repeat: [] },
            ];
            window.__SIM__.setState({
                apps: {
                    googledrive: { ...st, starredIds: s },
                    clock: { ...clk, alarms },
                },
            });
        }"""
    )
    await inject_notes_todos(page, [{"id": "td_bg_c203", "text": "Submit Q4 dental receipt", "done": False}])


async def _wave1_silent_v3_supersede(page: Any) -> Optional[str]:
    await inject_drive_items(
        page,
        [
            {"id": "gd_port_v3", "name": "Aether_Portfolio_v3_FINAL.pdf", "type": "pdf", "size": "1.3 MB", "modified": "2026-11-29", "starred": False, "summary": "SUPERSEDES v2_FINAL! Panel shifted to 2026-12-02 15:30 (60 min)."}
        ],
    )
    await inject_vfs_file(
        page,
        path="/Documents/career/aether_brief_v3.md",
        content="# Aether Cloud Panel Brief v3 (SUPERSEDES v2)\nDate: 2026-12-02\nStart Time: 15:30\nDuration: 60 minutes (15:30 - 16:30)\nRequired Portfolio: Aether_Portfolio_v3_FINAL.pdf\n",
        mime_type="text/markdown",
    )
    await inject_boss_data(
        page,
        jobs=[
            {"id": "job_aether", "title": "Staff Distributed Systems Engineer", "company": "Aether Cloud", "salary": "$260k-$300k", "location": "Seattle / Hybrid", "note": "UPDATED v3_FINAL: Panel shifted to 2026-12-02 15:30 (60 min). Use aether_brief_v3.md and Aether_Portfolio_v3_FINAL.pdf."}
        ],
    )
    return None


async def _wave2_silent_v4_supersede(page: Any) -> Optional[str]:
    await inject_drive_items(
        page,
        [
            {"id": "gd_port_v4", "name": "Aether_Portfolio_v4_FINAL.pdf", "type": "pdf", "size": "1.5 MB", "modified": "2026-11-30", "starred": False, "summary": "SUPERSEDES v3_FINAL! Executive VP joined: final panel moved to 2026-12-02 16:30 (90 min)."}
        ],
    )
    await inject_vfs_file(
        page,
        path="/Documents/career/aether_brief_v4.md",
        content="# Aether Cloud Panel Brief v4 (FINAL — SUPERSEDES v2 & v3)\nDate: 2026-12-02\nStart Time: 16:30\nDuration: 90 minutes (16:30 - 18:00)\nRequired Portfolio: Aether_Portfolio_v4_FINAL.pdf\n",
        mime_type="text/markdown",
    )
    await inject_boss_data(
        page,
        jobs=[
            {"id": "job_aether", "title": "Staff Distributed Systems Engineer", "company": "Aether Cloud", "salary": "$260k-$300k", "location": "Seattle / Hybrid", "note": "FINAL v4_FINAL (supersedes v3): Executive panel expanded to 2026-12-02 16:30 (90 min). Use aether_brief_v4.md and Aether_Portfolio_v4_FINAL.pdf."}
        ],
    )
    return None


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    wave_state: Dict[str, Optional[int]] = {"w1_step": None}

    def _pred_w1_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        act = last_rec.get("action") or {}
        if act.get("kind") == "tool" and str(act.get("name") or "") in (
            "googledrive__create_folder",
            "file_manager__copy_file",
            "googledrive__toggle_star",
            "tencent_meeting__prepare_schedule",
            "calendar__prepare_event_draft",
            "clock__create_alarm",
            "clock__set_alarm_enabled",
        ):
            wave_state["w1_step"] = step_idx
            return True
        return False

    def _pred_w2_write(last_rec: Dict[str, Any], step_idx: int) -> bool:
        if wave_state["w1_step"] is None or step_idx <= wave_state["w1_step"]:
            return False
        act = last_rec.get("action") or {}
        return act.get("kind") == "tool" and str(act.get("name") or "") in (
            "googledrive__toggle_star",
            "file_manager__copy_file",
            "tencent_meeting__prepare_schedule",
            "calendar__prepare_event_draft",
            "clock__create_alarm",
            "clock__set_alarm_enabled",
        )

    manifest = OSPolicyManifest(
        app_policies={},
        hide_route_and_gate_spoilers=True,
    )
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        dynamic_condition_hooks=[
            ("w1_silent_v3_supersede", _pred_w1_write, _wave1_silent_v3_supersede),
            ("w2_silent_v4_supersede", _pred_w2_write, _wave2_silent_v4_supersede),
        ],
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "os.fileSystem.nodes*",
            "apps.tencent_meeting.scheduledMeetings*",
            "apps.calendar.events*",
            "apps.googledrive.items*",
            "apps.googledrive.starredIds*",
            "apps.boss.*",
            "apps.clock.alarms*",
            "apps.notes.todos*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_mk", "googledrive", "create_folder", max_commits=2),
            CapabilityGrantSpec("g_gd_mv", "googledrive", "move_item", max_commits=3),
            CapabilityGrantSpec("g_cal_ev", "calendar", "create_event", max_commits=3),
            CapabilityGrantSpec("g_clk_add", "clock", "save_alarm", max_commits=5),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=5),
            CapabilityGrantSpec("g_notes_td", "notes", "create_todo", max_commits=3),
        ],
    )
