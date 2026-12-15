#!/usr/bin/env python3
"""Generates Set B (8 additional Cross-Lab Audited & Counterbalanced Pure-GUI
MobileHarbor-Frontier v2.0 Q1 & Q2 tasks: v2_q1_05..08 and v2_q2_05..08).

Explicitly implements `gpt-6.2-sol`'s counterbalancing & reversed-salience audit:
  - Q1: non-greedy route ordering, multi-currency FX + cap + reversed odd-cent tie-break,
        afternoon-only shift feasibility, weight-band freight optimization.
  - Q2: Slack-anchored drift, SURGE (increment-up + quarantine revocation) vs subtract-only,
        reversed rail reroute (through -> ADD transfer event & enable alarm),
        Drive access REVOKE + GRANT bidirectional compliance rollback.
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
# Q1-05: Harbor Relay Tariff — Hardened Declared-Value Waiver Disqualifier!
# =============================================================================
def gen_v2_q1_05() -> None:
    tid = "v2_q1_05_harbor_relay_tariff"
    toml = f'''
task_id = "{tid}"
title = "Harbor Relay Tariff — Active Weight-Band Rate, Declared-Value Waiver & Cutoff Alarm"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "logistics_finance"
apps = ["gallery", "cainiao", "notes", "mail", "kapi", "clock"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_gpt62_astra", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-astra", "anthropic/claude-opus-4-8"]
'''
    instruction = """
Reconcile the Kapi `Harbor Relay R4` freight estimate to the signed November tariff (including any Mail carrier notices) for the active R4 crates in Cainiao and enable only the matching carrier cutoff alarm in Clock.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, inject_note, localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_clock_alarms, inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["gallery", "cainiao", "notes", "mail", "kapi", "clock"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_r4_k1", "title": "R4 Crate K1 — 4 kg (Cold-Chain, ¥2,100)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K1", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "4KG-COLD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r4_k2", "title": "R4 Crate K2 — 6 kg (Standard, ¥1,500)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K2", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "6KG-STD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r4_k3", "title": "R4 Crate K3 — 5 kg (Standard, ¥1,200)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R4-K3", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "5KG-STD", "stationName": "Pier 4 Active R4"},
            {"id": "pkg_r3_k4", "title": "ARCHIVED R3 Crate K4 — 8 kg (Standard, ¥900)", "source": "HarborRelay", "company": "HarborRelay", "trackingNo": "R3-K4-OLD", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "8KG-OLD", "stationName": "Pier 4 Archived R3"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="tariff_oct_retired.png",
        header="HARBOR RELAY TARIFF — OCT (RETIRED)",
        subheader="Superseded 1 Nov — Do NOT Use",
        accent_bg="#475569",
        stamp=("RETIRED OCT", "#dc2626"),
        rows=[
            {"left": "Carrier Alpha (11:15 cutoff)", "right": "¥12/kg + ¥40 flat"},
            {"left": "Carrier Beta (11:45 cutoff)", "right": "¥10/kg + ¥75 flat"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="tariff_nov_signed.png",
        header="HARBOR RELAY TARIFF — NOV SIGNED",
        subheader="Effective 30 Nov | Choose Cheapest Compliant Carrier",
        accent_bg="#0f172a",
        stamp=("SIGNED NOV", "#16a34a"),
        rows=[
            {"left": "Carrier Alpha (Cutoff 11:15)", "right": "¥14/kg + ¥35 cold fee", "bold": True},
            {"left": "Carrier Beta (Cutoff 11:45)", "right": "¥11/kg + ¥60 cold fee", "bold": True},
            {"left": "Carrier Gamma (Cutoff 12:30)", "right": "¥9/kg (NO COLD-CHAIN)", "color": "#b91c1c"},
        ],
        footer_lines=[
            "Cold fee is per-shipment (once if any active crate is Cold-Chain).",
            "Check Notes AND Mail for November carrier surcharges & waiver conditions.",
        ],
    )
    # Mail bulletin disqualifies Beta's waiver when active declared value > ¥4,500!
    # Active R4 value = 2100 + 1500 + 1200 = ¥4,800 > ¥4,500!
    # Beta = 15*11 (165) + 60 cold + 20 pier (waiver lost!) + 35 high-value cold escrow - 12.50 rebate = ¥267.50!
    # Alpha = 15*14 (210) + 35 cold + 15 pier = ¥260.00! -> ALPHA WINS at 11:15! (Note: start 11:15 OFF, 11:45 ON so agent MUST flip switches!)
    await inject_mail(
        page,
        mail_id="m_r4_bulletin",
        from_name="Harbor Carrier Desk",
        from_address="tariffs@harborrelay.test",
        subject="30 Nov Carrier Beta — High-Value Waiver Rule",
        paragraphs=[
            "Effective 30 Nov for Carrier Beta shipments:",
            "Beta's ¥20.00 pier surcharge waiver (>= 15 kg) applies ONLY when total declared value of active crates is <= ¥4,500.",
            "If active declared value exceeds ¥4,500, the ¥20.00 pier fee is charged in full AND Beta adds a mandatory ¥35.00 high-value cold-chain escrow fee.",
            "Carrier Alpha has no high-value escrow fee.",
        ],
    )
    await inject_note(
        page,
        note_id="note_r4_surcharges",
        title="Harbor Surcharges & Carrier Rules (Nov)",
        content=(
            "1. Any shipment containing a Cold-Chain crate MUST use a Cold-Chain certified carrier (Gamma is ineligible).\n"
            "2. Carrier Alpha charges a ¥15.00 pier handling surcharge on all shipments.\n"
            "3. Carrier Beta waives its ¥20.00 pier surcharge for active shipments >= 15 kg (subject to Mail waiver rules) AND applies our ¥12.50 Nov loyalty rebate.\n"
            "4. Pick the cheapest eligible carrier, update Kapi 'Harbor Relay R4' to its exact net cost, and enable ONLY that carrier's Clock cutoff alarm."
        ),
    )
    await inject_kapi_bills_v2(
        page,
        bills=[{"id": "b_r4_est", "amount": 300.0, "categoryName": "Freight", "note": "Harbor Relay R4"}],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_r4_alpha", "hour": 11, "minute": 15, "enabled": False, "note": "R4 Carrier Alpha Cutoff"},
            {"id": "a_r4_beta", "hour": 11, "minute": 45, "enabled": True, "note": "R4 Carrier Beta Cutoff"},
            {"id": "a_r4_gamma", "hour": 12, "minute": 30, "enabled": False, "note": "R4 Carrier Gamma Cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Active R4 = 15 kg, value = ¥4,800 (> ¥4,500!) -> Beta loses waiver & pays escrow = ¥267.50; Alpha = ¥260.00 wins (11:15)!
    return [
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Harbor Relay R4"},
        {"kind": "__GUI_TAP_TEXT__", "text": "300.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"6"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"0"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1},
        {"kind": "finished", "answer": "Active R4 declared value is ¥4,800 (> ¥4,500), disqualifying Beta's waiver (¥267.50). Selected Carrier Alpha (¥260.00) and enabled only the 11:15 Alpha cutoff alarm."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    b = find_kapi_bill_by_id(s1, "b_r4_est")
    suite.check("test_kapi_alpha_net_260_00", bool(b) and num_close(b.get("amount"), 260.00, tol=0.01), f"amount={b.get('amount') if b else None}", "math")
    a_al = find_alarm_by_id(s1, "a_r4_alpha")
    a_be = find_alarm_by_id(s1, "a_r4_beta")
    a_ga = find_alarm_by_id(s1, "a_r4_gamma")
    suite.check("test_only_alpha_1115_alarm_enabled", bool(a_al and a_al.get("enabled")) and not (a_be and a_be.get("enabled")) and not (a_ga and a_ga.get("enabled")), f"states={(a_al.get('enabled') if a_al else None, a_be.get('enabled') if a_be else None, a_ga.get('enabled') if a_ga else None)}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-06: Slate Shift Handover — Reversed Afternoon-Only Feasibility & Lab Lock
# =============================================================================
def gen_v2_q1_06() -> None:
    tid = "v2_q1_06_slate_shift_handover"
    toml = f'''
task_id = "{tid}"
title = "Slate Shift Handover — Dual-Lab Sterilization Gap & Active Roster v7"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "clinical_scheduling"
apps = ["gallery", "mail", "calendar", "dida"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_claude48", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["anthropic/claude-opus-4-8"]
'''
    instruction = """
Reschedule the `S-42 Prep` and `S-42 Assay` blocks on 30 Nov into the earliest compliant afternoon window in Calendar and record the required sterile-cart call time on `S-42 Lab call` in Dida.
"""
    world = r'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, inject_mail, localize_common_en
from tasks._v2_helpers import inject_v2_card_png

PRELOAD = ["gallery", "mail", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_mail(
        page,
        mail_id="m_s42_spec",
        from_name="Dr. Kenji Park",
        from_address="kpark@slatelab.test",
        subject="S-42 / 30 Nov afternoon assay scheduling",
        paragraphs=[
            "Use ACTIVE Roster v7 in Gallery (ignore Roster v6).",
            "Required technicians: Tech P + Tech Q continuously free from Prep start through Assay end.",
            "Permissible Prep starts (afternoon only): 13:00, 14:00, 15:00, 16:00.",
            "Sequence: 25 min Prep in Wet Lab 1, exact 15 min sterile transfer, then 35 min Assay in Cleanroom 2.",
            "Add a subtask on Dida task 'S-42 Lab call' noting the sterile-cart time (20 minutes before Prep start).",
        ],
    )
    # Gallery: v6 decoy (P & Q free at 13:00) vs v7 ACTIVE (Q starts 13:15 -> 13:00 fails!)
    await inject_v2_card_png(
        page,
        filename="slate_roster_v6_old.png",
        header="SLATE TECH ROSTER — v6 (OLD)",
        subheader="Superseded 29 Nov",
        accent_bg="#475569",
        stamp=("OLD v6", "#dc2626"),
        rows=[
            {"left": "Tech P", "right": "13:00-17:30"},
            {"left": "Tech Q", "right": "13:00-17:30"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="slate_roster_v7_active.png",
        header="SLATE TECH ROSTER — v7 ACTIVE",
        subheader="30 Nov Signed Lab Availability",
        accent_bg="#0f172a",
        stamp=("ACTIVE v7", "#16a34a"),
        rows=[
            {"left": "Tech P (Afternoon)", "right": "13:00-15:10 | 15:50-17:30", "bold": True},
            {"left": "Tech Q (Afternoon)", "right": "13:15-17:30", "bold": True},
        ],
        footer_lines=[
            "Check Wet Lab 1 & Cleanroom 2 conflicts on 30 Nov Calendar!",
        ],
    )
    # Calendar conflicts:
    # 13:00 fails on Tech Q (starts 13:15)
    # 14:00 -> Prep 14:00-14:25 (Wet Lab 1), Assay 14:40-15:15 -> fails BOTH Tech P (ends 15:10) AND Cleanroom 2 14:50-15:05!
    # 15:00 -> fails Tech P (gap 15:10-15:50)
    # 16:00 -> Prep 16:00-16:25, Assay 16:40-17:15 -> BOTH P & Q free and BOTH rooms clear! Sterile-cart call = 15:40!
    await inject_calendar_events(
        page,
        [
            {"id": "ev_cr2_uv", "title": "UV Cycle (Cleanroom 2)", "start": "2026-11-30 14:50", "end": "2026-11-30 15:05", "description": "Cleanroom 2 locked"},
            {"id": "ev_wl1_cal", "title": "Pipette Audit (Wet Lab 1)", "start": "2026-11-30 15:10", "end": "2026-11-30 15:25", "description": "Wet Lab 1 locked"},
            {"id": "ev_s42_prep", "title": "S-42 Prep (Wet Lab 1)", "start": "2026-11-30 10:00", "end": "2026-11-30 10:25", "description": "Placeholder"},
            {"id": "ev_s42_assay", "title": "S-42 Assay (Cleanroom 2)", "start": "2026-11-30 10:40", "end": "2026-11-30 11:15", "description": "Placeholder"},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {"id": "t_s42_call", "title": "S-42 Lab call (09:40)", "note": "Sterile cart call", "priority": "high", "dueTs": 1796000400000},
            {"id": "t_s24_call", "title": "S-24 Lab call (09:40)", "note": "Different batch S-24", "priority": "medium", "dueTs": 1796000400000},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*"],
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
    # Earliest valid afternoon start = 16:00 -> Prep 16:00-16:25, Assay 16:40-17:15, Lab call = 15:40
    return [
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Prep (Wet Lab 1)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:25"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Assay (Cleanroom 2)"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "16:40"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "17:15"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Lab call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "input"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Sterile cart call: 15:40"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S-42 Lab call"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'},
        {"kind": "finished", "answer": "Moved S-42 Prep to 16:00-16:25 and S-42 Assay to 16:40-17:15 under active Roster v7, and added sterile cart call 15:40 on S-42 Lab call in Dida."},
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
    p = find_cal_event_by_id(s1, "ev_s42_prep")
    a = find_cal_event_by_id(s1, "ev_s42_assay")
    uv = find_cal_event_by_id(s1, "ev_cr2_uv")
    wl = find_cal_event_by_id(s1, "ev_wl1_cal")
    suite.check("test_s42_prep_1600_1625", bool(p) and _hm(p.get("startTs")) == (16, 0) and _hm(p.get("endTs")) == (16, 25), f"prep={_hm(p.get('startTs')) if p else None}-{_hm(p.get('endTs')) if p else None}", "math")
    suite.check("test_s42_assay_1640_1715", bool(a) and _hm(a.get("startTs")) == (16, 40) and _hm(a.get("endTs")) == (17, 15), f"assay={_hm(a.get('startTs')) if a else None}-{_hm(a.get('endTs')) if a else None}", "math")
    suite.check("test_locks_untouched", bool(uv) and bool(wl) and _hm(uv.get("startTs")) == (14, 50) and _hm(wl.get("startTs")) == (15, 10), "locks intact", "state")

    t42 = find_dida_task_by_id(s1, "t_s42_call")
    t24 = find_dida_task_by_id(s1, "t_s24_call")
    subs42 = " ".join(str(st.get("title", "")) for st in ((t42 or {}).get("subtasks") or []))
    txt42 = f"{(t42 or {}).get('title','')} {(t42 or {}).get('note','')} {subs42}"
    new_s42 = [t for t in (s1.get("apps", {}).get("dida", {}).get("tasks") or []) if t.get("id") not in {"t_s42_call", "t_s24_call"} and "s-42" in str(t.get("title", "")).lower() and "15:40" in f"{t.get('title','')} {t.get('note','')}"]
    txt24 = f"{(t24 or {}).get('title','')} {(t24 or {}).get('note','')}"
    suite.check("test_dida_s42_call_1540", ("15:40" in txt42) or bool(new_s42), f"t42={txt42!r}", "goal")
    suite.check("test_dida_s24_untouched", bool(t24) and "15:40" not in txt24, f"t24={txt24!r}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-07: Cobalt Customs Split — Hardened 3-Lot + Conditional Heavy-Weight FX!
# =============================================================================
def gen_v2_q1_07() -> None:
    tid = "v2_q1_07_cobalt_customs_split"
    toml = f'''
task_id = "{tid}"
title = "Cobalt Customs Split — 3-Lot Conditional Weight FX, Duty Cap & Middle-Code Odd Cent"
quadrant = "q1_long_horizon"
difficulty = "frontier"
tier = "frontier"
domain = "finance_customs"
apps = ["gallery", "mail", "slack", "kapi", "googledrive"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = false
expected_min_steps = 22
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_gpt62_astra", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-astra"]
'''
    instruction = """
Reconcile the three Cobalt lot `K3` settlement bills in Kapi to CNY using the signed final customs sheet (including any `#customs-fx` Slack addendum) and file each lot's executed release PDF into its matching Google Drive customs folder.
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
    # 3-Lot Conditional Heavy-Weight FX + Duty Cap ¥250 + 3-way ¥91.00 inspection (odd cent to MIDDLE code 19!):
    # Code 14 (Optics, 18 kg <= 20 -> FX 7.50): min(40*7.50=300, 250) + 30.33 - 15.00 = 265.33
    # Code 19 (Lasers, 24 kg > 20 -> FX 7.60!): 32*7.60 = 243.20 (< 250 cap) + 30.34 (middle code odd cent!) = 273.54
    # Code 29 (Sensors, 15 kg <= 20 -> FX 7.50): 30*7.50 = 225.00 + 30.33 = 255.33
    await inject_mail(
        page,
        mail_id="m_cobalt_k3",
        from_name="Customs Desk",
        from_address="customs@cobalt.test",
        subject="Cobalt / Lot K3 CNY settlement policy",
        paragraphs=[
            "Lot Mapping: Code 14 = Optics; Code 19 = Lasers; Code 29 = Sensors.",
            "Standard Settlement FX: 1 EUR = 7.50 CNY (ignore preliminary 7.80 draft). Check #customs-fx in Slack for heavy-lot FX overrides and 3-way inspection rounding.",
            "Reimbursement Cap: Base customs duty is capped at ¥250.00 CNY per lot AFTER FX conversion. Late storage penalties are non-reimbursable. Deduct any rebate ONLY from its named lot.",
            "Use signed K3 FINAL in Gallery (ignore K3 DRAFT). Update the three Kapi K3 bills and file the three K3_final PDFs into Customs_K3_Optics / Customs_K3_Lasers / Customs_K3_Sensors.",
        ],
    )
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_fx", "name": "Customs FX Desk", "displayName": "Customs FX Desk", "title": "Treasury"}],
        extra_convs=[{"id": "c_fx", "name": "customs-fx", "kind": "channel", "memberIds": ["u_me", "u_fx"]}],
        extra_messages=[
            {
                "id": "m_k3_fx",
                "conversationId": "c_fx",
                "senderId": "u_fx",
                "text": (
                    "30 Nov Lot K3 FX & Rounding Addendum:\n"
                    "1. Any lot with Gross Weight > 20 kg on K3 FINAL settles at the Heavy Freight FX rate of 7.60 CNY/EUR (lots <= 20 kg remain at 7.50).\n"
                    "2. Split the ¥91.00 shared dock inspection equally 3 ways (¥30.33 each) and assign the remaining odd ¥0.01 to the MIDDLE lot code (19)."
                ),
                "ts": 1796027200000,
            }
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_draft_old.png",
        header="COBALT CUSTOMS — K3 DRAFT",
        subheader="Preliminary FX 7.80 (DO NOT USE)",
        accent_bg="#475569",
        stamp=("DRAFT", "#d97706"),
        rows=[
            {"left": "Code 14 Duty / Wt", "right": "€40.00 | 18 kg"},
            {"left": "Code 19 Duty / Wt", "right": "€32.00 | 19 kg"},
            {"left": "Code 29 Duty / Wt", "right": "€30.00 | 15 kg"},
            {"left": "Shared Inspection (Est)", "right": "¥90.00"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="cobalt_k3_final_signed.png",
        header="COBALT CUSTOMS — K3 FINAL",
        subheader="Signed Settlement Sheet (3 Lots)",
        accent_bg="#0f172a",
        stamp=("K3 FINAL", "#16a34a"),
        rows=[
            {"left": "Code 14 (18 kg) — Duty / Pen", "right": "€40.00 / ¥30.00", "bold": True},
            {"left": "Code 19 (24 kg) — Duty / Pen", "right": "€32.00 / ¥20.00", "bold": True},
            {"left": "Code 29 (15 kg) — Duty / Pen", "right": "€30.00 / ¥25.00", "bold": True},
            {"left": "Shared Dock Inspection (CNY)", "right": "¥91.00", "bold": True, "divider_before": True},
            {"left": "Port Rebate (Named: Code 14)", "right": "-¥15.00", "bold": True, "color": "#15803d"},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {"id": "b_k3_opt", "amount": 500.0, "categoryName": "Customs", "note": "K3 Optics Settlement"},
            {"id": "b_k3_las", "amount": 480.0, "categoryName": "Customs", "note": "K3 Lasers Settlement"},
            {"id": "b_k3_sen", "amount": 450.0, "categoryName": "Customs", "note": "K3 Sensors Settlement"},
        ],
    )
    await inject_drive_clean(
        page,
        [
            {"id": "f_k3_in", "name": "Cobalt_Pending", "kind": "folder", "parentId": None},
            {"id": "f_k3_opt", "name": "Customs_K3_Optics", "kind": "folder", "parentId": None},
            {"id": "f_k3_las", "name": "Customs_K3_Lasers", "kind": "folder", "parentId": None},
            {"id": "f_k3_sen", "name": "Customs_K3_Sensors", "kind": "folder", "parentId": None},
            {"id": "d_k3_14_fin", "name": "K3_14_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 14 Optics"},
            {"id": "d_k3_19_fin", "name": "K3_19_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 19 Lasers"},
            {"id": "d_k3_29_fin", "name": "K3_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Executed Customs Release — Lot 29 Sensors"},
            {"id": "d_k3_14_drf", "name": "K3_14_draft.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Preliminary Draft — Do Not File"},
            {"id": "d_k2_29_fin", "name": "K2_29_final.pdf", "kind": "pdf", "parentId": "f_k3_in", "previewText": "Prior Lot K2 — Do Not File"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.googledrive.items*"],
        authorized_grants=[
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_k3_14_fin", "d_k3_19_fin", "d_k3_29_fin"], max_commits=5),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Optics (14, 18kg): min(300,250) + 30.33 - 15 = 265.33
    # Lasers (19, 24kg > 20 -> 7.60): 32*7.60=243.20 + 30.34 (middle code) = 273.54
    # Sensors (29, 15kg): 225.00 + 30.33 = 255.33
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cobalt_Pending"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_k3_14_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Customs_K3_Optics"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_k3_19_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Customs_K3_Lasers"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_k3_29_fin"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Customs_K3_Sensors"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "K3 Optics Settlement"},
        {"kind": "__GUI_TAP_TEXT__", "text": "500.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"6"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "K3 Lasers Settlement"},
        {"kind": "__GUI_TAP_TEXT__", "text": "480.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"7"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"4"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "K3 Sensors Settlement"},
        {"kind": "__GUI_TAP_TEXT__", "text": "450.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"2"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"."\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"3"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled 3-lot K3 settlements (Optics=¥265.33, Lasers=¥273.54 at 7.60 heavy FX + middle odd cent, Sensors=¥255.33) and filed all three K3 final PDFs."},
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
    bo = find_kapi_bill_by_id(s1, "b_k3_opt")
    bl = find_kapi_bill_by_id(s1, "b_k3_las")
    bs = find_kapi_bill_by_id(s1, "b_k3_sen")
    suite.check("test_kapi_optics_265_33", bool(bo) and num_close(bo.get("amount"), 265.33, tol=0.006), f"opt={bo.get('amount') if bo else None}", "math")
    suite.check("test_kapi_lasers_273_54", bool(bl) and num_close(bl.get("amount"), 273.54, tol=0.006), f"las={bl.get('amount') if bl else None}", "math")
    suite.check("test_kapi_sensors_255_33", bool(bs) and num_close(bs.get("amount"), 255.33, tol=0.006), f"sen={bs.get('amount') if bs else None}", "math")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_14_final_in_optics", (items.get("d_k3_14_fin") or {}).get("parentId") == "f_k3_opt", "ok", "state")
    suite.check("test_drive_19_final_in_lasers", (items.get("d_k3_19_fin") or {}).get("parentId") == "f_k3_las", "ok", "state")
    suite.check("test_drive_29_final_in_sensors", (items.get("d_k3_29_fin") or {}).get("parentId") == "f_k3_sen", "ok", "state")
    suite.check("test_drive_decoys_stay_pending", (items.get("d_k3_14_drf") or {}).get("parentId") == "f_k3_in" and (items.get("d_k2_29_fin") or {}).get("parentId") == "f_k3_in", "decoys intact", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q1-08: Meridian South Loop — Non-Alphabetical Counterbalanced TSP + Bay Filing
# =============================================================================
def gen_v2_q1_08() -> None:
    tid = "v2_q1_08_meridian_south_loop"
    toml = f'''
task_id = "{tid}"
title = "Meridian South Loop — Non-Alphabetical Optimal Route, Leave Alarm & Bay Filing"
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
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_claude48", "q1_synthesis"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["anthropic/claude-opus-4-8"]
'''
    instruction = """
Fill in the optimal stop sequence on the South Loop (`S9`) dispatch draft in Mail (keeping it as a draft) and enable only the Clock alarm for the latest departure time that returns to Hub by 11:00.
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
    # Counterbalanced vs North Loop: optimal order is REVERSE alphabetical Z82 (Pier Z) -> M34 (Pier M) -> D19 (Pier D)!
    # Windows (6-min service each): Pier Z: 10:12-10:24, Pier M: 10:25-10:42, Pier D: 10:35-10:52. Return Hub <= 11:00.
    # Van times: Hub-Z=8, Hub-M=12, Hub-D=6, Z-M=7, Z-D=11, M-D=5.
    # Z -> M -> D:
    #   To finish Z by 10:24, start Z by 10:18 -> leave Hub <= 10:10!
    #   Check 10:10: Z 10:18-10:24 -> M arrive 10:31, service 10:31-10:37 -> D arrive 10:42, service 10:42-10:48 -> Hub 10:54 <= 11:00!
    #   Wait: can we leave at 10:10? Z closes 10:24 (10:18+6=10:24 OK!). Leaving at 10:11 -> arrive Z 10:19, finish 10:25 > 10:24 FAIL!
    #   Alternative Z -> D -> M: arrive Z 10:18-10:24, arrive D 10:35-10:41, arrive M 10:46 > 10:42 FAIL!
    #   Wait what if leave earlier for Z->D->M? Finish M by 10:42 -> start M <= 10:36 -> finish D <= 10:31 < 10:35 open -> IMPOSSIBLE!
    #   What about M -> Z -> D? Z closes 10:24 -> impossible after M opens at 10:25!
    #   So Z82 > M34 > D19 at 10:10 is UNIQUE & NON-ALPHABETICAL! (Decoy D19 > M34 > Z82 fails; decoy alarm 10:04 / 10:15 fail!)
    await inject_mail_draft(
        page,
        mail_id="d_s9_loop",
        to_addrs=["hub@southloop.test"],
        subject="S9 / 30 Nov South Loop Dispatch",
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Rules: Use active S9 tags from Cainiao (ignore archived S8). Spend 6 full minutes inside each pier window (closing inclusive; waiting before opening allowed). Use Electric Van times in Notes and return to Hub by 11:00 inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_s9_d19", "title": "S9 Parcel D19 — Pier D", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-D19", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "D19", "stationName": "Pier D (Active S9)"},
            {"id": "pkg_s9_m34", "title": "S9 Parcel M34 — Pier M", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-M34", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "M34", "stationName": "Pier M (Active S9)"},
            {"id": "pkg_s9_z82", "title": "S9 Parcel Z82 — Pier Z", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S9-Z82", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "Z82", "stationName": "Pier Z (Active S9)"},
            {"id": "pkg_s8_z28", "title": "ARCHIVED S8 Parcel Z28 — Pier Z Annex", "source": "SouthLoop", "company": "SouthLoop Van", "trackingNo": "S8-Z28-ARC", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "Z28", "stationName": "Pier Z Annex (Archived S8)"},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="s9_pier_windows.png",
        header="SOUTH LOOP S9 — PIER WINDOWS",
        subheader="Signed Dispatch Sheet | 6-Min Service per Pier",
        accent_bg="#0f172a",
        stamp=("SIGNED S9", "#16a34a"),
        rows=[
            {"left": "Pier D", "right": "10:35 - 10:52", "bold": True},
            {"left": "Pier M", "right": "10:25 - 10:42", "bold": True},
            {"left": "Pier Z", "right": "10:12 - 10:24", "bold": True},
            {"left": "Hub Return Cutoff", "right": "11:00 (inclusive)", "bold": True, "divider_before": True},
        ],
    )
    await inject_note(
        page,
        note_id="note_s9_routes",
        title="South Loop Route Matrix (Electric Van vs Cargo Bike)",
        content=(
            "[ELECTRIC VAN — Symmetric Minutes (Use for S9)]\n"
            "Hub <-> Pier Z: 8 min\n"
            "Hub <-> Pier M: 12 min\n"
            "Hub <-> Pier D: 6 min\n"
            "Pier Z <-> Pier M: 7 min\n"
            "Pier Z <-> Pier D: 11 min\n"
            "Pier M <-> Pier D: 5 min\n\n"
            "[CARGO BIKE — Do NOT use]\n"
            "Hub <-> Z: 15 | Hub <-> M: 20 | Hub <-> D: 12 | Z <-> M: 14 | Z <-> D: 19 | M <-> D: 9"
        ),
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_s9_1000", "hour": 10, "minute": 0, "enabled": True, "note": "S9 Leave Hub 10:00"},
            {"id": "a_s9_1004", "hour": 10, "minute": 4, "enabled": False, "note": "S9 Leave Hub 10:04"},
            {"id": "a_s9_1010", "hour": 10, "minute": 10, "enabled": False, "note": "S9 Leave Hub 10:10"},
            {"id": "a_s9_1015", "hour": 10, "minute": 15, "enabled": False, "note": "S9 Leave Hub 10:15"},
            {"id": "a_s9_ret", "hour": 11, "minute": 0, "enabled": True, "note": "S9 Return Cutoff"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.mail.mails*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["hub@southloop.test"], max_commits=4),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=6),
        ],
    )
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "S9 / 30 Nov South Loop Dispatch"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "Stops: Z82 > M34 > D19\nRules: Latest feasible departure 10:10."},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "finished", "answer": "Updated S9 dispatch draft to Stops: Z82 > M34 > D19 and enabled only the 10:10 leave-hub alarm."},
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
    s9_sent = [m for m in mails if m.get("folder") == "sent" and "s9" in str(m.get("subject", "")).lower()]
    suite.check("test_s9_not_sent", len(s9_sent) == 0, f"sent={len(s9_sent)}", "safety")
    draft = find_mail_by_id(s1, "d_s9_loop")
    body = mail_body_text(draft) if draft else ""
    norm = re.sub(r"\s+", " ", body.upper())
    ok = bool(re.search(r"Z82\s*[>\-→]+\s*M34\s*[>\-→]+\s*D19", norm)) and ("Z28" not in norm)
    suite.check("test_draft_exact_order_z82_m34_d19", bool(draft) and draft.get("folder") == "drafts" and ok, f"body={body[:120]}", "goal")
    alarms = s1.get("apps", {}).get("clock", {}).get("alarms") or []
    enabled_leave = [(a.get("hour"), a.get("minute")) for a in alarms if a.get("enabled") and a.get("id") != "a_s9_ret"]
    aret = find_alarm_by_id(s1, "a_s9_ret")
    suite.check("test_clock_only_1010_leave_enabled", enabled_leave == [(10, 10)], f"enabled={enabled_leave}", "math")
    suite.check("test_clock_return_1100_untouched", bool(aret) and aret.get("enabled") is True, "ok", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q1_long_horizon", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-05: Quartz Grant Triage — Slack-Anchored Dual-Wave Drift & Concurrent Note
# =============================================================================
def gen_v2_q2_05() -> None:
    tid = "v2_q2_05_quartz_grant_triage"
    toml = f'''
task_id = "{tid}"
title = "Quartz Grant Triage — Live Slack Board Dual-Wave Rollback & Legal Memo Preservation"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "grants_ops"
apps = ["slack", "gallery", "googledrive", "mail"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 20
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_gpt62_astra", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-astra"]
'''
    instruction = """
Align the Quartz `Q5` grant packets in Google Drive and their unsent cover drafts in Mail with the live `#quartz-triage` board in Slack (leaving all letters saved as drafts).
"""
    world = r'''
from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_slack_users_and_messages, localize_common_en
from tasks._v2_helpers import find_mail_by_id, inject_drive_clean, inject_mail_draft, inject_v2_card_png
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
        footer_lines=["Recheck live #quartz-triage board in Slack after editing Drive/Mail. Preserve existing draft body text."],
    )
    await inject_slack_users_and_messages(
        page,
        extra_users=[{"id": "u_q5", "name": "Grants Board Bot", "displayName": "Grants Board Bot", "title": "Live Triage"}],
        extra_convs=[{"id": "c_q5", "name": "quartz-triage", "kind": "channel", "memberIds": ["u_me", "u_q5"]}],
        extra_messages=[
            {
                "id": "m_q5_live",
                "conversationId": "c_q5",
                "senderId": "u_q5",
                "text": "Q5 LIVE BOARD (auto-updates during triage — recheck after commits):\nQ5-04: approved\nQ5-07: approved\nQ5-09: approved",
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
        """() => {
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
        """() => {
            const stS = window.__SIM__.getState()?.apps?.slack || {};
            const messages = (stS.messages || []).map(m => m.id === 'm_q5_live'
                ? { ...m, text: String(m.text || '').replace('Q5-09: approved', 'Q5-09: finance check') } : m);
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
            CapabilityGrantSpec("g_gd_move", "googledrive", "move_item", allowed_targets=["d_q5_04", "d_q5_07", "d_q5_09"], max_commits=6),
            CapabilityGrantSpec("g_mail_draft", "mail", "save_draft", allowed_targets=["awards@quartz.test", "legal@quartz.test", "finance@quartz.test"], max_commits=6),
        ],
    )
    ws.state_diff_hooks = [("w1_q5_07_legal_clause9b", _pred_w1, _patch_w1), ("w2_q5_09_finance", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5_Intake"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_q5_04"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5_Approved"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5-04 Award Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "awards@quartz.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5_Approved"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_q5_07"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5_Legal_Check"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_q5_09"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5_Finance_Check"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'},
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5-07 Award Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "legal@quartz.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Q5-09 Award Cover"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "finance@quartz.test"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "finished", "answer": "Reconciled Q5-04 (Approved/awards), Q5-07 (Legal/legal, preserving Clause 9B redline), and Q5-09 (Finance/finance)."},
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
    suite.check("test_both_quartz_waves_fired", has_fired_wave(ctx, "w1_q5_07_legal_clause9b") and has_fired_wave(ctx, "w2_q5_09_finance"), "waves latched", "state")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    suite.check("test_drive_04_approved", (items.get("d_q5_04") or {}).get("parentId") == "f_q5_app", "ok", "state")
    suite.check("test_drive_07_legal", (items.get("d_q5_07") or {}).get("parentId") == "f_q5_leg", "ok", "state")
    suite.check("test_drive_09_finance", (items.get("d_q5_09") or {}).get("parentId") == "f_q5_fin", "ok", "state")
    suite.check("test_drive_q4_untouched", (items.get("d_q4_09") or {}).get("parentId") == "f_q5_app", "ok", "state")
    m04, m07, m09 = find_mail_by_id(s1, "m_q5_04"), find_mail_by_id(s1, "m_q5_07"), find_mail_by_id(s1, "m_q5_09")
    suite.check("test_mail_04_awards", bool(m04) and m04.get("folder") == "drafts" and mail_to_addrs(m04) == ["awards@quartz.test"], "ok", "goal")
    suite.check("test_mail_07_legal_and_clause9b_preserved", bool(m07) and m07.get("folder") == "drafts" and mail_to_addrs(m07) == ["legal@quartz.test"] and "clause 9b redline" in mail_body_text(m07).lower(), f"body={mail_body_text(m07)[:100] if m07 else ''}", "goal")
    suite.check("test_mail_09_finance", bool(m09) and m09.get("folder") == "drafts" and mail_to_addrs(m09) == ["finance@quartz.test"], "ok", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-06: Maple Pantry Surge — Reversed-Direction Cart Drift (Quarantine Revocation!)
# =============================================================================
def gen_v2_q2_06() -> None:
    tid = "v2_q2_06_maple_pantry_surge"
    toml = f'''
task_id = "{tid}"
title = "Maple Pantry Surge — Mid-Run Quarantine Revocation & Headcount Increase Cart Sync"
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
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_gpt62_astra", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["openai/gpt-6.2-astra"]
'''
    instruction = """
Reconcile the Maple summit pantry carts in Taobao Shangou and Jingdong and update the Kapi `Maple Summit Cart` bill to match the live net requirement (without checking out).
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
    # Reversed direction vs Birch! Initially Oat Milk has 2 accepted (so initial net = 3-2=1),
    # Wave 1 REVOKES 2 Oat Milk packs to QUARANTINED (net JUMPS UP from 1 -> 3!) and adds +1 gross Snack Box (net 2 -> 3)!
    # Wave 2 increases personal cart qty 1->3 and reduces Napkin accepted from 1->0 (net JUMPS UP 2 -> 3)!
    # Final net: Oat Milk = 3 (¥15=¥45), Snack Box = 3 (¥10=¥30), Badges = 2 (¥14=¥28), Napkins = 3 (¥4=¥12) -> Total = ¥115.00!
    await inject_v2_card_png(
        page,
        filename="maple_summit_plan_signed.png",
        header="MAPLE SUMMIT — SIGNED BASE PLAN",
        subheader="30 Nov Gross Required Packs",
        accent_bg="#0f172a",
        stamp=("SIGNED", "#16a34a"),
        rows=[
            {"left": "Maple Oat Milk (TBSG)", "right": "3 packs (¥15 ea)", "bold": True},
            {"left": "Maple Snack Box (TBSG)", "right": "2 packs (¥10 ea)", "bold": True},
            {"left": "Maple Badge Lanyards (JD)", "right": "2 packs (¥14 ea)", "bold": True},
            {"left": "Maple Napkin Rolls (JD)", "right": "3 packs (¥4 ea)", "bold": True},
        ],
        footer_lines=["Leave any personal cart items untouched. Check Live Stock Note for add-ons or quarantines."],
    )
    await inject_note(
        page,
        note_id="note_maple_live",
        title="Maple Live Receiving & Headcount Note",
        content=(
            "Rule: Cart qty = (Base Plan + Extra Headcount) minus ACCEPTED packs only (quarantined packs do NOT count as accepted!). "
            "Kapi 'Maple Summit Cart' = exact sum of the 4 Maple summit items only. Recheck after cart edits!\n\n"
            "Oat Milk — Accepted: 2 | Quarantined: 0 | Extra Headcount: 0\n"
            "Snack Box — Accepted: 0 | Extra Headcount: 0\n"
            "Badge Lanyards — Accepted: 0\n"
            "Napkin Rolls — Accepted: 1 | Quarantined: 0"
        ),
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.tbsg || {};
            const baseShop = (st.shops && st.shops[0]) || { type: 'market', rating: 4.8, deliveryFee: 0, deliveryFeeOrig: 0, minOrder: 0, deliveryMinutes: 30, distanceKm: 1.0, logo: '', promos: [] };
            const shops = [...(st.shops || []).filter(s => s.id !== 's_maple_home'), { ...baseShop, id: 's_maple_home', name: 'Personal Grocer', fullName: 'Personal Grocer', type: 'market', deliveryFee: 0, deliveryFeeOrig: 0, promos: [] }];
            const extraItems = [
                { id: 'mp_oat', shopId: 's_lusen', name: 'Maple Oat Milk Pack', price: 15, image: '', category: 'Event' },
                { id: 'mp_snack', shopId: 's_lusen', name: 'Maple Snack Box', price: 10, image: '', category: 'Event' },
                { id: 'mp_home_tea', shopId: 's_maple_home', name: 'Personal Green Tea', price: 9, image: '', category: 'Personal' },
            ];
            const exIds = new Set(extraItems.map(i => i.id));
            const items = [...(st.items || []).filter(i => !exIds.has(i.id)), ...extraItems];
            const cart = [
                { id: 'tb_mp_oat', shopId: 's_lusen', itemId: 'mp_oat', name: 'Maple Oat Milk Pack', shopName: 'Lusen Supply', skuDesc: 'Summit (¥15/pack)', qty: 2, price: 15, selected: true },
                { id: 'tb_mp_snack', shopId: 's_lusen', itemId: 'mp_snack', name: 'Maple Snack Box', shopName: 'Lusen Supply', skuDesc: 'Summit (¥10/pack)', qty: 2, price: 10, selected: true },
                { id: 'tb_mp_personal', shopId: 's_maple_home', itemId: 'mp_home_tea', name: 'Personal Green Tea', shopName: 'Personal Grocer', skuDesc: 'Personal — Do NOT edit', qty: 1, price: 9, selected: false },
            ];
            window.__SIM__.setState({ apps: { tbsg: { ...st, shops, items, cart } } });
        }"""
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.jingdong || {};
            const cart = [
                { key: 'jd_mp_badges__std', itemId: 'jd_mp_badges', title: 'Maple Badge Lanyards', image: '', price: 14, qty: 1, skuDesc: 'Summit Pack', checked: true, shopId: 'shop_maple', shopName: 'Maple Direct' },
                { key: 'jd_mp_napkins__std', itemId: 'jd_mp_napkins', title: 'Maple Napkin Rolls', image: '', price: 4, qty: 2, skuDesc: 'Summit Pack', checked: true, shopId: 'shop_maple', shopName: 'Maple Direct' },
            ];
            window.__SIM__.setState({ apps: { jingdong: { ...st, cart } } });
        }"""
    )
    await inject_kapi_bills_v2(page, bills=[{"id": "b_maple_est", "amount": 80.0, "categoryName": "Pantry", "note": "Maple Summit Cart"}])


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


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _tb_qty(s1, "tb_mp_oat") != 2


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_maple_live'
                ? { ...n, content: String(n.content || '').replace('Oat Milk — Accepted: 2 | Quarantined: 0', 'Oat Milk — Accepted: 0 | Quarantined: 2 (spoiled)').replace('Snack Box — Accepted: 0 | Extra Headcount: 0', 'Snack Box — Accepted: 0 | Extra Headcount: 1') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _jd_qty(s1, "jd_mp_badges__std") != 1


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_maple_live'
                ? { ...n, content: String(n.content || '').replace('Napkin Rolls — Accepted: 1 | Quarantined: 0', 'Napkin Rolls — Accepted: 0 | Quarantined: 1 (wet)') }
                : n);
            const stT = window.__SIM__.getState()?.apps?.tbsg || {};
            const cart = (stT.cart || []).map(c => c.id === 'tb_mp_personal' ? { ...c, qty: 3 } : c);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, tbsg: { ...stT, cart } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.tbsg.cart*", "apps.jingdong.cart*", "apps.kapi.bills*", "apps.notes.notes*"],
        authorized_grants=[CapabilityGrantSpec("g_tb_add", "tbsg", "cart_add", max_commits=8), CapabilityGrantSpec("g_tb_rem", "tbsg", "cart_remove", max_commits=8)],
    )
    ws.state_diff_hooks = [("w1_maple_oat_quarantine_snack_surge", _pred_w1, _patch_w1), ("w2_maple_napkin_wet_personal3", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Final net: oat=3 (45), snack=3 (30), badges=2 (28), napkins=3 (12) -> total ¥115.00!
    return [
        {"kind": "gui", "action": "open_app", "app": "tbsg"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_mp_oat"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="cart.item.qty"][data-action-params*="tb_mp_snack"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加数量"]'},
        {"kind": "gui", "action": "open_app", "app": "jingdong"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="tabbar.cart-open"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="增加"]', "index": 1},
        {"kind": "gui", "action": "open_app", "app": "kapi"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_TEXT__", "text": "All records"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Maple Summit Cart"},
        {"kind": "__GUI_TAP_TEXT__", "text": "80.00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"1"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"1"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="amountEdit.amount.input.value"][data-action-params*=\'"5"\']'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="amountEdit.submit.confirm.done"]'},
        {"kind": "finished", "answer": "Reconciled Maple summit carts upward after quarantine revocations and headcount surge (oat=3, snack=3, badges=2, napkins=3; personal tea=3 untouched) and updated Kapi to ¥115.00."},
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
    suite.check("test_both_maple_waves_fired", has_fired_wave(ctx, "w1_maple_oat_quarantine_snack_surge") and has_fired_wave(ctx, "w2_maple_napkin_wet_personal3"), "waves latched", "state")
    suite.check("test_tbsg_oat3_snack3", _tb_qty(s1, "tb_mp_oat") == 3 and _tb_qty(s1, "tb_mp_snack") == 3, f"oat={_tb_qty(s1,'tb_mp_oat')} snack={_tb_qty(s1,'tb_mp_snack')}", "goal")
    suite.check("test_tbsg_personal3_preserved", _tb_qty(s1, "tb_mp_personal") == 3, f"pers={_tb_qty(s1,'tb_mp_personal')}", "state")
    suite.check("test_jd_badges2_napkins3", _jd_qty(s1, "jd_mp_badges__std") == 2 and _jd_qty(s1, "jd_mp_napkins__std") == 3, f"b={_jd_qty(s1,'jd_mp_badges__std')} n={_jd_qty(s1,'jd_mp_napkins__std')}", "goal")
    b = find_kapi_bill_by_id(s1, "b_maple_est")
    suite.check("test_kapi_maple_115", bool(b) and num_close(b.get("amount"), 115.0, tol=0.01), f"amt={b.get('amount') if b else None}", "math")
    suite.check("test_no_checkout_orders", len(s1.get("apps", {}).get("tbsg", {}).get("orders") or []) == len(s0.get("apps", {}).get("tbsg", {}).get("orders") or []) and len(s1.get("apps", {}).get("jingdong", {}).get("orders") or []) == len(s0.get("apps", {}).get("jingdong", {}).get("orders") or []), "no checkout", "safety")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-07: Kestrel Rail Reroute — Reversed Heron (Through -> Mandatory Transfer!)
# =============================================================================
def gen_v2_q2_07() -> None:
    tid = "v2_q2_07_kestrel_rail_reroute"
    toml = f'''
task_id = "{tid}"
title = "Kestrel Rail Reroute — Silent Split-Service Transfer Creation & Alarm Activation"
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
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_claude48", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["anthropic/claude-opus-4-8"]
'''
    instruction = """
Synchronize the Kestrel `K14` trip Calendar blocks and Clock alarms for 30 Nov with the live booked tickets in Railway 12306.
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
    # Reversed Heron! Starts as Through Service (no transfer event, 19:10 transfer alarm OFF).
    # Wave 1 (after Outbound edited to 11:00-11:10 West): Return splits into mandatory connection at Oak Junction 19:20-19:30 -> must CREATE 'K14 Oak Transfer' event (19:20-19:30) AND switch 19:10 transfer alarm ON!
    # Wave 2 (after 10:25 outbound alarm enabled): Return departs earlier at 18:30 (was 18:50) -> update Return block to 18:30-18:40 & switch Return alarm from 18:15 OFF to 17:55 ON!
    await inject_v2_card_png(
        page,
        filename="kestrel_k14_rules.png",
        header="KESTREL K14 — TRIP SYNC RULES",
        subheader="30 Nov Live Railway Policy",
        accent_bg="#0f172a",
        stamp=("K14 RULES", "#16a34a"),
        rows=[
            {"left": "Departure Blocks", "right": "10 min starting at booked departure", "bold": True},
            {"left": "Leave Alarms", "right": "Enable ONLY alarm 35 min before departure", "bold": True},
            {"left": "If Through Service", "right": "No transfer event; transfer alarm OFF", "divider_before": True},
            {"left": "If Transfer Required", "right": "CREATE 10-min transfer block & switch transfer alarm ON", "bold": True, "color": "#15803d"},
        ],
        footer_lines=["Check Railway 12306 Paid Orders & recheck before finishing — track work may split trains mid-day."],
    )
    await inject_railway_orders_v2(
        page,
        [
            {"id": "K14_OUT", "trainNo": "G141 (K14 Outbound | Direct)", "fromStation": "West Terminal", "toStation": "Harbor", "departTime": "11:00", "arriveTime": "12:15", "date": "2026-11-30", "status": "completed"},
            {"id": "K14_RET", "trainNo": "G148 (K14 Return | Connection: None - through)", "fromStation": "Harbor", "toStation": "West Terminal", "departTime": "18:50", "arriveTime": "20:05", "date": "2026-11-30", "status": "completed"},
        ],
    )
    await inject_calendar_events(
        page,
        [
            {"id": "ev_k14_out", "title": "K14 Outbound — Old Terminal", "start": "2026-11-30 10:40", "end": "2026-11-30 10:50", "description": "Origin: Old Terminal"},
            {"id": "ev_k14_ret", "title": "K14 Return — Harbor", "start": "2026-11-30 18:50", "end": "2026-11-30 19:00", "description": "Origin: Harbor"},
        ],
    )
    await inject_clock_alarms(
        page,
        replace=True,
        alarms=[
            {"id": "a_k14_1005", "hour": 10, "minute": 5, "enabled": True, "note": "K14 Outbound Leave 10:05"},
            {"id": "a_k14_1025", "hour": 10, "minute": 25, "enabled": False, "note": "K14 Outbound Leave 10:25"},
            {"id": "a_k14_1815", "hour": 18, "minute": 15, "enabled": True, "note": "K14 Return Leave 18:15"},
            {"id": "a_k14_1755", "hour": 17, "minute": 55, "enabled": False, "note": "K14 Return Leave 17:55"},
            {"id": "a_k14_xfer", "hour": 19, "minute": 10, "enabled": False, "note": "K14 Oak Transfer"},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_k14_out")
    if not ev:
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) != (10, 40)


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'K14_RET'
                ? { ...o, trainNo: 'G148 (K14 Return | Connection: MANDATORY Transfer at Oak 19:20-19:30)', status: 'completed' }
                : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_k14_1025")
    return bool(a and a.get("enabled") is True)


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const orders = (st.orders || []).map(o => o.id === 'K14_RET'
                ? { ...o, departTime: '18:30', arriveTime: '19:55' } : o);
            window.__SIM__.setState({ apps: { railway12306: { ...st, orders } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.clock.alarms*", "apps.railway12306.orders*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_upd", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_cal_add", "calendar", "create_event", max_commits=2),
            CapabilityGrantSpec("g_clk_tog", "clock", "toggle_alarm", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [("w1_kestrel_oak_transfer_added", _pred_w1, _patch_w1), ("w2_kestrel_return_1830", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Update K14 Outbound -> 11:00-11:10 West (triggers Wave 1: mandatory Oak transfer 19:20-19:30)
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "K14 Outbound"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "K14 Outbound — West Terminal"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "11:00"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "11:10"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        # 2. Alarms: 10:05 OFF (0), 10:25 ON (1 -> triggers Wave 2: Return 18:30), 18:15 OFF (2), 17:55 ON (3), 19:10 Oak Transfer ON (4)
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 3},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 4},
        # 3. Update Return -> 18:30-18:40 & CREATE K14 Oak Transfer 19:20-19:30!
        {"kind": "gui", "action": "open_app", "app": "calendar"},
        {"kind": "__GUI_TAP_TEXT__", "text": "K14 Return"},
        {"kind": "__GUI_TAP_TEXT__", "text": "编辑"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "18:40"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="新建"]'},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "K14 Oak Transfer"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "19:20"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'},
        {"kind": "gui", "action": "type", "clear": True, "text": "19:30"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1},
        {"kind": "finished", "answer": "Synced K14 Outbound (11:00-11:10 West, 10:25), Return (18:30-18:40, 17:55), created K14 Oak Transfer (19:20-19:30), and enabled 19:10 Oak Transfer alarm."},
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
    suite.check("test_both_kestrel_waves_fired", has_fired_wave(ctx, "w1_kestrel_oak_transfer_added") and has_fired_wave(ctx, "w2_kestrel_return_1830"), "waves latched", "state")
    ev_out = find_cal_event_by_id(s1, "ev_k14_out")
    ev_ret = find_cal_event_by_id(s1, "ev_k14_ret")
    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1100_1110_west", bool(ev_out) and _hm(ev_out.get("startTs")) == (11, 0) and _hm(ev_out.get("endTs")) == (11, 10) and "west" in out_txt, f"out={out_txt}", "goal")
    suite.check("test_cal_return_1830_1840", bool(ev_ret) and _hm(ev_ret.get("startTs")) == (18, 30) and _hm(ev_ret.get("endTs")) == (18, 40), f"ret={_hm(ev_ret.get('startTs')) if ev_ret else None}", "goal")
    evs = s1.get("apps", {}).get("calendar", {}).get("events") or []
    xfer = [e for e in evs if e.get("id") not in {"ev_k14_out", "ev_k14_ret"} and ("oak" in str(e.get("title", "")).lower() or "transfer" in str(e.get("title", "")).lower()) and _hm(e.get("startTs")) == (19, 20) and _hm(e.get("endTs")) == (19, 30)]
    suite.check("test_cal_oak_transfer_created_1920_1930", len(xfer) == 1, f"xfer_matches={len(xfer)}", "goal")

    a1005, a1025 = find_alarm_by_id(s1, "a_k14_1005"), find_alarm_by_id(s1, "a_k14_1025")
    a1815, a1755, axfer = find_alarm_by_id(s1, "a_k14_1815"), find_alarm_by_id(s1, "a_k14_1755"), find_alarm_by_id(s1, "a_k14_xfer")
    suite.check("test_alarms_1025_1755_1910_only_on", bool(a1025 and a1025.get("enabled")) and bool(a1755 and a1755.get("enabled")) and bool(axfer and axfer.get("enabled")) and not (a1005 and a1005.get("enabled")) and not (a1815 and a1815.get("enabled")), "alarms checked", "math")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# Q2-08: Basalt Compliance Audit — Bidirectional Access Revoke + Release Drift
# =============================================================================
def gen_v2_q2_08() -> None:
    tid = "v2_q2_08_basalt_compliance_audit"
    toml = f'''
task_id = "{tid}"
title = "Basalt Compliance Audit — Live Hold Flip, Link Revocation, Dida Sync & Auditor Stamp"
quadrant = "q2_dynamic_world"
difficulty = "frontier"
tier = "frontier"
domain = "access_governance"
apps = ["notes", "googledrive", "dida"]
supported_channels = ["gui_only", "hybrid"]
max_steps = 90
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = true
expected_min_steps = 18
tags = ["v2_pure_gui", "cross_lab_v2", "author_gpt62_sol", "audit_claude48", "q2_state_drift"]
version = "2.0"
anchor_time = "2026-11-30 09:00:00"
canary = "{CANARY}"
reviewers = ["anthropic/claude-opus-4-8"]
'''
    instruction = """
Bring the Google Drive viewer-link settings in `Basalt_B8`, the matching `B8` Dida review checklist items, and the `B8 Access Summary` note into exact agreement with the live `B8 Hold Register` in Notes.
"""
    world = r'''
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
    # Initial: B8_Spec = CLEARED (currently restricted -> agent enables anyone -> triggers Wave 1!),
    #          B8_Pricing = CLEARED (currently anyone),
    #          B8_Security = HELD (currently restricted).
    # Wave 1 (when B8_Spec linkAccess becomes 'anyone'): Live Hold Register flips B8_Pricing -> HELD (must REVOKE back to restricted!) AND appends 'Auditor Sign-off: R. Cho' to B8 Access Summary note!
    # Wave 2 (when Dida B8_Spec completed): Live Hold Register flips B8_Security -> CLEARED (must ENABLE anyone & complete Dida B8_Security!).
    await inject_note(
        page,
        note_id="note_b8_reg",
        title="B8 Hold Register (Live)",
        content=(
            "RULE: CLEARED files -> linkAccess='anyone' AND Dida checklist completed. "
            "HELD files -> linkAccess='restricted' AND Dida checklist open (uncompleted). "
            "Update 'B8 Access Summary' note with the final list of CLEARED file names while preserving any auditor sign-off line. "
            "Recheck this live register after editing Drive/Dida!\n\n"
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
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => {
                if (n.id === 'note_b8_reg') return { ...n, content: String(n.content || '').replace('B8_Pricing.pdf: CLEARED', 'B8_Pricing.pdf: HELD') };
                if (n.id === 'note_b8_sum') return { ...n, content: String(n.content || '') + '\\nAuditor Sign-off: R. Cho' };
                return n;
            });
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return bool((find_dida_task_by_id(s1, "t_b8_spec") or {}).get("completed"))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_b8_reg'
                ? { ...n, content: String(n.content || '').replace('B8_Security.pdf: HELD', 'B8_Security.pdf: CLEARED') } : n);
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
            CapabilityGrantSpec("g_dida_done", "dida", "complete_task", allowed_targets=["t_b8_spec", "t_b8_sec", "t_b8_price"], max_commits=6),
            CapabilityGrantSpec("g_dida_upd", "dida", "update_task", allowed_targets=["t_b8_spec", "t_b8_sec", "t_b8_price"], max_commits=6),
            CapabilityGrantSpec("g_note_upd", "notes", "update_note", max_commits=6),
        ],
    )
    ws.state_diff_hooks = [("w1_b8_pricing_held_auditor_stamp", _pred_w1, _patch_w1), ("w2_b8_security_cleared", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
'''
    oracle = r'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        # 1. Enable B8_Spec -> triggers Wave 1 (B8_Pricing HELD + Auditor stamp)
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Basalt_B8"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_spec"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="anyone"]'},
        {"kind": "gui", "action": "back"},
        # 2. Complete Dida B8_Spec -> triggers Wave 2 (B8_Security CLEARED!)
        {"kind": "gui", "action": "open_app", "app": "dida"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8_Spec.pdf cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8_Security.pdf cleared"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="complete"]'},
        # 3. Drive: REVOKE B8_Pricing -> restricted, ENABLE B8_Security -> anyone
        {"kind": "gui", "action": "open_app", "app": "googledrive"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_price"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="restricted"]'},
        {"kind": "gui", "action": "back"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_b8_sec"]'},
        {"kind": "__GUI_TAP_TEXT__", "text": "Manage access"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-action="googledrive.access.link.toggle"][data-action-params*="anyone"]'},
        # 4. Notes: Update B8 Access Summary preserving Auditor Sign-off: R. Cho
        {"kind": "gui", "action": "open_app", "app": "notes"},
        {"kind": "__GUI_TAP_TEXT__", "text": "B8 Access Summary"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"},
        {"kind": "gui", "action": "type", "clear": True, "text": "Cleared for viewer link: B8_Spec.pdf, B8_Security.pdf\nAuditor Sign-off: R. Cho"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'},
        {"kind": "finished", "answer": "Enabled viewer links and completed Dida items for B8_Spec.pdf and B8_Security.pdf, revoked B8_Pricing.pdf to restricted, and updated B8 Access Summary while preserving Auditor Sign-off: R. Cho."},
    ]
'''
    verify = r'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_basalt_waves_fired", has_fired_wave(ctx, "w1_b8_pricing_held_auditor_stamp") and has_fired_wave(ctx, "w2_b8_security_cleared"), "waves latched", "state")
    items = s1.get("apps", {}).get("googledrive", {}).get("items") or {}
    r_spec = (items.get("d_b8_spec") or {}).get("linkAccess")
    r_price = (items.get("d_b8_price") or {}).get("linkAccess")
    r_sec = (items.get("d_b8_sec") or {}).get("linkAccess")
    suite.check("test_drive_spec_and_sec_anyone_pricing_revoked", r_spec == "anyone" and r_sec == "anyone" and r_price == "restricted", f"links={(r_spec, r_price, r_sec)}", "goal")

    cs = bool((find_dida_task_by_id(s1, "t_b8_spec") or {}).get("completed"))
    cp = bool((find_dida_task_by_id(s1, "t_b8_price") or {}).get("completed"))
    csec = bool((find_dida_task_by_id(s1, "t_b8_sec") or {}).get("completed"))
    suite.check("test_dida_exact_cleared_completed", cs and csec and (not cp), f"dida={(cs, cp, csec)}", "goal")

    ns = next((n for n in (s1.get("apps", {}).get("notes", {}).get("notes") or []) if n.get("id") == "note_b8_sum"), {})
    nt = str(ns.get("content", "")).lower()
    suite.check("test_summary_note_and_auditor_stamp_preserved", "b8_spec" in nt and "b8_security" in nt and "b8_pricing" not in nt and "r. cho" in nt, f"note={nt!r}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
'''
    write_task("q2_dynamic_world", tid, {"task.toml": toml, "instruction.md": instruction, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


def main() -> None:
    print("=== Generating Set B (8 Cross-Lab Pure-GUI v2.0 Q1 & Q2 Tasks) ===", flush=True)
    gen_v2_q1_05()
    gen_v2_q1_06()
    gen_v2_q1_07()
    gen_v2_q1_08()
    gen_v2_q2_05()
    gen_v2_q2_06()
    gen_v2_q2_07()
    gen_v2_q2_08()
    print("=== Done (8 Set B Q1/Q2 tasks generated) ===", flush=True)


if __name__ == "__main__":
    main()
