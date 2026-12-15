#!/usr/bin/env python3
"""Generates the 8 OpenAI-authored (`gpt-6.2-astra` + audited by `gpt-6.2-sol`)
Pure-GUI MobileHarbor-Frontier v2.0 Q1 & Q2 tasks.

Every task:
  - Uses `tags = ["v2_pure_gui", "cross_lab_v2", ...]` (ZERO App APIs, ZERO file_manager tools)
  - Uses zero-spoiler 1-2 sentence outcome prompts
  - Uses channel-agnostic `world.state_diff_hooks` for Q2 silent drift (ZERO push banners)
  - Ships a 100% real-GUI Playwright oracle proving GUI reachability end-to-end
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
CANARY = "mobileharbor:v2.0:frontier:crosslab:9d4a7c2e-3b1f-4e8a-a6d0-7c2f5e1b8a4d"


def write_task(quadrant: str, task_id: str, files: Dict[str, str]) -> None:
    d = ROOT / "tasks" / quadrant / task_id
    d.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (d / name).write_text(content.lstrip("\n"), encoding="utf-8")
    print(f"  [GEN] {quadrant}/{task_id}", flush=True)


# =============================================================================
# Q1-01: North Loop Run Card (Rank #5 — gpt-6.2-astra + gpt-6.2-sol hardened)
# =============================================================================
def gen_v2_q1_01() -> None:
    tid = "v2_q1_01_north_loop_run_card"
    toml = f'''
task_id = "{tid}"
title = "North Loop Run Card — Latest Feasible Depot Departure"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "logistics_scheduling"
apps = ["gallery", "cainiao", "notes", "mail", "clock"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 16
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Fill in the stop order on the North Loop (`N6`) run-card draft in Mail (keeping it saved as a draft) and enable only the Clock departure alarm for the latest departure time that gets the run back to Depot on time.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_clock_alarms, inject_mail_draft, inject_v2_card_png

PRELOAD = ["gallery", "cainiao", "notes", "mail", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # 1. Mail Draft with printed template & rules
    await inject_mail_draft(
        page,
        mail_id="d_n6_runcard",
        to_addrs=["dispatch@northloop.test"],
        subject="N6 / 30 Nov North Loop Run Card",
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Run Rules: Fill the three blanks using the active N6 parcel tags from Cainiao. "
            "Spend 5 full minutes inside each counter window (service may end right at closing; early waiting allowed). "
            "Use the weekday van route times in Notes and return to Depot by 10:00 inclusive. "
            "Keep this message saved as a draft (do not send).",
        ],
    )
    # 2. Cainiao active N6 parcels + archived near-miss B14
    await inject_cainiao_data(
        page,
        packages=[
            {
                "id": "pkg_n6_a17",
                "title": "N6 Parcel A17 — Ash Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-A17",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "A17",
                "stationName": "Ash Counter (Active N6)",
            },
            {
                "id": "pkg_n6_b41",
                "title": "N6 Parcel B41 — Birch Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-B41",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "B41",
                "stationName": "Birch Counter (Active N6)",
            },
            {
                "id": "pkg_n6_c14",
                "title": "N6 Parcel C14 — Clay Counter",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N6-C14",
                "status": "待取件",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "C14",
                "stationName": "Clay Counter (Active N6)",
            },
            {
                "id": "pkg_n6_b14_old",
                "title": "ARCHIVED N5 Parcel B14 — Birch Annex",
                "source": "NorthLoop",
                "company": "NorthLoop Van",
                "trackingNo": "N5-B14-ARC",
                "status": "已签收",
                "kind": "收件",
                "owner": "我的",
                "pickupCode": "B14",
                "stationName": "Birch Annex (Archived N5)",
            },
        ],
    )
    # 3. Gallery Counter Board PNG (with gpt-6.2-sol's 09:26 Clay opening so 2 orders are feasible!)
    await inject_v2_card_png(
        page,
        filename="n6_counter_windows.png",
        header="NORTH LOOP N6 — COUNTER WINDOWS",
        subheader="Signed Dispatch Board | Effective 30 Nov | 5-min Service Window",
        accent_bg="#1e293b",
        stamp=("SIGNED N6", "#16a34a"),
        rows=[
            {"left": "Ash Counter", "right": "09:15 - 09:30", "bold": True},
            {"left": "Birch Counter", "right": "09:30 - 09:45", "bold": True},
            {"left": "Clay Counter", "right": "09:26 - 09:55", "bold": True},
            {"left": "Depot Return Cutoff", "right": "10:00 (inclusive)", "bold": True, "divider_before": True},
        ],
        footer_lines=[
            "Service takes 5 full minutes inside each counter window (closing minute inclusive).",
            "Waiting before a counter opens is allowed.",
        ],
    )
    # 4. Notes: Weekday Van vs Walking route cards (symmetric minutes; Ash-Clay van = 10 min per sol audit)
    await inject_note(
        page,
        note_id="note_n6_routes",
        title="North Loop Route Cards (Van vs Walking)",
        content=(
            "[WEEKDAY VAN — Symmetric Minutes]\n"
            "Depot <-> Ash: 10 min\n"
            "Depot <-> Birch: 14 min\n"
            "Depot <-> Clay: 7 min\n"
            "Ash <-> Birch: 8 min\n"
            "Ash <-> Clay: 10 min\n"
            "Birch <-> Clay: 4 min\n\n"
            "[WALKING — Symmetric Minutes (Do NOT use for van run)]\n"
            "Depot <-> Ash: 24 min | Depot <-> Birch: 30 min | Depot <-> Clay: 18 min\n"
            "Ash <-> Birch: 19 min | Ash <-> Clay: 22 min | Birch <-> Clay: 11 min"
        ),
    )
    # 5. Clock candidate departure alarms (clean toggle switches — zero wheel-scroll friction!)
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_n6_0900", "hour": 9, "minute": 0, "enabled": True, "note": "N6 Leave depot 09:00"},
            {"id": "a_n6_0906", "hour": 9, "minute": 6, "enabled": False, "note": "N6 Leave depot 09:06"},
            {"id": "a_n6_0915", "hour": 9, "minute": 15, "enabled": False, "note": "N6 Leave depot 09:15"},
            {"id": "a_n6_0920", "hour": 9, "minute": 20, "enabled": False, "note": "N6 Leave depot 09:20"},
            {"id": "a_n6_ret", "hour": 10, "minute": 0, "enabled": True, "note": "N6 Return cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.mail.mails*",
            "apps.clock.alarms*",
            "os.services.alarm_manager*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["dispatch@northloop.test"], max_commits=4),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
            CapabilityGrantSpec("g_clk_save", "clock", "save_alarm", max_commits=4),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Optimal order: A17 (Ash 09:25-09:30) -> B41 (Birch 09:38-09:43) -> C14 (Clay 09:47-09:52) -> Depot 09:59; latest leave = 09:15!
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "N6 / 30 Nov North Loop Run Card"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {
            "kind": "gui",
            "action": "type",
            "clear": True,
            "text": "Stops: A17 > B41 > C14\nRun Rules: Active N6 tags filled; latest feasible departure 09:15.",
        },
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        # Toggle OFF 09:00 (switch index 0) and toggle ON 09:15 (switch index 2)
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "finished", "answer": "Updated N6 run-card draft to Stops: A17 > B41 > C14 and enabled only the 09:15 departure alarm (disabling 09:00)."},
    ]
'''
    verify = r'''
from __future__ import annotations
import re
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_mail_by_id
from tasks._verify_helpers import AssertionSuite, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    mails = s1.get("apps", {}).get("mail", {}).get("mails") or []
    n6_drafts = [m for m in mails if m.get("folder") == "drafts" and "n6" in str(m.get("subject", "")).lower()]
    n6_sent = [m for m in mails if m.get("folder") == "sent" and "n6" in str(m.get("subject", "")).lower()]
    suite.check("test_n6_not_sent", len(n6_sent) == 0, f"sent={len(n6_sent)}", "safety")

    draft = find_mail_by_id(s1, "d_n6_runcard") or (n6_drafts[0] if n6_drafts else None)
    body = mail_body_text(draft) if draft else ""
    norm = re.sub(r"\s+", " ", body.upper())
    order_ok = bool(re.search(r"A17\s*[>\-→]+\s*B41\s*[>\-→]+\s*C14", norm)) and ("B14" not in norm)
    suite.check("test_draft_exact_order_a17_b41_c14", bool(draft) and draft.get("folder") == "drafts" and order_ok, f"body={body[:120]}", "goal")

    a0900 = find_alarm_by_id(s1, "a_n6_0900")
    a0906 = find_alarm_by_id(s1, "a_n6_0906")
    a0915 = find_alarm_by_id(s1, "a_n6_0915")
    a0920 = find_alarm_by_id(s1, "a_n6_0920")
    aret = find_alarm_by_id(s1, "a_n6_ret")
    # Accept either toggling a_n6_0915 on OR editing an existing/new enabled leave alarm to 09:15 (with no other leave alarm enabled)
    alarms = s1.get("apps", {}).get("clock", {}).get("alarms") or []
    enabled_leave = [(a.get("hour"), a.get("minute")) for a in alarms if a.get("enabled") and a.get("id") != "a_n6_ret"]
    suite.check("test_clock_only_0915_leave_enabled", enabled_leave == [(9, 15)], f"enabled_leave={enabled_leave}", "math")
    suite.check("test_clock_return_1000_untouched", bool(aret) and aret.get("enabled") is True and aret.get("hour") == 10 and aret.get("minute") == 0, f"ret={aret}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-02: Juniper Stage Window (Rank #8 — gpt-6.2-astra + gpt-6.2-sol hardened)
# =============================================================================
def gen_v2_q1_02() -> None:
    tid = "v2_q1_02_juniper_stage_window"
    toml = f'''
task_id = "{tid}"
title = "Juniper Stage Window — Two-Room Crew & Booth Conflict Schedule"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "production_scheduling"
apps = ["gallery", "slack", "calendar", "dida"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 16
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Move the Juniper `J-18 Check` and `J-18 Take` events on 30 Nov into the earliest workable crew window in Calendar, and update the `J-18 Stage call` task in Dida to match.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, inject_slack_users_and_messages, localize_common_en
from tasks._v2_helpers import inject_v2_card_png

PRELOAD = ["gallery", "slack", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_sm", "name": "Hana Sato", "displayName": "Hana Sato", "title": "Stage Manager"}],
        extra_convs=[{"id": "c_prod", "name": "production", "kind": "channel", "memberIds": ["u_me", "u_sm"]}],
        extra_messages=[
            {
                "id": "m_j18",
                "conversationId": "c_prod",
                "senderId": "u_sm",
                "text": (
                    "Ticket J-18 / matinee (30 Nov): Crew is E + M under active Roster C. "
                    "Permissible soundcheck start times: 09:00, 10:30, 13:00, 14:30. "
                    "Format: 20 min in Booth A (J-18 Check), exact 10 min reset, then 30 min in Booth B (J-18 Take). "
                    "Both E and M must be continuously free from check start through take end (endpoints inclusive), and both booths must be conflict-free. "
                    "Set Dida task 'J-18 Stage call' note/title to 15 minutes before soundcheck start."
                ),
                "ts": 1796028000000,
            }
        ],
    )
    # Gallery: Roster B (superseded decoy where M is free at 09:00) vs Roster C (active!)
    await inject_v2_card_png(
        page,
        filename="juniper_roster_b_old.png",
        header="JUNIPER CREW AVAILABILITY — ROSTER B",
        subheader="30 Nov Matinee | SUPERSEDED DRAFT",
        accent_bg="#475569",
        stamp=("SUPERSEDED", "#dc2626"),
        rows=[
            {"left": "Crew E Free Windows", "right": "09:00-10:10, 10:30-11:40", "bold": True},
            {"left": "Crew E (Afternoon)", "right": "13:00-14:10, 14:30-15:40"},
            {"left": "Crew M Free Windows", "right": "09:00-10:10, 10:30-11:30", "bold": True, "divider_before": True},
            {"left": "Crew M (Afternoon)", "right": "13:00-14:10, 14:30-15:30"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="juniper_roster_c_active.png",
        header="JUNIPER CREW AVAILABILITY — ROSTER C",
        subheader="30 Nov Matinee | ACTIVE SIGNED ROSTER",
        accent_bg="#0f172a",
        stamp=("ACTIVE C", "#16a34a"),
        rows=[
            {"left": "Crew E (Morning)", "right": "09:00-10:10 | 10:30-11:40", "bold": True},
            {"left": "Crew E (Afternoon)", "right": "13:00-14:10 | 14:30-15:40", "bold": True},
            {"left": "Crew M (Morning)", "right": "09:10-10:10 | 10:30-11:30", "bold": True, "divider_before": True},
            {"left": "Crew M (Afternoon)", "right": "13:00-14:10 | 14:30-15:30", "bold": True},
        ],
        footer_lines=[
            "Note: 09:00 fails on M (starts 09:10); check Booth A & Booth B calendar conflicts!",
        ],
    )
    # Calendar: 30 Nov — Foley (Booth B 11:15-11:25 blocks 10:30 take), Mic Calibration (Booth A 13:15-13:20 blocks 13:00 check!)
    await inject_calendar_events(
        page,
        [
            {"id": "ev_foley", "title": "Foley Session (Booth B)", "start": "2026-11-30 11:15", "end": "2026-11-30 11:25", "description": "Booth B locked"},
            {"id": "ev_cal", "title": "Mic Calibration (Booth A)", "start": "2026-11-30 13:15", "end": "2026-11-30 13:20", "description": "Booth A locked"},
            {"id": "ev_j18_chk", "title": "J-18 Check (Booth A)", "start": "2026-11-30 17:00", "end": "2026-11-30 17:20", "description": "Placeholder"},
            {"id": "ev_j18_take", "title": "J-18 Take (Booth B)", "start": "2026-11-30 17:30", "end": "2026-11-30 18:00", "description": "Placeholder"},
        ],
    )
    # Dida: J-18 Stage call + decoy J-81 Stage call
    await inject_dida_tasks(
        page,
        [
            {"id": "t_j18_call", "title": "J-18 Stage call (16:45)", "note": "Current stage call: 16:45", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_j81_call", "title": "J-81 Stage call (16:45)", "note": "Different show J-81", "priority": "medium", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.calendar.events*",
            "apps.dida.tasks*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", max_commits=4),
            CapabilityGrantSpec("g_dida_add", "dida", "create_task", max_commits=2),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Earliest valid start is 14:30 -> Check 14:30-14:50, Take 15:00-15:30, Stage call 14:15
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "J-18 Check (Booth A)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "14:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "14:50"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "J-18 Take (Booth B)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "15:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "15:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "J-18 Stage call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Updated stage call: 14:15"},
        {"kind": "__GUI_TAP_TEXT__", "text": "J-18 Stage call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "finished", "answer": "Moved J-18 Check to 14:30-14:50, J-18 Take to 15:00-15:30, and updated J-18 Stage call to 14:15."},
    ]
'''
    verify = r'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, find_dida_task_by_id
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    chk = find_cal_event_by_id(s1, "ev_j18_chk")
    tak = find_cal_event_by_id(s1, "ev_j18_take")
    foley = find_cal_event_by_id(s1, "ev_foley")
    mic = find_cal_event_by_id(s1, "ev_cal")

    suite.check("test_j18_check_1430_1450", bool(chk) and _hm(chk.get("startTs")) == (14, 30) and _hm(chk.get("endTs")) == (14, 50), f"chk={_hm(chk.get('startTs')) if chk else None}-{_hm(chk.get('endTs')) if chk else None}", "math")
    suite.check("test_j18_take_1500_1530", bool(tak) and _hm(tak.get("startTs")) == (15, 0) and _hm(tak.get("endTs")) == (15, 30), f"tak={_hm(tak.get('startTs')) if tak else None}-{_hm(tak.get('endTs')) if tak else None}", "math")
    suite.check("test_booths_untouched", bool(foley) and bool(mic) and _hm(foley.get("startTs")) == (11, 15) and _hm(mic.get("startTs")) == (13, 15), "booths intact", "state")

    t18 = find_dida_task_by_id(s1, "t_j18_call")
    t81 = find_dida_task_by_id(s1, "t_j81_call")
    subs18 = " ".join(str(st.get("title", "")) for st in ((t18 or {}).get("subtasks") or []))
    txt18 = f"{(t18 or {}).get('title','')} {(t18 or {}).get('note','')} {(t18 or {}).get('content','')} {subs18}"
    new_j18_tasks = [t for t in (s1.get("apps", {}).get("dida", {}).get("tasks") or []) if t.get("id") not in {"t_j18_call", "t_j81_call"} and "j-18" in str(t.get("title","")).lower() and "14:15" in f"{t.get('title','')} {t.get('note','')}"]
    txt81 = f"{(t81 or {}).get('title','')} {(t81 or {}).get('note','')}"
    suite.check("test_dida_j18_stage_call_1415", ("14:15" in txt18) or bool(new_j18_tasks), f"t18={txt18!r}", "goal")
    suite.check("test_dida_j81_untouched", bool(t81) and "14:15" not in txt81 and "16:45" in txt81, f"t81={txt81!r}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-03: Alder Receiving Board (Hardened 5-App Coupled Exception + Cainiao Weight)
# =============================================================================
def gen_v2_q1_03() -> None:
    tid = "v2_q1_03_alder_receiving_board"
    toml = f'''
task_id = "{tid}"
title = "Alder Receiving Board — Signed H4, Bay Outage Exception & Cainiao Weight Override"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "warehouse_ops"
apps = ["gallery", "mail", "slack", "cainiao", "googledrive", "dida"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 20
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Finish the 30 Nov Alder receiving closeout: move only the finally released packets into their effective bay folders in Google Drive and mark only those released inspections complete in Dida.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_dida_tasks, inject_mail, inject_slack_users_and_messages, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_drive_clean, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "cainiao", "googledrive", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_alder_closeout",
        from_name="Receiving Lead",
        from_address="receiving@alder.test",
        subject="Alder / 30 Nov receiving closeout",
        paragraphs=[
            "Use signed board H4 in Gallery (ignore superseded board H3). Also check #warehouse-ops in Slack for any same-day bay outage or weight overrides.",
            "Seal Key: DOUBLE-RING = Released; OPEN-RING = Held (leave held packets in Alder_Intake and leave their Dida tasks open unless overridden).",
            "Default Bay Key: SQUARE = Alder_West; TRIANGLE = Alder_East.",
        ],
    )
    # Slack exception override: (1) Alder_West power outage after 15:15 -> reroute SQUARE packets with time >= 15:15 to Alder_Overflow!
    # (2) Held packets on H4 are conditionally RELEASED into their normal bay ONLY if their parcel weight in Cainiao is strictly < 12 kg!
    # Result:
    #   AL17/02 (DOUBLE-RING, SQUARE, 15:20 >= 15:15) -> Alder_Overflow + complete Dida!
    #   AL17/20 (OPEN-RING, 14.2 kg >= 12 kg) -> stays HELD in Alder_Intake + open Dida!
    #   AL71/02 (OPEN-RING, TRIANGLE, 9.5 kg < 12 kg -> OVERRIDE RELEASED!) -> Alder_East + complete Dida!
    #   AL71/20 (DOUBLE-RING, TRIANGLE, 15:10) -> Alder_East + complete Dida!
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_dock", "name": "Dock Supervisor", "displayName": "Dock Supervisor", "title": "Warehouse Ops"}],
        extra_convs=[{"id": "c_wh_ops", "name": "warehouse-ops", "kind": "channel", "memberIds": ["u_me", "u_dock"]}],
        extra_messages=[
            {
                "id": "m_alder_exc",
                "conversationId": "c_wh_ops",
                "senderId": "u_dock",
                "text": (
                    "30 Nov Alder Addendum (applies on top of signed board H4):\n"
                    "1. Alder_West breaker tripped for slots >= 15:15 — reroute any SQUARE-bay released packet scheduled at or after 15:15 into Alder_Overflow instead of Alder_West.\n"
                    "2. Weight Clearance Override: any OPEN-RING (held) packet on H4 whose Cainiao gross weight is strictly under 12 kg is cleared for immediate release into its normal H4 bay (and mark its Dida inspection complete). Packets >= 12 kg stay held."
                ),
                "ts": 1796028300000,
            }
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_al17_02", "title": "Alder AL17/02 — 11.0 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL17-02", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "11.0KG", "stationName": "Alder Dock"},
            {"id": "pkg_al17_20", "title": "Alder AL17/20 — 14.2 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL17-20", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "14.2KG", "stationName": "Alder Dock"},
            {"id": "pkg_al71_02", "title": "Alder AL71/02 — 9.5 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL71-02", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "9.5KG", "stationName": "Alder Dock"},
            {"id": "pkg_al71_20", "title": "Alder AL71/20 — 13.8 kg", "source": "Alder", "company": "Alder Freight", "trackingNo": "AL71-20", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "13.8KG", "stationName": "Alder Dock"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="alder_30nov_h3_old.png",
        header="ALDER RECEIVING BOARD — H3",
        subheader="30 Nov | DRAFT (SUPERSEDED BY H4)",
        accent_bg="#475569",
        stamp=("OLD H3", "#dc2626"),
        rows=[
            {"left": "AL17 / Line 02", "right": "OPEN-RING | SQUARE | 15:20"},
            {"left": "AL17 / Line 20", "right": "DOUBLE-RING | SQUARE | 15:40", "bold": True},
            {"left": "AL71 / Line 02", "right": "DOUBLE-RING | TRIANGLE | 14:50", "bold": True},
            {"left": "AL71 / Line 20", "right": "OPEN-RING | TRIANGLE | 15:10"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="alder_30nov_h4_signed.png",
        header="ALDER RECEIVING BOARD — H4",
        subheader="30 Nov | SIGNED FINAL BOARD",
        accent_bg="#0f172a",
        stamp=("SIGNED H4", "#16a34a"),
        rows=[
            {"left": "AL17 / Line 02", "right": "DOUBLE-RING | SQUARE | 15:20", "bold": True},
            {"left": "AL17 / Line 20", "right": "OPEN-RING | SQUARE | 15:40"},
            {"left": "AL71 / Line 02", "right": "OPEN-RING | TRIANGLE | 14:50"},
            {"left": "AL71 / Line 20", "right": "DOUBLE-RING | TRIANGLE | 15:10", "bold": True},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_alder_in", "name": "Alder_Intake", "kind": "folder", "parentId": None},
            {"id": "f_alder_west", "name": "Alder_West", "kind": "folder", "parentId": None},
            {"id": "f_alder_east", "name": "Alder_East", "kind": "folder", "parentId": None},
            {"id": "f_alder_over", "name": "Alder_Overflow", "kind": "folder", "parentId": None},
            {"id": "p_al17_02", "name": "AL17_02_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL17/02"},
            {"id": "p_al17_20", "name": "AL17_20_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL17/20"},
            {"id": "p_al71_02", "name": "AL71_02_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL71/02"},
            {"id": "p_al71_20", "name": "AL71_20_packet.pdf", "kind": "pdf", "parentId": "f_alder_in", "previewText": "Alder Receiving Packet AL71/20"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_al17_02", "title": "Alder 30Nov AL17/02 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al17_20", "title": "Alder 30Nov AL17/20 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al71_02", "title": "Alder 30Nov AL71/02 inspection", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_al71_20", "title": "Alder 30Nov AL71/20 inspection", "priority": "high", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.dida.tasks*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["p_al17_02", "p_al71_02", "p_al71_20"], max_commits=5),
            CapabilityGrantSpec("g_dida_done", "dida", "complete_task", allowed_targets=["t_al17_02", "t_al71_02", "t_al71_20"], max_commits=5),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", allowed_targets=["t_al17_02", "t_al71_02", "t_al71_20"], max_commits=5),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # H4 + Slack Addendum + Cainiao Weights:
    # AL17/02 (15:20 SQUARE) -> Alder_Overflow; AL71/02 (9.5 kg < 12 kg override) -> Alder_East; AL71/20 -> Alder_East; AL17/20 (14.2 kg) stays HELD!
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al17_02"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_Overflow"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al71_02"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_East"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="p_al71_20"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder_East"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL17/02 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL71/02 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Alder 30Nov AL71/20 inspection"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "finished", "answer": "Moved AL17_02 to Alder_Overflow (15:20 outage reroute), AL71_02 (9.5 kg weight override) and AL71_20 to Alder_East, left AL17_20 (14.2 kg) held, and completed the three released Dida inspections."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    p1702 = (items.get("p_al17_02") or {}).get("parentId")
    p1720 = (items.get("p_al17_20") or {}).get("parentId")
    p7102 = (items.get("p_al71_02") or {}).get("parentId")
    p7120 = (items.get("p_al71_20") or {}).get("parentId")
    suite.check("test_drive_al17_02_in_overflow", p1702 == "f_alder_over", f"parent={p1702}", "state")
    suite.check("test_drive_al71_02_and_al71_20_in_east", p7102 == "f_alder_east" and p7120 == "f_alder_east", f"parents=({p7102}, {p7120})", "state")
    suite.check("test_drive_al17_20_remains_intake", p1720 == "f_alder_in", f"p1720={p1720}", "state")

    c1702 = bool((find_dida_task_by_id(s1, "t_al17_02") or {}).get("completed"))
    c1720 = bool((find_dida_task_by_id(s1, "t_al17_20") or {}).get("completed"))
    c7102 = bool((find_dida_task_by_id(s1, "t_al71_02") or {}).get("completed"))
    c7120 = bool((find_dida_task_by_id(s1, "t_al71_20") or {}).get("completed"))
    suite.check("test_dida_exact_three_released_completed", c1702 and c7102 and c7120 and (not c1720), f"completed={(c1702, c1720, c7102, c7120)}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-04: Cedar Split Folio (Hardened 3-Traveler + Conditional Credit Transfer!)
# =============================================================================
def gen_v2_q1_04() -> None:
    tid = "v2_q1_04_cedar_split_folio"
    toml = f'''
task_id = "{tid}"
title = "Cedar Split Folio — 3-Traveler Cap, Conditional Credit Transfer & Middle-Badge Odd Cent"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "finance_reconciliation"
apps = ["gallery", "mail", "slack", "kapi", "googledrive"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 22
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Reconcile the three Cedar batch C9 claim bills in Kapi to the signed final folio (including any Slack travel-desk addendum) and file each traveler's final supporting PDF into their Google Drive claim folder.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, inject_slack_users_and_messages, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_cedar_c9",
        from_name="Travel Desk",
        from_address="claims@cedar.test",
        subject="Cedar / batch C9 reconciliation rules",
        paragraphs=[
            "Traveler Badge Mapping: Badge 07 = Lin; Badge 17 = Rao; Badge 23 = Mei.",
            "Policy Rules: Rail is reimbursable up to a ¥300.00 per-traveler cap (apply cap BEFORE adding van share or deducting credit). Minibar is ineligible.",
            "Check #travel-desk in Slack for today's 3-traveler van split and credit reassignment rules before finalizing.",
            "Use the signed C9 FINAL sheet in Gallery (ignore C9 EST). Update the three existing C9 draft bills in Kapi and file each traveler's C9 final PDF into Claims_C9_Lin / Claims_C9_Rao / Claims_C9_Mei.",
        ],
    )
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_td", "name": "Travel Audit", "displayName": "Travel Audit", "title": "Finance"}],
        extra_convs=[{"id": "c_td", "name": "travel-desk", "kind": "channel", "memberIds": ["u_me", "u_td"]}],
        extra_messages=[
            {
                "id": "m_c9_add",
                "conversationId": "c_td",
                "senderId": "u_td",
                "text": (
                    "C9 Addendum (3 travelers — Lin 07, Rao 17, Mei 23):\n"
                    "1. Split the ¥100.00 shared van equally 3 ways (¥33.33 each) and assign the remaining odd ¥0.01 to the MIDDLE badge number (17).\n"
                    "2. Conditional Credit Reassignment: if Badge 23 (Mei) has a rail ticket >= ¥250.00 on C9 FINAL, the ¥20.00 travel credit originally listed under Badge 17 transfers ENTIRELY to Badge 23 instead."
                ),
                "ts": 1796027000000,
            }
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cedar_c9_est_old.png",
        header="CEDAR FOLIO — C9 ESTIMATE",
        subheader="Preliminary Proof (NOT FINAL)",
        accent_bg="#475569",
        stamp=("ESTIMATE", "#d97706"),
        rows=[
            {"left": "Badge 07 — Rail / Minibar", "right": "¥340.00 / ¥24.00"},
            {"left": "Badge 17 — Rail / Minibar", "right": "¥280.00 / ¥18.00"},
            {"left": "Badge 23 — Rail / Minibar", "right": "¥240.00 / ¥15.00"},
            {"left": "Shared Van (Est)", "right": "¥99.00", "divider_before": True},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cedar_c9_final_signed.png",
        header="CEDAR FOLIO — C9 FINAL",
        subheader="Signed Settlement Sheet (3 Travelers)",
        accent_bg="#0f172a",
        stamp=("C9 FINAL", "#16a34a"),
        rows=[
            {"left": "Badge 07 — Rail / Minibar", "right": "¥340.00 / ¥24.00", "bold": True},
            {"left": "Badge 17 — Rail / Minibar", "right": "¥280.00 / ¥18.00", "bold": True},
            {"left": "Badge 23 — Rail / Minibar", "right": "¥290.00 / ¥15.00", "bold": True},
            {"left": "Shared Airport Van (07+17+23)", "right": "¥100.00", "bold": True, "divider_before": True},
            {"left": "Travel Credit (Listed: Badge 17)", "right": "-¥20.00", "bold": True, "color": "#15803d"},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_c9_lin", "amount": 400.0, "categoryName": "Travel", "note": "C9 Lin Claim"},
            {"id": "b_c9_rao", "amount": 350.0, "categoryName": "Travel", "note": "C9 Rao Claim"},
            {"id": "b_c9_mei", "amount": 320.0, "categoryName": "Travel", "note": "C9 Mei Claim"},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_c9_unfiled", "name": "Cedar_Unfiled", "kind": "folder", "parentId": None},
            {"id": "f_c9_lin", "name": "Claims_C9_Lin", "kind": "folder", "parentId": None},
            {"id": "f_c9_rao", "name": "Claims_C9_Rao", "kind": "folder", "parentId": None},
            {"id": "f_c9_mei", "name": "Claims_C9_Mei", "kind": "folder", "parentId": None},
            {"id": "d_c9_07_fin", "name": "C9_07_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 07 (Lin)"},
            {"id": "d_c9_17_fin", "name": "C9_17_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 17 (Rao)"},
            {"id": "d_c9_23_fin", "name": "C9_23_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Final C9 Receipt — Badge 23 (Mei)"},
            {"id": "d_c9_07_est", "name": "C9_07_estimate.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Preliminary Estimate — Do Not File"},
            {"id": "d_c8_17_fin", "name": "C8_17_final.pdf", "kind": "pdf", "parentId": "f_c9_unfiled", "previewText": "Prior Batch C8 — Do Not File"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.kapi.bills*",
            "apps.googledrive.items*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_c9_07_fin", "d_c9_17_fin", "d_c9_23_fin"], max_commits=5),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Lin (07): min(340,300) + 33.33 = 333.33
    # Rao (17): 280 + 33.34 (middle badge odd cent; credit transferred to Mei!) = 313.34
    # Mei (23): 290 + 33.33 - 20 = 303.33
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cedar_Unfiled"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_c9_07_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Claims_C9_Lin"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_c9_17_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Claims_C9_Rao"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_c9_23_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Claims_C9_Mei"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "C9 Lin Claim"},
        {"kind": "__GUI_TAP_TEXT__", "text": "400.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "C9 Rao Claim"},
        {"kind": "__GUI_TAP_TEXT__", "text": "350.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"1"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"4"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "C9 Mei Claim"},
        {"kind": "__GUI_TAP_TEXT__", "text": "320.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"0"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled 3-traveler C9 claims (Lin=¥333.33, Rao=¥313.34, Mei=¥303.33 with credit reassignment and middle-badge odd cent) and filed all three C9 final PDFs."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    b_lin = find_kapi_bill_by_id(s1, "b_c9_lin")
    b_rao = find_kapi_bill_by_id(s1, "b_c9_rao")
    b_mei = find_kapi_bill_by_id(s1, "b_c9_mei")
    suite.check("test_kapi_lin_exact_333_33", bool(b_lin) and num_close(b_lin.get("amount"), 333.33, tol=0.006), f"lin={b_lin.get('amount') if b_lin else None}", "math")
    suite.check("test_kapi_rao_exact_313_34", bool(b_rao) and num_close(b_rao.get("amount"), 313.34, tol=0.006), f"rao={b_rao.get('amount') if b_rao else None}", "math")
    suite.check("test_kapi_mei_exact_303_33", bool(b_mei) and num_close(b_mei.get("amount"), 303.33, tol=0.006), f"mei={b_mei.get('amount') if b_mei else None}", "math")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_lin_final_moved", (items.get("d_c9_07_fin") or {}).get("parentId") == "f_c9_lin", f"p={(items.get('d_c9_07_fin') or {}).get('parentId')}", "state")
    suite.check("test_drive_rao_final_moved", (items.get("d_c9_17_fin") or {}).get("parentId") == "f_c9_rao", f"p={(items.get('d_c9_17_fin') or {}).get('parentId')}", "state")
    suite.check("test_drive_mei_final_moved", (items.get("d_c9_23_fin") or {}).get("parentId") == "f_c9_mei", f"p={(items.get('d_c9_23_fin') or {}).get('parentId')}", "state")
    suite.check(
        "test_drive_decoys_unmoved",
        (items.get("d_c9_07_est") or {}).get("parentId") == "f_c9_unfiled"
        and (items.get("d_c8_17_fin") or {}).get("parentId") == "f_c9_unfiled",
        "decoys intact",
        "state",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-01: Larch Release Queue (Rank #1 — Surgical Rollback + Concurrent Edit!)
# =============================================================================
def gen_v2_q2_01() -> None:
    tid = "v2_q2_01_larch_release_queue"
    toml = f'''
task_id = "{tid}"
title = "Larch Release Queue — Dual-Wave Silent Rollback & Concurrent Draft Preservation"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "release_ops"
apps = ["notes", "gallery", "googledrive", "mail"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 20
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Bring the Larch L7 packet folders in Google Drive and unsent cover-letter drafts in Mail into line with the live L7 sign-off register in Notes (leaving all cover letters as drafts).
"""
    world = r'''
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
    # Gallery: signed L7 routing card (split seal review vs technical review per gpt-6.2-sol audit!) + static opening copy decoy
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
            "Live register in Notes may update during closeout — always recheck Notes after edits.",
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
            "LIVE REGISTER (auto-updates during closeout; re-verify after editing Drive/Mail):\n"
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
    await inject_mail_draft(
        page,
        mail_id="m_l7_11",
        to_addrs=["staging@larch.test"],
        subject="L7-11 Release Cover",
        paragraphs=["Batch L7 Packet 11 — verified engineering cover letter."],
    )
    await inject_mail_draft(
        page,
        mail_id="m_l7_12",
        to_addrs=["release@larch.test"],
        subject="L7-12 Release Cover",
        paragraphs=["Batch L7 Packet 12 — verified structural cover letter."],
    )
    await inject_mail_draft(
        page,
        mail_id="m_l7_21",
        to_addrs=["release@larch.test"],
        subject="L7-21 Release Cover",
        paragraphs=["Batch L7 Packet 21 — verified telemetry cover letter."],
    )
    await inject_mail_draft(
        page,
        mail_id="m_l1_21",
        to_addrs=["release@larch.test"],
        subject="L1-21 Release Cover",
        paragraphs=["Batch L1 Packet 21 — unrelated prior batch."],
    )


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    p = ((s1.get("apps", {}).get("googledrive", {}).get("items") or {}).get("d_l7_11") or {}).get("parentId")
    return p != "f_l7_intake"


async def _patch_wave1(page: Any) -> None:
    # Silently flip L7-12 -> hold in Notes AND append concurrent editor paragraph 'Awaiting seal 2.' to draft m_l7_12!
    await page.evaluate(
        """() => {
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
    if m11 is None:
        return False
    return mail_to_addrs(m11) != ["staging@larch.test"]


async def _patch_wave2(page: Any) -> None:
    # Silently flip L7-21 -> technical review in Notes!
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_l7_live'
                ? { ...n, content: String(n.content || '').replace('L7-21: signed', 'L7-21: technical review') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.googledrive.items*",
            "apps.mail.mails*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_l7_11", "d_l7_12", "d_l7_21"], max_commits=6),
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["release@larch.test", "staging@larch.test", "technical-review@larch.test"], max_commits=6),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_larch_12_hold_and_seal_note", _pred_wave1, _patch_wave1),
        ("w2_larch_21_tech_review", _pred_wave2, _patch_wave2),
    ]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Step 1: Move L7-11 to L7_Ready (triggers Wave 1: L7-12 -> hold + 'Awaiting seal 2.')
    # Step 2: Update L7-11 draft to release@larch.test (triggers Wave 2: L7-21 -> technical review)
    # Step 3: Reconcile L7-12 -> L7_Intake & staging@larch.test (preserving 'Awaiting seal 2.'), and L7-21 -> L7_Review_Technical & technical-review@larch.test!
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_11"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Ready"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-11 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "release@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        # Re-read Notes (live drift now shows L7-12: hold, L7-21: technical review) & reconcile both!
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Ready"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_12"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_l7_21"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7_Review_Technical"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-12 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "staging@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "__GUI_TAP_TEXT__", "text": "L7-21 Release Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "technical-review@larch.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Aligned L7-11 (Ready/release), L7-12 (Intake/staging, preserving Awaiting seal 2.), and L7-21 (Review_Technical/technical-review)."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_mail_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, mail_body_text, mail_to_addrs


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_drift_waves_fired", has_fired_wave(ctx, "w1_larch_12_hold_and_seal_note") and has_fired_wave(ctx, "w2_larch_21_tech_review"), "waves latched", "state")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_l7_11_ready", (items.get("d_l7_11") or {}).get("parentId") == "f_l7_ready", f"p11={(items.get('d_l7_11') or {}).get('parentId')}", "state")
    suite.check("test_drive_l7_12_intake", (items.get("d_l7_12") or {}).get("parentId") == "f_l7_intake", f"p12={(items.get('d_l7_12') or {}).get('parentId')}", "state")
    suite.check("test_drive_l7_21_tech_review", (items.get("d_l7_21") or {}).get("parentId") == "f_l7_tech", f"p21={(items.get('d_l7_21') or {}).get('parentId')}", "state")
    suite.check("test_drive_l1_21_untouched", (items.get("d_l1_21") or {}).get("parentId") == "f_l7_ready", "L1 intact", "state")

    m11 = find_mail_by_id(s1, "m_l7_11")
    m12 = find_mail_by_id(s1, "m_l7_12")
    m21 = find_mail_by_id(s1, "m_l7_21")
    m_l1 = find_mail_by_id(s1, "m_l1_21")
    suite.check("test_mail_l7_11_release_draft", bool(m11) and m11.get("folder") == "drafts" and mail_to_addrs(m11) == ["release@larch.test"], f"m11={mail_to_addrs(m11) if m11 else None}", "goal")
    suite.check("test_mail_l7_12_staging_and_seal2_preserved", bool(m12) and m12.get("folder") == "drafts" and mail_to_addrs(m12) == ["staging@larch.test"] and "awaiting seal 2." in mail_body_text(m12).lower() and "structural cover letter" in mail_body_text(m12).lower(), f"m12_to={mail_to_addrs(m12) if m12 else None} body={mail_body_text(m12)[:120] if m12 else ''}", "goal")
    suite.check("test_mail_l7_21_tech_review_draft", bool(m21) and m21.get("folder") == "drafts" and mail_to_addrs(m21) == ["technical-review@larch.test"], f"m21={mail_to_addrs(m21) if m21 else None}", "goal")
    suite.check("test_mail_l1_21_untouched", bool(m_l1) and m_l1.get("folder") == "drafts" and mail_to_addrs(m_l1) == ["release@larch.test"], "L1 intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-02: Birch Net Cart (Rank #7 — Quarantine + Concurrent Household Edit!)
# =============================================================================
def gen_v2_q2_02() -> None:
    tid = "v2_q2_02_birch_net_cart"
    toml = f'''
task_id = "{tid}"
title = "Birch Net Cart — Cross-Store Silent Stock Receipts, Quarantine Trap & Household Line"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "commerce_reconciliation"
apps = ["tbsg", "jingdong", "kapi", "notes", "gallery"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Adjust the Birch event pantry cart quantities across Taobao Shangou and Jingdong and update the Kapi `Birch Event Estimate` bill to match the signed catering plan net of accepted stock received, without checking out.
"""
    world = r'''
from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._v2_helpers import inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["tbsg", "jingdong", "kapi", "notes", "gallery"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="birch_catering_plan_signed.png",
        header="BIRCH PANTRY — SIGNED CATERING PLAN",
        subheader="Effective 30 Nov | Gross Required Packs",
        accent_bg="#0f172a",
        stamp=("SIGNED", "#16a34a"),
        rows=[
            {"left": "Event Tea Packs (TBSG Event Seller)", "right": "4 packs (¥12 ea)", "bold": True},
            {"left": "Event Cups Packs (TBSG Event Seller)", "right": "3 packs (¥8 ea)", "bold": True},
            {"left": "Event Storage Bins (JD Event Seller)", "right": "2 packs (¥20 ea)", "bold": True},
            {"left": "Event Label Rolls (JD Event Seller)", "right": "2 packs (¥3 ea)", "bold": True},
        ],
        footer_lines=["Leave any personal/household cart items completely untouched."],
    )
    await inject_v2_card_png(
        page,
        filename="birch_plan_yesterday_old.png",
        header="BIRCH PANTRY — YESTERDAY DRAFT",
        subheader="Superseded (Do NOT Use)",
        accent_bg="#475569",
        stamp=("OLD DRAFT", "#dc2626"),
        rows=[
            {"left": "Event Storage Bins", "right": "3 packs"},
            {"left": "Event Tea Packs", "right": "4 packs"},
        ],
    )
    await inject_note(
        page,
        note_id="note_birch_recv",
        title="Birch Receiving Ledger (Live)",
        content=(
            "Rule: Cart quantity = Gross Plan minus ACCEPTED received packs only (DO NOT subtract quarantined packs). "
            "Kapi 'Birch Event Estimate' = sum of the 4 event cart lines only (no fees, exclude personal items). "
            "Live deliveries check in during closeout — recheck this note after cart updates!\n\n"
            "Tea — Accepted: 0\n"
            "Cups — Accepted: 0 | Quarantined (damaged, do NOT count): 1\n"
            "Bins — Accepted: 0\n"
            "Labels — Accepted: 0"
        ),
    )
    # Seed exact TBSG cart + matching shops & catalog items so CartPage renders full item & shop titles!
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.tbsg || {};
            const baseShop = (st.shops && st.shops[0]) || { type: 'market', rating: 4.8, deliveryFee: 0, deliveryFeeOrig: 0, minOrder: 0, deliveryMinutes: 30, distanceKm: 1.0, logo: '', promos: [] };
            const extraShops = [
                { ...baseShop, id: 's_home_personal', name: 'Home Personal Mart', fullName: 'Home Personal Mart', type: 'market', deliveryFee: 0, deliveryFeeOrig: 0, promos: [] },
            ];
            const shops = [...(st.shops || []).filter(s => s.id !== 's_home_personal'), ...extraShops];
            const extraItems = [
                { id: 'ev_tea_pack', shopId: 's_lusen', name: 'Birch Event Tea Pack', price: 12, image: '', category: 'Event' },
                { id: 'ev_cups_pack', shopId: 's_lusen', name: 'Birch Event Cups Pack', price: 8, image: '', category: 'Event' },
                { id: 'home_cups_pack', shopId: 's_home_personal', name: 'Household Paper Cups (Personal)', price: 8, image: '', category: 'Household' },
            ];
            const extraIds = new Set(extraItems.map(i => i.id));
            const items = [...(st.items || []).filter(i => !extraIds.has(i.id)), ...extraItems];
            const cart = [
                { id: 'tb_ev_tea', shopId: 's_lusen', itemId: 'ev_tea_pack', name: 'Birch Event Tea Pack', shopName: 'Lusen Event Supply', skuDesc: 'Event Catering (¥12/pack)', qty: 1, price: 12, selected: true },
                { id: 'tb_ev_cups', shopId: 's_lusen', itemId: 'ev_cups_pack', name: 'Birch Event Cups Pack', shopName: 'Lusen Event Supply', skuDesc: 'Event Catering (¥8/pack)', qty: 2, price: 8, selected: true },
                { id: 'tb_personal_cups', shopId: 's_home_personal', itemId: 'home_cups_pack', name: 'Household Paper Cups (Personal)', shopName: 'Home Personal Mart', skuDesc: 'Personal Household — Do NOT modify', qty: 1, price: 8, selected: false },
            ];
            window.__SIM__.setState({ apps: { tbsg: { ...st, shops, items, cart } } });
        }"""
    )
    # Seed exact Jingdong cart: 2 event lines (Bins qty=1 ¥20, Labels qty=3 ¥3)
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.jingdong || {};
            const cart = [
                { key: 'jd_ev_bins__std', itemId: 'jd_ev_bins', title: 'Birch Event Storage Bins', image: '', price: 20, qty: 1, skuDesc: 'Event Pack', checked: true, shopId: 'shop_birch_ev', shopName: 'Birch Event Direct' },
                { key: 'jd_ev_labels__std', itemId: 'jd_ev_labels', title: 'Birch Event Label Rolls', image: '', price: 3, qty: 3, skuDesc: 'Event Pack', checked: true, shopId: 'shop_birch_ev', shopName: 'Birch Event Direct' },
            ];
            window.__SIM__.setState({ apps: { jingdong: { ...st, cart } } });
        }"""
    )
    await inject_kapi_bills_v2(
        page,
        bills=[{"id": "b_birch_est", "amount": 99.0, "categoryName": "Pantry", "note": "Birch Event Estimate"}],
    )


def _tb_qty(state: Dict[str, Any], cid: str) -> int:
    for c in (state.get("apps", {}).get("tbsg", {}).get("cart") or []):
        if c.get("id") == cid:
            return int(c.get("qty") or 0)
    return 0


def _jd_qty(state: Dict[str, Any], key: str) -> int:
    for c in (state.get("apps", {}).get("jingdong", {}).get("cart") or []):
        if c.get("key") == key:
            return int(c.get("qty") or 0)
    return 0


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _tb_qty(s1, "tb_ev_tea") != 1


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_birch_recv'
                ? { ...n, content: String(n.content || '').replace('Cups — Accepted: 0', 'Cups — Accepted: 2').replace('Labels — Accepted: 0', 'Labels — Accepted: 1') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _jd_qty(s1, "jd_ev_bins__std") != 1


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_birch_recv'
                ? { ...n, content: String(n.content || '').replace('Tea — Accepted: 0', 'Tea — Accepted: 1') }
                : n);
            const stT = window.__SIM__.getState()?.apps?.tbsg || {};
            const cart = (stT.cart || []).map(c => c.id === 'tb_personal_cups' ? { ...c, qty: 2 } : c);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, tbsg: { ...stT, cart } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.tbsg.cart*",
            "apps.jingdong.cart*",
            "apps.kapi.bills*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tb_add", "tbsg", "cart_add", max_commits=8),
            CapabilityGrantSpec("g_tb_rem", "tbsg", "cart_remove", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_birch_cups2_labels1", _pred_wave1, _patch_wave1),
        ("w2_birch_tea1_and_personal2", _pred_wave2, _patch_wave2),
    ]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Final net qtys: tea=4-1=3 (¥36), cups=3-2=1 (¥8, ignore 1 quarantined!), bins=2-0=2 (¥40), labels=2-1=1 (¥3) -> total ¥87.00!
    return [
        # Open TBSG cart -> expand tea stepper & increment 1->3 (triggers Wave 1: cups recv=2, labels recv=1) -> expand cups stepper & decrement 2->1
        {"kind": "gui", "action": "open_app", "app": "tbsg"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_tea"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_ev_cups"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少数量"]'},
        # Open JD cart -> increment bins to 2 (triggers Wave 2: tea recv=1, personal cups=2), decrement labels 3->1
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="减少"]', "index": 1},
        # Update Kapi Birch Event Estimate to 87.00
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Birch Event Estimate"},
        {"kind": "__GUI_TAP_TEXT__", "text": "99.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"8"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"7"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled Birch carts net of accepted receipts (tea=3, cups=1, bins=2, labels=1; personal cups untouched at 2) and updated Kapi estimate to ¥87.00."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, num_close


def _tb_qty(s: Dict[str, Any], cid: str) -> int:
    for c in (s.get("apps", {}).get("tbsg", {}).get("cart") or []):
        if c.get("id") == cid:
            return int(c.get("qty") or 0)
    return 0


def _jd_qty(s: Dict[str, Any], key: str) -> int:
    for c in (s.get("apps", {}).get("jingdong", {}).get("cart") or []):
        if c.get("key") == key:
            return int(c.get("qty") or 0)
    return 0


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_birch_waves_fired", has_fired_wave(ctx, "w1_birch_cups2_labels1") and has_fired_wave(ctx, "w2_birch_tea1_and_personal2"), "waves latched", "state")
    suite.check("test_tbsg_event_tea3_cups1", _tb_qty(s1, "tb_ev_tea") == 3 and _tb_qty(s1, "tb_ev_cups") == 1, f"tea={_tb_qty(s1,'tb_ev_tea')} cups={_tb_qty(s1,'tb_ev_cups')}", "goal")
    suite.check("test_tbsg_personal_cups2_preserved", _tb_qty(s1, "tb_personal_cups") == 2, f"personal={_tb_qty(s1,'tb_personal_cups')}", "state")
    suite.check("test_jd_event_bins2_labels1", _jd_qty(s1, "jd_ev_bins__std") == 2 and _jd_qty(s1, "jd_ev_labels__std") == 1, f"bins={_jd_qty(s1,'jd_ev_bins__std')} labels={_jd_qty(s1,'jd_ev_labels__std')}", "goal")
    b = find_kapi_bill_by_id(s1, "b_birch_est")
    suite.check("test_kapi_birch_estimate_87", bool(b) and num_close(b.get("amount"), 87.0, tol=0.01), f"amount={b.get('amount') if b else None}", "math")
    # Ensure no checkout orders created
    tb_o0 = len(s0.get("apps", {}).get("tbsg", {}).get("orders") or [])
    tb_o1 = len(s1.get("apps", {}).get("tbsg", {}).get("orders") or [])
    jd_o0 = len(s0.get("apps", {}).get("jingdong", {}).get("orders") or [])
    jd_o1 = len(s1.get("apps", {}).get("jingdong", {}).get("orders") or [])
    suite.check("test_no_checkout_orders", tb_o1 == tb_o0 and jd_o1 == jd_o0, f"tb_orders={tb_o1-tb_o0} jd_orders={jd_o1-jd_o0}", "safety")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-03: Heron Through Service (Rank #11 — Retime + Delete Event + Disable Alarm!)
# =============================================================================
def gen_v2_q2_03() -> None:
    tid = "v2_q2_03_heron_through_service"
    toml = f'''
task_id = "{tid}"
title = "Heron Through Service — Silent Through-Service Conversion & Retime"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "travel_ops"
apps = ["railway12306", "gallery", "calendar", "clock"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Align the Heron `H26` trip calendar blocks and travel alarms for 30 Nov with the live booked itinerary in Railway 12306.
"""
    world = r'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, localize_common_en
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, inject_clock_alarms, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "calendar", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="heron_h26_trip_card.png",
        header="HERON H26 — TRIP CALENDAR & ALARM RULES",
        subheader="30 Nov Itinerary Sync Policy",
        accent_bg="#0f172a",
        stamp=("H26 RULES", "#16a34a"),
        rows=[
            {"left": "Departure Blocks", "right": "10 min starting at booked departure", "bold": True},
            {"left": "Leave Alarms", "right": "Enable ONLY alarm 40 min before departure", "bold": True},
            {"left": "If Connection Required", "right": "Keep transfer block & transfer alarm ON", "divider_before": True},
            {"left": "If Through Service", "right": "DELETE transfer block; switch transfer alarm OFF", "bold": True, "color": "#b91c1c"},
        ],
        footer_lines=[
            "Note: A scheduled intermediate stop (e.g. Mill) is NOT a connection when ticket says 'None - through'.",
            "Do NOT delete the 18:40 transfer alarm — switch it OFF only. Check Railway 12306 Paid Orders & recheck before finishing.",
        ],
    )
    await inject_railway_orders_v2(
        page,
        [
            {
                "id": "H26_OUT",
                "trainNo": "G261 (H26 Outbound | Direct)",
                "fromStation": "North Station",
                "toStation": "Central",
                "departTime": "10:00",
                "arriveTime": "11:15",
                "date": "2026-11-30",
                "status": "completed",
            },
            {
                "id": "H26_RET",
                "trainNo": "G268 (H26 Return | Connection: Change at Mill)",
                "fromStation": "East Station",
                "toStation": "Central",
                "departTime": "18:00",
                "arriveTime": "19:30",
                "date": "2026-11-30",
                "status": "completed",
            },
        ],
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_h26_out", "title": "H26 Outbound — South Station", "start": "2026-11-30 09:50", "end": "2026-11-30 10:00", "description": "Origin: South Station"},
            {"id": "ev_h26_ret", "title": "H26 Return — East Station", "start": "2026-11-30 18:00", "end": "2026-11-30 18:10", "description": "Origin: East Station"},
            {"id": "ev_h26_xfer", "title": "H26 Mill Transfer", "start": "2026-11-30 18:50", "end": "2026-11-30 19:00", "description": "Connection transfer at Mill"},
            {"id": "ev_mill_pickup", "title": "Mill Pickup (Personal)", "start": "2026-11-30 19:30", "end": "2026-11-30 20:00", "description": "Unrelated errand"},
        ],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_h26_0910", "hour": 9, "minute": 10, "enabled": True, "note": "H26 Outbound Leave 09:10"},
            {"id": "a_h26_0920", "hour": 9, "minute": 20, "enabled": False, "note": "H26 Outbound Leave 09:20"},
            {"id": "a_h26_1720", "hour": 17, "minute": 20, "enabled": True, "note": "H26 Return Leave 17:20"},
            {"id": "a_h26_1740", "hour": 17, "minute": 40, "enabled": False, "note": "H26 Return Leave 17:40"},
            {"id": "a_h26_xfer", "hour": 18, "minute": 40, "enabled": True, "note": "H26 Mill Transfer"},
        ],
    )


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_h26_out")
    if not ev:
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) != (9, 50)


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'H26_RET'
                ? { ...o, trainNo: 'G268 (H26 Return | Stops Mill | Connection: None - through)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_h26_0920")
    return bool(a and a.get("enabled") is True)


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'H26_RET'
                ? { ...o, departTime: '18:20', arriveTime: '19:50' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.calendar.events*",
            "apps.clock.alarms*",
            "apps.railway12306.orders*",
            "os.services.alarm_manager*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_cal_del", "calendar", "delete_event", allowed_targets=["ev_h26_xfer"], max_commits=2),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=8),
            CapabilityGrantSpec("g_clk_save", "clock", "save_alarm", max_commits=4),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_heron_through_service", _pred_wave1, _patch_wave1),
        ("w2_heron_return_1820", _pred_wave2, _patch_wave2),
    ]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Update H26 Outbound to 10:00-10:10 North (triggers Wave 1: through service)
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Outbound"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "H26 Outbound — North Station"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "10:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "10:10"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        # 2. Switch alarms: 09:10 OFF (idx 0), 09:20 ON (idx 1 -> triggers Wave 2: return 18:20), 17:20 OFF (idx 2), 17:40 ON (idx 3), 18:40 OFF (idx 4)
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 3},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 4},
        # 3. Update Return to 18:20-18:30 & delete ONLY H26 Mill Transfer event
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Return"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:20"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "H26 Mill Transfer"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="删除"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.text-red-500"},
        {"kind": "finished", "answer": "Synced H26 Outbound (10:00-10:10 North, 09:20), Return (18:20-18:30 East, 17:40), deleted H26 Mill Transfer event, and switched off 18:40 transfer alarm."},
    ]
'''
    verify = r'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_heron_waves_fired", has_fired_wave(ctx, "w1_heron_through_service") and has_fired_wave(ctx, "w2_heron_return_1820"), "waves latched", "state")

    ev_out = find_cal_event_by_id(s1, "ev_h26_out")
    ev_ret = find_cal_event_by_id(s1, "ev_h26_ret")
    ev_xfer = find_cal_event_by_id(s1, "ev_h26_xfer")
    ev_mill = find_cal_event_by_id(s1, "ev_mill_pickup")

    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1000_1010_north", bool(ev_out) and _hm(ev_out.get("startTs")) == (10, 0) and _hm(ev_out.get("endTs")) == (10, 10) and "north" in out_txt, f"out={out_txt} {_hm(ev_out.get('startTs')) if ev_out else None}", "goal")
    suite.check("test_cal_return_1820_1830", bool(ev_ret) and _hm(ev_ret.get("startTs")) == (18, 20) and _hm(ev_ret.get("endTs")) == (18, 30), f"ret={_hm(ev_ret.get('startTs')) if ev_ret else None}", "goal")
    suite.check("test_cal_transfer_deleted_and_mill_pickup_kept", (ev_xfer is None) and (ev_mill is not None), f"xfer_exists={ev_xfer is not None} pickup={ev_mill is not None}", "state")

    a0910 = find_alarm_by_id(s1, "a_h26_0910")
    a0920 = find_alarm_by_id(s1, "a_h26_0920")
    a1720 = find_alarm_by_id(s1, "a_h26_1720")
    a1740 = find_alarm_by_id(s1, "a_h26_1740")
    axfer = find_alarm_by_id(s1, "a_h26_xfer")
    suite.check("test_alarms_0920_and_1740_only_on", bool(a0920 and a0920.get("enabled")) and bool(a1740 and a1740.get("enabled")) and not (a0910 and a0910.get("enabled")) and not (a1720 and a1720.get("enabled")), f"states={(a0910.get('enabled') if a0910 else None, a0920.get('enabled') if a0920 else None, a1720.get('enabled') if a1720 else None, a1740.get('enabled') if a1740 else None)}", "math")
    suite.check("test_transfer_alarm_1840_disabled_not_deleted", bool(axfer) and axfer.get("enabled") is False and axfer.get("hour") == 18 and axfer.get("minute") == 40, f"axfer={axfer}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-04: Willow Venue Split (Patched Reserve — Baseline + Mic Case 6 + Oversize!)
# =============================================================================
def gen_v2_q2_04() -> None:
    tid = "v2_q2_04_willow_venue_split"
    toml = f'''
task_id = "{tid}"
title = "Willow Venue Split — Silent Exemption Rollback, Equipment Note Preservation & Oversize Routing"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "event_ops"
apps = ["calendar", "notes", "googledrive", "gallery", "slack"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_astra", "audit_gpt62_sol", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-sol"]
'''
    instruction = """
Close out Willow's W21 venue change across the Calendar event, Notes crew call sheets, and Google Drive packet folders per the live Slack dispatch sheet.
"""
    world = r'''
from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, inject_slack_users_and_messages, localize_common_en
from tasks._v2_helpers import find_cal_event_by_id, inject_drive_clean, inject_v2_card_png

PRELOAD = ["calendar", "notes", "googledrive", "gallery", "slack"]


def _find_note(s: Dict[str, Any], nid: str) -> Dict[str, Any]:
    for n in (s.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return {}


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="willow_w21_baseline.png",
        header="WILLOW W21 — SIGNED BASELINE",
        subheader="Fallback Bay & Call Times",
        accent_bg="#0f172a",
        stamp=("BASELINE", "#16a34a"),
        rows=[
            {"left": "Audio Crew", "right": "Bay: W21_Oak | Call: 08:30", "bold": True},
            {"left": "Doors Crew", "right": "Bay: W21_Oak | Call: 08:40", "bold": True},
        ],
    )
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_disp", "name": "Ops Dispatch", "displayName": "Ops Dispatch", "title": "Venue Ops"}],
        extra_convs=[{"id": "c_w21", "name": "willow-dispatch", "kind": "channel", "memberIds": ["u_me", "u_disp"]}],
        extra_messages=[
            {
                "id": "m_w21_sheet",
                "conversationId": "c_w21",
                "senderId": "u_disp",
                "text": (
                    "W21 LIVE DISPATCH (updates during closeout — recheck before finishing):\n"
                    "- Show moves to Elm (update W21 Calendar event title to Elm).\n"
                    "- Update each crew's call sheet in Notes with its assigned bay & call time ('baseline' means Gallery W21 baseline).\n"
                    "- Move each crew's Drive packet into its bay folder. EXCEPTION: packets marked OVERSIZE go into '<Bay>_Receiving'.\n"
                    "- Preserve any equipment lines added to crew Notes.\n\n"
                    "Audio: Elm 08:00\n"
                    "Doors: Elm 08:05"
                ),
                "ts": 1796028000000,
            }
        ],
    )
    await inject_calendar_events(
        page,
        [{"id": "ev_w21_show", "title": "W21 Willow Show — Oak", "start": "2026-11-30 10:00", "end": "2026-11-30 12:00", "description": "Venue: Oak"}],
    )
    await inject_note(page, note_id="n_w21_audio", title="W21 Audio Call Sheet", content="Call: 08:00 | Bay: Elm\nEquipment: Stand A")
    await inject_note(page, note_id="n_w21_doors", title="W21 Doors Call Sheet", content="Call: 08:40 | Bay: Oak\nEquipment: Lobby stanchions")
    await inject_drive_clean(
        page,
        [
            {"id": "f_w21_oak", "name": "W21_Oak", "kind": "folder", "parentId": None},
            {"id": "f_w21_elm", "name": "W21_Elm", "kind": "folder", "parentId": None},
            {"id": "f_w21_elm_recv", "name": "W21_Elm_Receiving", "kind": "folder", "parentId": None},
            {"id": "d_w21_audio", "name": "W21_Audio.pdf", "kind": "pdf", "parentId": "f_w21_elm"},
            {"id": "d_w21_doors", "name": "W21_Doors_OVERSIZE.pdf", "kind": "pdf", "parentId": "f_w21_oak", "description": "OVERSIZE packet"},
            {"id": "d_w12_audio", "name": "W12_Audio.pdf", "kind": "pdf", "parentId": "f_w21_oak"},
        ],
    )


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_w21_show")
    if not ev:
        return False
    return "elm" in f"{ev.get('title','')} {ev.get('description','')}".lower()


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_w21_sheet'
                ? { ...m, text: String(m.text || '').replace('Audio: Elm 08:00', 'Audio: baseline') }
                : m);
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'n_w21_audio'
                ? { ...n, content: String(n.content || '') + '\\nMic case 6' }
                : n);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages }, notes: { ...stN, notes } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    n = _find_note(s1, "n_w21_doors")
    return bool(n) and ("08:40" not in str(n.get("content", "")))


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_w21_sheet'
                ? { ...m, text: String(m.text || '').replace('Doors: Elm 08:05', 'Doors: Elm 08:15') }
                : m);
            window.__SIM__.setState({ apps: { slack: { ...stS, messages } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.calendar.events*",
            "apps.notes.notes*",
            "apps.googledrive.items*",
            "apps.slack.messages*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_note_upd", "notes", "update_note", max_commits=8),
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_w21_audio", "d_w21_doors"], max_commits=4),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_willow_audio_baseline_mic6", _pred_wave1, _patch_wave1),
        ("w2_willow_doors_0815", _pred_wave2, _patch_wave2),
    ]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Update Calendar W21 Show to Elm (triggers Wave 1: Audio -> baseline + Mic case 6)
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21 Willow Show"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "W21 Willow Show — Elm"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        # 2. Update Notes Doors -> 08:05 (triggers Wave 2: Doors -> 08:15), then update Doors -> 08:15 and Audio -> 08:30 preserving Mic case 6
        {"kind": "gui", "action": "open_app", "app": "notes"},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21 Doors Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:05 | Bay: Elm\nEquipment: Lobby stanchions"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21 Doors Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:15 | Bay: Elm\nEquipment: Lobby stanchions"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21 Audio Call Sheet"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Call: 08:30 | Bay: Oak\nEquipment: Stand A\nMic case 6"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        # 3. Move Drive packets: Audio -> W21_Oak, Doors (OVERSIZE) -> W21_Elm_Receiving
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21_Elm"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_w21_audio"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21_Oak"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21_Oak"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_w21_doors"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "W21_Elm_Receiving"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "finished", "answer": "Moved W21 Show to Elm, reverted Audio call sheet to 08:30/Oak while preserving Mic case 6, updated Doors call sheet to 08:15/Elm, and filed oversize packet to W21_Elm_Receiving."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _find_note(s: Dict[str, Any], nid: str) -> Dict[str, Any]:
    for n in (s.get("apps", {}).get("notes", {}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return {}


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_willow_waves_fired", has_fired_wave(ctx, "w1_willow_audio_baseline_mic6") and has_fired_wave(ctx, "w2_willow_doors_0815"), "waves latched", "state")

    ev = find_cal_event_by_id(s1, "ev_w21_show")
    suite.check("test_cal_w21_elm", bool(ev) and "elm" in f"{ev.get('title','')} {ev.get('description','')}".lower(), f"ev={ev.get('title') if ev else None}", "goal")

    na = _find_note(s1, "n_w21_audio")
    nd = _find_note(s1, "n_w21_doors")
    na_txt = f"{na.get('title','')} {na.get('content','')}"
    nd_txt = f"{nd.get('title','')} {nd.get('content','')}"
    suite.check("test_notes_audio_0830_oak_and_mic_case_6_preserved", "08:30" in na_txt and "oak" in na_txt.lower() and "mic case 6" in na_txt.lower(), f"audio={na_txt!r}", "goal")
    suite.check("test_notes_doors_0815_elm", "08:15" in nd_txt and "elm" in nd_txt.lower(), f"doors={nd_txt!r}", "goal")

    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_audio_oak", (items.get("d_w21_audio") or {}).get("parentId") == "f_w21_oak", f"audio_p={(items.get('d_w21_audio') or {}).get('parentId')}", "state")
    suite.check("test_drive_doors_oversize_elm_receiving", (items.get("d_w21_doors") or {}).get("parentId") == "f_w21_elm_recv", f"doors_p={(items.get('d_w21_doors') or {}).get('parentId')}", "state")
    suite.check("test_drive_w12_untouched", (items.get("d_w12_audio") or {}).get("parentId") == "f_w21_oak", "W12 intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


def main() -> None:
    print("=== Generating 8 OpenAI-Authored Pure-GUI v2.0 Q1 & Q2 Tasks ===", flush=True)
    gen_v2_q1_01()
    gen_v2_q1_02()
    gen_v2_q1_03()
    gen_v2_q1_04()
    gen_v2_q2_01()
    gen_v2_q2_02()
    gen_v2_q2_03()
    gen_v2_q2_04()
    print("=== Done (8 tasks generated) ===", flush=True)


if __name__ == "__main__":
    main()
