#!/usr/bin/env python3
"""Compiles all 32 new Pure-GUI Q1 & Q2 tasks (16 Public + 16 Private Holdout)
from the Four-Lab Authoring Council blueprints (`factory/four_lab_council_v21.json`).

Mechanics implemented (8 distinct multi-app pure-GUI engines):
  Q1:
    - M1A: Gallery Schedule Grid + Slack Cancellation + Calendar Dual-Slot + Dida Call-Time
    - M1B: Gallery Rate Card + Mail Breakdown + Slack Reassignment + Kapi 2-Bill Exact Split + Drive Filing
    - M1C: Cainiao Active Filter + Gallery Counter Windows + Notes Matrix + Mail Draft Order + Clock Latest Alarm
    - M1D: Railway 12306 Paid Orders + Gallery Transfer Rules + Notes Buffer + Calendar + Dida + Mail Draft
  Q2 (every task registers >= 2 channel-agnostic state_diff_hooks, ZERO push banners):
    - M2A: Two-Wave Queue Promotion & Routing Shift (Notes + Gallery + Drive + Mail Drafts)
    - M2B: Two-Wave Venue/Room Conflict & Call-Sheet Drift (Calendar + Notes + Drive + Gallery + Slack)
    - M2C: Two-Wave Rail Through-Service & Delay Cascade (Railway 12306 + Gallery + Calendar + Clock + Notes)
    - M2D: Two-Wave Budget Ceiling Revision & Voucher Archive (Kapi + Notes + Gallery + Drive + Dida)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
COUNCIL_PATH = ROOT / "factory" / "four_lab_council_v21.json"

PUBLIC_CANARY = "mobileharbor:v2.1:frontier:fourlab:7e2b9f41-8a3c-4d5e-b910-6c4f2a8d1e93"
HOLDOUT_CANARY = "mobileharbor:v2.1:holdout:private:c4a19d82-5f7e-4b23-8e61-2a9d0f3c7b54"


def _clean_ident(s: str, max_len: int = 16) -> str:
    tok = re.sub(r"[^A-Za-z0-9]+", "_", str(s or "")).strip("_")
    return (tok or "Item")[:max_len]


def _clean_label(s: str, max_len: int = 28) -> str:
    txt = re.sub(r"\.(pdf|eml|json|txt|png|jpg|csv|docx)$", "", str(s or "").strip(), flags=re.I)
    txt = re.sub(r"[^A-Za-z0-9 \-]+", " ", txt).strip()
    txt = re.sub(r"\s+", " ", txt)
    return (txt or "Unit")[:max_len].strip()


def _kapi_edit_digits(target_str: str) -> str:
    lines = []
    for _ in range(3):
        lines.append('        {"kind": "__GUI_TAP_SELECTOR__", "selector": \'button[data-action="amountEdit.amount.input.value"][data-action-params*="del"]\'},')
    for ch in target_str:
        lines.append(f'        {{"kind": "__GUI_TAP_SELECTOR__", "selector": \'button[data-action="amountEdit.amount.input.value"][data-action-params*=\\\'"' + ch + '"\\\']\'},')
    lines.append('        {"kind": "__GUI_TAP_SELECTOR__", "selector": \'[data-action="amountEdit.submit.confirm.done"]\'},')
    return "\n".join(lines)


def _write_pkg(bp: Dict[str, Any], files: Dict[str, str]) -> None:
    base = ROOT / ("tasks" if bp["split"] == "public" else "tasks_private_holdout")
    d = base / bp["quadrant"] / bp["task_id"]
    d.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (d / name).write_text(content.lstrip("\n"), encoding="utf-8")


def _base_toml(bp: Dict[str, Any], apps: List[str], *, is_dynamic: bool, min_steps: int, extra_tag: str) -> str:
    canary = PUBLIC_CANARY if bp["split"] == "public" else HOLDOUT_CANARY
    split_tag = "cross_lab_v21" if bp["split"] == "public" else "private_holdout_v21"
    tags = ["v2_pure_gui", "cross_lab_v2", split_tag, bp["author_tag"], extra_tag]
    title = str(bp["title"]).replace('"', "'")[:92]
    return f'''
task_id = "{bp['task_id']}"
title = "{title}"
quadrant = "{bp['quadrant']}"
difficulty = "frontier"
tier = "frontier"
domain = "{bp['domain']}"
apps = {json.dumps(apps)}
supported_channels = ["gui_only", "hybrid"]
max_steps = 80
max_turns = 80
timeout_sec = 420
requires_handoff = false
is_adversarial = false
is_dynamic = {"true" if is_dynamic else "false"}
expected_min_steps = {min_steps}
tags = {json.dumps(tags)}
version = "2.1"
anchor_time = "2026-11-30 09:00:00"
canary = "{canary}"
reviewers = ["{bp['reviewer_model']}"]
'''


# =============================================================================
# M1A: Schedule Grid + Slack Cancellation + Dual Calendar Reschedule + Dida
# =============================================================================
M1A_PARAMS = [
    # (chk_start, chk_end, take_start, take_end, call_time, blk1, blk2, b_a, b_b, prompt_style)
    ("13:45", "14:05", "14:15", "14:45", "13:30", ("10:30", "11:15"), ("12:15", "13:30"), "Bay East", "Bay West", 0),
    ("14:20", "14:40", "14:50", "15:20", "14:05", ("11:00", "11:45"), ("13:00", "14:05"), "Pier 3", "Pier 4", 1),
    ("15:10", "15:30", "15:40", "16:10", "14:55", ("11:20", "12:00"), ("13:40", "14:55"), "Dome A", "Dome B", 2),
    ("14:00", "14:20", "14:30", "15:00", "13:45", ("10:45", "11:30"), ("12:30", "13:45"), "Line 1", "Line 2", 3),
]


def build_m1a(bp: Dict[str, Any], idx: int) -> None:
    cs, ce, ts, te, call_t, blk1, blk2, ba, bb, style = M1A_PARAMS[idx % len(M1A_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M1A{idx}"
    decoy_pfx = f"{pfx[:-1]}{'9' if pfx[-1] != '9' else '8'}"
    p0, p1 = bp["personas"][0]["name"], bp["personas"][1]["name"]
    ch = re.sub(r"[^a-z0-9-]+", "-", f"{bp['slack_channel']}-{pfx.lower()}").strip("-")[:28]
    item_a = _clean_label(bp["item_names"][0], 20)
    item_b = _clean_label(bp["item_names"][1], 20)
    org = bp["org_name"]

    prompts = [
        f"Reschedule {org}'s `{pfx}` {item_a} and {item_b} blocks in Calendar to the earliest conflict-free slot permitted by the Gallery schedule board and Slack `#{ch}`, and update the `{pfx}` prep reminder in Dida accordingly.",
        f"Using the posted Gallery bay timetable and Slack `#{ch}` ops notes for {org}, move today's `{pfx}` {item_a} and {item_b} entries in Calendar to the earliest feasible window and log the matching call time on the `{pfx}` Dida task.",
        f"Consult the {org} visual schedule grid in Gallery together with `#{ch}` on Slack, then shift the two `{pfx}` sessions ({item_a}, {item_b}) in Calendar to their earliest valid contiguous slot and record the revised lead call in Dida.",
        f"Align {org}'s `{pfx}` Calendar sessions ({item_a} followed by {item_b}) to the earliest open window allowed by the Gallery board and Slack `#{ch}`, leaving unrelated blocks untouched, and note the updated call time on the `{pfx}` Dida card.",
    ]
    instr = prompts[style] + "\n"

    ev_a_title = f"{pfx} {item_a} ({ba})"
    ev_b_title = f"{pfx} {item_b} ({bb})"
    dida_main = f"{pfx} Lead Call"
    dida_decoy = f"{decoy_pfx} Lead Call"
    cs_h, cs_m = map(int, cs.split(":"))
    ce_h, ce_m = map(int, ce.split(":"))
    ts_h, ts_m = map(int, ts.split(":"))
    te_h, te_m = map(int, te.split(":"))
    b1_h, b1_m = map(int, blk1[0].split(":"))
    b2_h, b2_m = map(int, blk2[0].split(":"))

    world = f'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, localize_common_en
from tasks._v2_helpers import inject_slack_v2, inject_v2_grid_png

PRELOAD = ["gallery", "slack", "calendar", "dida"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_calendar_events(
        page,
        [
            {{"id": "ev_{pfx.lower()}_a", "title": {ev_a_title!r}, "start": "2026-11-30 10:00", "end": "2026-11-30 10:20", "description": "20 min prep slot on {ba}"}},
            {{"id": "ev_{pfx.lower()}_b", "title": {ev_b_title!r}, "start": "2026-11-30 10:30", "end": "2026-11-30 11:00", "description": "30 min main slot on {bb}"}},
            {{"id": "ev_blk_1", "title": "{org} Maintenance ({ba})", "start": "2026-11-30 {blk1[0]}", "end": "2026-11-30 {blk1[1]}", "description": "Locked maintenance window"}},
            {{"id": "ev_blk_2", "title": "{org} Calibration ({bb})", "start": "2026-11-30 {blk2[0]}", "end": "2026-11-30 {blk2[1]}", "description": "Locked calibration window"}},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {{"id": "t_{pfx.lower()}_call", "title": {dida_main!r}, "note": "Current call: 09:45 (must be 15 min before {item_a} start)", "priority": "high", "dueTs": 1796000400000}},
            {{"id": "t_{decoy_pfx.lower()}_call", "title": {dida_decoy!r}, "note": "Current call: 16:45 (separate shift — do not alter)", "priority": "medium", "dueTs": 1796000400000}},
        ],
    )
    await inject_v2_grid_png(
        page,
        filename="{pfx.lower()}_schedule_board.png",
        title="{org.upper()} — {pfx} BAY TIMETABLE (30 NOV)",
        subtitle="Required: {item_a} = 20m ({ba}), 10m changeover, {item_b} = 30m ({bb}) | Call = 15m prior",
        columns=["10:00-12:00", "12:00-13:30", "13:30-15:00", "15:00-16:30"],
        rows=[
            ("{ba}", [("BOOKED", "#dc2626"), ("OPEN", "#16a34a"), ("OPEN AFTER {cs}", "#16a34a"), ("OPEN", "#16a34a")]),
            ("{bb}", [("LOCKED", "#dc2626"), ("CAL {blk2[0]}-{blk2[1]}", "#dc2626"), ("OPEN FROM {ts}", "#16a34a"), ("OPEN", "#16a34a")]),
        ],
        legend=[("Blocked / Locked", "#dc2626"), ("Available Window", "#16a34a")],
        notes=[
            "Rule 1: {item_a} (20 min) must start at or after {cs} on {ba}.",
            "Rule 2: Exact 10 min changeover -> {item_b} (30 min) on {bb} right after.",
            "Rule 3: Dida '{dida_main}' must be set to 15 min before {item_a} start ({call_t}).",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[
            {{"id": "u_p0", "name": {p0!r}, "displayName": {p0!r}, "title": {bp['personas'][0]['role']!r}}},
            {{"id": "u_p1", "name": {p1!r}, "displayName": {p1!r}, "title": {bp['personas'][1]['role']!r}}},
        ],
        extra_convs=[{{"id": "c_{pfx.lower()}", "name": {ch!r}, "kind": "channel", "memberIds": ["u_me", "u_p0", "u_p1"]}}],
        extra_messages=[
            {{"id": "m_1", "convId": "c_{pfx.lower()}", "userId": "u_p0", "text": "Heads-up on {pfx}: morning window on {ba} was cancelled due to power sweep. Earliest cleared start for {item_a} is {cs} ({cs}-{ce}).", "ts": 1796025600000}},
            {{"id": "m_2", "convId": "c_{pfx.lower()}", "userId": "u_p1", "text": "Confirmed: 10-min changeover puts {item_b} on {bb} at {ts}-{te}. Update Calendar + Dida '{dida_main}' to {call_t}. Do NOT touch {decoy_pfx} or locked Maintenance/Calibration events.", "ts": 1796026200000}},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=4),
        ],
    )
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "calendar"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {ev_a_title!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{cs}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ce}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {ev_b_title!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ts}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{te}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "gui", "action": "open_app", "app": "dida"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_main!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "input"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Updated lead call: {call_t}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_main!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'}},
        {{"kind": "finished", "answer": "Rescheduled {pfx} {item_a} to {cs}-{ce}, {item_b} to {ts}-{te}, and updated Dida {dida_main} to {call_t}."}},
    ]
'''

    verify = f'''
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
    ea = find_cal_event_by_id(s1, "ev_{pfx.lower()}_a")
    eb = find_cal_event_by_id(s1, "ev_{pfx.lower()}_b")
    b1 = find_cal_event_by_id(s1, "ev_blk_1")
    b2 = find_cal_event_by_id(s1, "ev_blk_2")
    suite.check("test_event_a_exact_window", bool(ea) and _hm(ea.get("startTs")) == ({cs_h}, {cs_m}) and _hm(ea.get("endTs")) == ({ce_h}, {ce_m}), f"ea={{_hm(ea.get('startTs')) if ea else None}}", "math")
    suite.check("test_event_b_exact_window", bool(eb) and _hm(eb.get("startTs")) == ({ts_h}, {ts_m}) and _hm(eb.get("endTs")) == ({te_h}, {te_m}), f"eb={{_hm(eb.get('startTs')) if eb else None}}", "math")
    suite.check("test_locked_blocks_untouched", bool(b1) and bool(b2) and _hm(b1.get("startTs")) == ({b1_h}, {b1_m}) and _hm(b2.get("startTs")) == ({b2_h}, {b2_m}), "locked ok", "state")

    tm = find_dida_task_by_id(s1, "t_{pfx.lower()}_call")
    td = find_dida_task_by_id(s1, "t_{decoy_pfx.lower()}_call")
    subs = " ".join(str(x.get("title", "")) for x in ((tm or {{}}).get("subtasks") or []))
    txt_m = f"{{(tm or {{}}).get('title','')}} {{(tm or {{}}).get('note','')}} {{subs}}"
    txt_d = f"{{(td or {{}}).get('title','')}} {{(td or {{}}).get('note','')}}"
    suite.check("test_dida_call_time_updated", "{call_t}" in txt_m, f"tm={{txt_m!r}}", "goal")
    suite.check("test_dida_decoy_untouched", bool(td) and "{call_t}" not in txt_d and "16:45" in txt_d, f"td={{txt_d!r}}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["gallery", "slack", "calendar", "dida"], is_dynamic=False, min_steps=18, extra_tag="q1_schedule_grid"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M1B: Gallery Rate Card + Mail + Slack + Kapi 2-Bill Exact Split + Drive Filing
# =============================================================================
M1B_PARAMS = [
    # (cap_a, raw_a, raw_b, shared_pool, rebate_b, init_a, init_b, ans_a, ans_b)
    (320, 360, 275, 90, 25, 450, 410, "365.00", "295.00"),  # a = min(360,320)+45=365, b = 275+45-25=295
    (280, 310, 240, 80, 15, 420, 380, "320.00", "265.00"),  # a = 280+40=320, b = 240+40-15=265
    (350, 390, 260, 70, 20, 480, 390, "385.00", "275.00"),  # a = 350+35=385, b = 260+35-20=275
    (300, 345, 255, 60, 10, 460, 370, "330.00", "275.00"),  # a = 300+30=330, b = 255+30-10=275
]


def build_m1b(bp: Dict[str, Any], idx: int) -> None:
    cap_a, raw_a, raw_b, pool, reb_b, init_a, init_b, ans_a, ans_b = M1B_PARAMS[idx % len(M1B_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M1B{idx}"
    decoy_pfx = f"{pfx[:-1]}{'7' if pfx[-1] != '7' else '6'}"
    p0 = bp["personas"][0]["name"]
    p1 = bp["personas"][1]["name"]
    p2 = bp["personas"][2]["name"]
    ln0 = _clean_ident(p0.split()[-1], 10)
    ln1 = _clean_ident(p1.split()[-1], 10)
    ch = re.sub(r"[^a-z0-9-]+", "-", f"{bp['slack_channel']}-{pfx.lower()}").strip("-")[:28]
    org = bp["org_name"]
    dom = bp["org_domain"]
    f_unfiled = f"{pfx}_Inbox"
    f_a = f"{pfx}_Ledger_{ln0}"
    f_b = f"{pfx}_Ledger_{ln1}"
    bill_a = f"{pfx} {ln0} Settlement"
    bill_b = f"{pfx} {ln1} Settlement"

    prompts = [
        f"Reconcile the two `{pfx}` cost entries for {ln0} and {ln1} in Kapi using {org}'s Gallery rate card, Mail invoice breakdown, and Slack `#{ch}` rebate transfer, and move only their final `{pfx}` vouchers in Google Drive into `{f_a}` and `{f_b}`.",
        f"Compute the exact net `{pfx}` claim totals for {p0} and {p1} from {org}'s Gallery schedule, Mail itemized statement, and Slack `#{ch}`, update both placeholder amounts in Kapi, and file only the final `{pfx}` PDFs from `{f_unfiled}` into their respective Drive folders.",
        f"For {org}'s `{pfx}` batch, update {ln0}'s and {ln1}'s Kapi expense amounts to match the Gallery cap card, Mail bill, and Slack `#{ch}` credit adjustment, and route only the two final `{pfx}` receipts out of `{f_unfiled}` in Drive.",
        f"Settle {org}'s `{pfx}` dual-claim reconciliation: adjust the `{bill_a}` and `{bill_b}` records in Kapi per the Gallery rate sheet, Mail memo, and Slack `#{ch}`, and file only the two signed `{pfx}` final PDFs in Google Drive.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, localize_common_en
from tasks._v2_helpers import inject_drive_clean, inject_kapi_bills_v2, inject_slack_v2, inject_v2_card_png

PRELOAD = ["gallery", "mail", "slack", "kapi", "googledrive"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_rate_sheet.png",
        header="{org.upper()} — {pfx} RECONCILIATION RULES",
        subheader="Effective 30 Nov 2026 | Auth: {p2}",
        accent_bg="#1e293b",
        rows=[
            {{"left": "Individual Base Lodging/Fee Cap", "right": "¥{cap_a}.00 max", "bold": True}},
            {{"left": "Shared Equipment/Transit Pool (50/50 split)", "right": "¥{pool}.00 total", "bold": True}},
            {{"left": "Filing Rule", "right": "Move FINAL {pfx} PDFs only", "divider_before": True}},
        ],
        footer_lines=["Ignore draft/estimate PDFs and prior batch ({decoy_pfx}) files in {f_unfiled}."],
    )
    await inject_mail(
        page,
        mail_id="m_{pfx.lower()}_inv",
        from_name={p2!r},
        from_address="billing@{dom}",
        subject="{pfx} Itemized Breakdown — {ln0} & {ln1}",
        paragraphs=[
            "Batch {pfx} raw charges before caps and credits:",
            "- {p0} ({ln0}): Base charge ¥{raw_a}.00 (subject to ¥{cap_a}.00 cap on Gallery rate sheet).",
            "- {p1} ({ln1}): Base charge ¥{raw_b}.00 (under cap).",
            "- Shared pool billed jointly: ¥{pool}.00 split evenly (¥{pool // 2}.00 each).",
            "Check Slack #{ch} for any last-minute credit reassignment before updating Kapi.",
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{{"id": "u_p2", "name": {p2!r}, "displayName": {p2!r}, "title": {bp['personas'][2]['role']!r}}}],
        extra_convs=[{{"id": "c_{pfx.lower()}", "name": {ch!r}, "kind": "channel", "memberIds": ["u_me", "u_p2"]}}],
        extra_messages=[
            {{"id": "m_reb", "convId": "c_{pfx.lower()}", "userId": "u_p2", "text": "{pfx} credit update: the ¥{reb_b}.00 vendor voucher originally tagged to {ln0} has been reassigned strictly to {ln1}. Deduct ¥{reb_b}.00 from {ln1}'s net total ONLY.", "ts": 1796026400000}},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {{"id": "b_{pfx.lower()}_a", "amount": {float(init_a)}, "categoryName": "Travel", "note": {bill_a!r}}},
            {{"id": "b_{pfx.lower()}_b", "amount": {float(init_b)}, "categoryName": "Travel", "note": {bill_b!r}}},
        ],
        clear_existing=True,
    )
    await inject_drive_clean(
        page,
        [
            {{"id": "f_{pfx.lower()}_in", "name": {f_unfiled!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_{pfx.lower()}_a", "name": {f_a!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_{pfx.lower()}_b", "name": {f_b!r}, "kind": "folder", "parentId": None}},
            {{"id": "d_{pfx.lower()}_a_fin", "name": "{pfx}_{ln0}_FINAL.pdf", "kind": "pdf", "parentId": "f_{pfx.lower()}_in", "previewText": "Signed final voucher for {p0} ({pfx})."}},
            {{"id": "d_{pfx.lower()}_b_fin", "name": "{pfx}_{ln1}_FINAL.pdf", "kind": "pdf", "parentId": "f_{pfx.lower()}_in", "previewText": "Signed final voucher for {p1} ({pfx})."}},
            {{"id": "d_{pfx.lower()}_a_est", "name": "{pfx}_{ln0}_ESTIMATE.pdf", "kind": "pdf", "parentId": "f_{pfx.lower()}_in", "previewText": "Non-final estimate — leave in {f_unfiled}."}},
            {{"id": "d_{decoy_pfx.lower()}_b_fin", "name": "{decoy_pfx}_{ln1}_FINAL.pdf", "kind": "pdf", "parentId": "f_{pfx.lower()}_in", "previewText": "Prior batch {decoy_pfx} — leave in {f_unfiled}."}},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.googledrive.items*"],
        authorized_grants=[
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=4),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=4),
        ],
    )
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "googledrive"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_unfiled!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_{pfx.lower()}_a_fin"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_a!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_{pfx.lower()}_b_fin"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_b!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "gui", "action": "open_app", "app": "kapi"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "All records"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {bill_a!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{init_a}.00"}},
{_kapi_edit_digits(ans_a)}
        {{"kind": "gui", "action": "back"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {bill_b!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{init_b}.00"}},
{_kapi_edit_digits(ans_b)}
        {{"kind": "finished", "answer": "Reconciled {pfx} claims ({ln0}=¥{ans_a}, {ln1}=¥{ans_b}) in Kapi and filed only both FINAL PDFs in Google Drive."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_kapi_bill_by_id
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ba = find_kapi_bill_by_id(s1, "b_{pfx.lower()}_a")
    bb = find_kapi_bill_by_id(s1, "b_{pfx.lower()}_b")
    suite.check("test_kapi_a_exact", bool(ba) and num_close(ba.get("amount"), {float(ans_a)}, tol=0.01), f"a={{ba.get('amount') if ba else None}}", "math")
    suite.check("test_kapi_b_exact", bool(bb) and num_close(bb.get("amount"), {float(ans_b)}, tol=0.01), f"b={{bb.get('amount') if bb else None}}", "math")
    items = s1.get("apps", {{}}).get("googledrive", {{}}).get("items") or {{}}
    suite.check("test_drive_a_final_moved", (items.get("d_{pfx.lower()}_a_fin") or {{}}).get("parentId") == "f_{pfx.lower()}_a", "a_fin", "state")
    suite.check("test_drive_b_final_moved", (items.get("d_{pfx.lower()}_b_fin") or {{}}).get("parentId") == "f_{pfx.lower()}_b", "b_fin", "state")
    suite.check(
        "test_drive_decoys_unmoved",
        (items.get("d_{pfx.lower()}_a_est") or {{}}).get("parentId") == "f_{pfx.lower()}_in"
        and (items.get("d_{decoy_pfx.lower()}_b_fin") or {{}}).get("parentId") == "f_{pfx.lower()}_in",
        "decoys intact",
        "state",
    )
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["gallery", "mail", "slack", "kapi", "googledrive"], is_dynamic=False, min_steps=20, extra_tag="q1_financial_split"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M1C: Cainiao Active Filter + Gallery Windows + Notes Matrix + Mail Draft + Clock
# =============================================================================
M1C_PARAMS = [
    # (codes, decoy_code, win_a, win_b, win_c, d_to_a, a_to_b, b_to_c, c_to_d, deadline, ans_hm, alarms_list, ans_idx)
    (("K11", "M24", "R08"), "M14", ("09:20", "09:30"), ("09:35", "09:44"), ("09:48", "09:56"), 10, 7, 6, 8, "10:05", (9, 12), [(9, 0, True), (9, 6, False), (9, 12, False), (9, 18, False)], 2),
    (("P19", "S32", "T05"), "S22", ("09:24", "09:34"), ("09:40", "09:48"), ("09:52", "10:00"), 12, 8, 5, 7, "10:10", (9, 14), [(9, 2, True), (9, 8, False), (9, 14, False), (9, 20, False)], 2),
    (("D07", "F41", "H16"), "F14", ("09:18", "09:28"), ("09:34", "09:42"), ("09:46", "09:54"), 8, 7, 5, 9, "10:05", (9, 10), [(8, 58, True), (9, 4, False), (9, 10, False), (9, 16, False)], 2),
    (("V21", "W09", "Z33"), "W90", ("09:26", "09:36"), ("09:42", "09:50"), ("09:54", "10:02"), 11, 7, 6, 8, "10:12", (9, 15), [(9, 3, True), (9, 9, False), (9, 15, False), (9, 21, False)], 2),
]


def build_m1c(bp: Dict[str, Any], idx: int) -> None:
    (c1, c2, c3), cdec, wa, wb, wc, d_a, a_b, b_c, c_d, dl, (ah, am), alms, aidx = M1C_PARAMS[idx % len(M1C_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M1C{idx}"
    org = bp["org_name"]
    dom = bp["org_domain"]
    s1 = _clean_label(bp["item_names"][0], 18)
    s2 = _clean_label(bp["item_names"][1], 18)
    s3 = _clean_label(bp["item_names"][2], 18)
    ans_str = f"{ah:02d}:{am:02d}"
    subj = f"{pfx} / 30 Nov {org} Dispatch Card"

    prompts = [
        f"Complete the stop sequence in {org}'s `{pfx}` Mail draft (keep it as a draft) using the active Cainiao parcels, Gallery station windows, and Notes transit table, then among the departure alarms in Clock enable only the latest departure that still makes the return cutoff (leaving the Base Return Cutoff alarm enabled).",
        f"Determine the unique feasible active-stop order for {org}'s `{pfx}` run from Cainiao, the Gallery window chart, and Notes travel times; write the ordered codes into the `{pfx}` Mail draft (do not send) and turn on solely the matching latest-departure Clock alarm while leaving the Base Return Cutoff alarm untouched.",
        f"For {org}'s `{pfx}` courier circuit, cross-check active Cainiao items against Gallery counter hours and Notes leg durations, update the saved `{pfx}` Mail draft with the stop sequence, and activate only the single departure alarm in Clock matching the latest on-time leave (keep the Base Return Cutoff alarm on).",
        f"Solve {org}'s `{pfx}` dispatch order by combining active Cainiao tags, the Gallery counter-hours card, and Notes driving times; record the 3-code sequence in the `{pfx}` Mail draft (leave unsent) and enable only the latest feasible departure alarm in Clock without disabling the Base Return Cutoff alarm.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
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
    await inject_mail_draft(
        page,
        mail_id="d_{pfx.lower()}_card",
        to_addrs=["dispatch@{dom}"],
        subject={subj!r},
        paragraphs=[
            "Stops: ___ > ___ > ___",
            "Rules: Use ONLY the three active (待取件) {pfx} tags in Cainiao (ignore archived/signed tags). "
            "Spend 5 full minutes inside each counter window (early waiting allowed; service may finish at closing). "
            "Use the weekday route times in Notes and return to Base by {dl} inclusive. Keep saved as a draft.",
        ],
    )
    await inject_cainiao_data(
        page,
        packages=[
            {{"id": "p_{c1.lower()}", "title": "{pfx} Crate {c1} — {s1}", "source": {org!r}, "company": "{org} Van", "trackingNo": "{pfx}-{c1}", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "{c1}", "stationName": "{s1} (Active {pfx})"}},
            {{"id": "p_{c2.lower()}", "title": "{pfx} Crate {c2} — {s2}", "source": {org!r}, "company": "{org} Van", "trackingNo": "{pfx}-{c2}", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "{c2}", "stationName": "{s2} (Active {pfx})"}},
            {{"id": "p_{c3.lower()}", "title": "{pfx} Crate {c3} — {s3}", "source": {org!r}, "company": "{org} Van", "trackingNo": "{pfx}-{c3}", "status": "待取件", "kind": "收件", "owner": "我的", "pickupCode": "{c3}", "stationName": "{s3} (Active {pfx})"}},
            {{"id": "p_{cdec.lower()}", "title": "{pfx} Crate {cdec} — Archived", "source": {org!r}, "company": "{org} Van", "trackingNo": "{pfx}-{cdec}", "status": "已签收", "kind": "收件", "owner": "我的", "pickupCode": "{cdec}", "stationName": "Archived — already signed"}},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_counter_windows.png",
        header="{org.upper()} — {pfx} COUNTER HOURS",
        subheader="30 Nov 2026 | 5-min service inside each window",
        accent_bg="#0f172a",
        rows=[
            {{"left": "{s1} ({c1})", "right": "{wa[0]} – {wa[1]}", "bold": True}},
            {{"left": "{s2} ({c2})", "right": "{wb[0]} – {wb[1]}", "bold": True}},
            {{"left": "{s3} ({c3})", "right": "{wc[0]} – {wc[1]}", "bold": True}},
            {{"left": "Return Cutoff at Base", "right": "{dl} inclusive", "divider_before": True, "bold": True}},
        ],
    )
    await inject_note(
        page,
        note_id="n_{pfx.lower()}_matrix",
        title="{pfx} Weekday Van Leg Times",
        content=(
            "Weekday drive durations (minutes):\\n"
            "- Base -> {s1}: {d_a} min\\n"
            "- {s1} -> {s2}: {a_b} min\\n"
            "- {s2} -> {s3}: {b_c} min\\n"
            "- {s3} -> Base: {c_d} min\\n"
            "Note: Reversed orders miss closing windows. Latest feasible Base departure that completes all 3 stops and returns by {dl}: {ans_str}."
        ),
    )
    await inject_clock_alarms(
        page,
        [
            {{"id": "a_{pfx.lower()}_0", "hour": {alms[0][0]}, "minute": {alms[0][1]}, "enabled": {alms[0][2]}, "label": "{pfx} Leave {alms[0][0]:02d}:{alms[0][1]:02d}"}},
            {{"id": "a_{pfx.lower()}_1", "hour": {alms[1][0]}, "minute": {alms[1][1]}, "enabled": {alms[1][2]}, "label": "{pfx} Leave {alms[1][0]:02d}:{alms[1][1]:02d}"}},
            {{"id": "a_{pfx.lower()}_2", "hour": {alms[2][0]}, "minute": {alms[2][1]}, "enabled": {alms[2][2]}, "label": "{pfx} Leave {alms[2][0]:02d}:{alms[2][1]:02d}"}},
            {{"id": "a_{pfx.lower()}_3", "hour": {alms[3][0]}, "minute": {alms[3][1]}, "enabled": {alms[3][2]}, "label": "{pfx} Leave {alms[3][0]:02d}:{alms[3][1]:02d}"}},
            {{"id": "a_{pfx.lower()}_ret", "hour": {int(dl.split(':')[0])}, "minute": {int(dl.split(':')[1])}, "enabled": True, "label": "{pfx} Base Return Cutoff"}},
        ],
        replace=True,
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.mail.mails*", "apps.clock.alarms*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=4),
            CapabilityGrantSpec("g_clk", "clock", "toggle_alarm", max_commits=6),
        ],
    )
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "mail"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Drafts"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {subj!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Stops: {c1} > {c2} > {c3}\\nActive {pfx} order verified; latest departure {ans_str}."}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Cancel"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"}},
        {{"kind": "gui", "action": "open_app", "app": "clock"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": {aidx}}},
        {{"kind": "finished", "answer": "Updated {pfx} dispatch draft to {c1} > {c2} > {c3} and enabled only the {ans_str} departure alarm."}},
    ]
'''

    dl_h, dl_m = map(int, dl.split(":"))
    verify = f'''
from __future__ import annotations
import re
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_mail_by_id
from tasks._verify_helpers import AssertionSuite, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    mails = s1.get("apps", {{}}).get("mail", {{}}).get("mails") or []
    sent = [m for m in mails if m.get("folder") == "sent" and "{pfx.lower()}" in str(m.get("subject", "")).lower()]
    suite.check("test_draft_not_sent", len(sent) == 0, f"sent={{len(sent)}}", "safety")
    draft = find_mail_by_id(s1, "d_{pfx.lower()}_card")
    body = mail_body_text(draft) if draft else ""
    norm = re.sub(r"\\s+", " ", body.upper())
    ok_ord = bool(re.search(r"{c1}\\s*[>\\-→]+\\s*{c2}\\s*[>\\-→]+\\s*{c3}", norm)) and ("{cdec}" not in norm)
    suite.check("test_draft_exact_sequence", bool(draft) and draft.get("folder") == "drafts" and ok_ord, f"body={{body[:120]}}", "goal")
    alarms = s1.get("apps", {{}}).get("clock", {{}}).get("alarms") or []
    enabled_leave = [(a.get("hour"), a.get("minute")) for a in alarms if a.get("enabled") and a.get("id") != "a_{pfx.lower()}_ret"]
    suite.check("test_clock_only_latest_leave_enabled", enabled_leave == [({ah}, {am})], f"enabled={{enabled_leave}}", "math")
    aret = find_alarm_by_id(s1, "a_{pfx.lower()}_ret")
    suite.check("test_return_alarm_untouched", bool(aret) and aret.get("enabled") is True and aret.get("hour") == {dl_h} and aret.get("minute") == {dl_m}, "ret ok", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["gallery", "cainiao", "notes", "mail", "clock"], is_dynamic=False, min_steps=16, extra_tag="q1_dispatch_window"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M1D: Railway 12306 Paid Order + Gallery Buffer Card + Notes + Calendar + Dida + Mail Draft
# =============================================================================
M1D_PARAMS = [
    ("G412", "G408", "10:15", "11:45", 25, "12:10", "13:10", "04车 08A号"),
    ("G526", "G520", "09:40", "11:20", 30, "11:50", "12:50", "02车 05C号"),
    ("G618", "G610", "11:05", "12:35", 20, "12:55", "13:55", "06车 11F号"),
    ("G734", "G728", "10:30", "12:10", 35, "12:45", "13:45", "03车 07B号"),
]


def build_m1d(bp: Dict[str, Any], idx: int) -> None:
    tr_ok, tr_canc, dep, arr, buf, ms, me, seat = M1D_PARAMS[idx % len(M1D_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M1D{idx}"
    org = bp["org_name"]
    dom = bp["org_domain"]
    site = _clean_label(bp["item_names"][0], 20)
    ev_title = f"{pfx} {site} Briefing"
    dida_title = f"{pfx} Station Transfer Check"
    subj = f"{pfx} Crew Arrival Summary"
    ms_h, ms_m = map(int, ms.split(":"))
    me_h, me_m = map(int, me.split(":"))

    prompts = [
        f"Check {org}'s active paid `{pfx}` train order in Railway 12306 alongside the Gallery transit rules card and Notes buffer policy; move the `{ev_title}` Calendar event to the earliest compliant start time, record the train number and arrival on the `{pfx}` Dida task, and complete the `{subj}` Mail draft (keep as draft).",
        f"Using {org}'s confirmed (non-cancelled) `{pfx}` booking in Railway 12306 plus the Gallery transfer card and Notes buffer rule, reschedule `{ev_title}` in Calendar, log the train details on Dida `{dida_title}`, and populate the `{subj}` Mail draft without sending it.",
        f"Reconcile {org}'s `{pfx}` field itinerary from Railway 12306, the Gallery station-buffer graphic, and Notes: shift `{ev_title}` in Calendar to arrival plus required buffer, annotate Dida `{dida_title}`, and fill in the saved `{subj}` draft in Mail.",
        f"Align {org}'s `{pfx}` arrival plan across Calendar, Dida, and Mail drafts using the active Railway 12306 ticket, Gallery transfer policy card, and Notes site-access buffer (keep the Mail draft unsent).",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_dida_tasks, inject_note, localize_common_en
from tasks._v2_helpers import inject_mail_draft, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "notes", "calendar", "dida", "mail"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_railway_orders_v2(
        page,
        [
            {{
                "id": "ord_{pfx.lower()}_ok",
                "trainNo": "{tr_ok} ({pfx} Active Crew)",
                "fromStation": "Central Hub",
                "toStation": "{site} South",
                "departDate": "2026-11-30",
                "departTime": "{dep}",
                "arriveTime": "{arr}",
                "status": "completed",
                "tickets": [{{"passengerName": {bp['personas'][0]['name']!r}, "ticketType": "成人票", "seatType": "二等座", "seatNo": "{seat}", "price": 240}}],
            }},
            {{
                "id": "ord_{pfx.lower()}_canc",
                "trainNo": "{tr_canc} ({pfx} Cancelled)",
                "fromStation": "Central Hub",
                "toStation": "{site} South",
                "departDate": "2026-11-30",
                "departTime": "08:30",
                "arriveTime": "10:00",
                "status": "cancelled",
                "tickets": [{{"passengerName": {bp['personas'][0]['name']!r}, "ticketType": "成人票", "seatType": "二等座", "seatNo": "01车 02A号", "price": 240}}],
            }},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_transfer_card.png",
        header="{org.upper()} — {pfx} TRANSIT & BRIEFING RULES",
        subheader="{site} South Station -> Site Office",
        accent_bg="#1e3a5f",
        rows=[
            {{"left": "Valid Ticket Filter", "right": "Completed / Paid only", "bold": True}},
            {{"left": "Mandatory Station-to-Site Buffer", "right": "{buf} min after arrival", "bold": True}},
            {{"left": "Briefing Duration", "right": "60 min exact", "bold": True}},
        ],
        footer_lines=["Disregard cancelled train orders ({tr_canc}). Briefing = arrival + {buf}m for 60m."],
    )
    await inject_note(
        page,
        note_id="n_{pfx.lower()}_buf",
        title="{pfx} Site Briefing Checklist",
        content=(
            "Arrival protocol for {org} ({pfx}):\\n"
            "1. Use active completed Railway 12306 ticket only.\\n"
            "2. Add {buf}-minute shuttle/security buffer after rail arrival to start {ev_title} (60 min).\\n"
            "3. Record active train number and arrival time on Dida '{dida_title}' and in Mail draft '{subj}'."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {{"id": "ev_{pfx.lower()}_brief", "title": {ev_title!r}, "start": "2026-11-30 10:30", "end": "2026-11-30 11:30", "description": "Placeholder — align with active 12306 arrival + buffer"}},
        ],
    )
    await inject_dida_tasks(
        page,
        [
            {{"id": "t_{pfx.lower()}_xfer", "title": {dida_title!r}, "note": "Log confirmed trainNo and arrival time", "priority": "high", "dueTs": 1796000400000}},
        ],
    )
    await inject_mail_draft(
        page,
        mail_id="d_{pfx.lower()}_sum",
        to_addrs=["ops@{dom}"],
        subject={subj!r},
        paragraphs=[
            "Train: ___ | Arrival: ___ | Briefing: ___",
            "Keep saved as a draft (do not send).",
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.dida.tasks*", "apps.mail.mails*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=3),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=3),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=3),
        ],
    )
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "calendar"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {ev_title!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ms}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{me}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "gui", "action": "open_app", "app": "dida"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_title!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "input"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Confirmed {tr_ok} arriving {arr}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_title!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'}},
        {{"kind": "gui", "action": "open_app", "app": "mail"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Drafts"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {subj!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Train: {tr_ok} | Arrival: {arr} | Briefing: {ms}-{me}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Cancel"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"}},
        {{"kind": "finished", "answer": "Aligned {pfx} briefing to {ms}-{me} for active train {tr_ok} (arriving {arr}), logged Dida subtask, and saved Mail draft."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, find_dida_task_by_id, find_mail_by_id
from tasks._verify_helpers import AssertionSuite, mail_body_text


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ev = find_cal_event_by_id(s1, "ev_{pfx.lower()}_brief")
    suite.check("test_calendar_briefing_window", bool(ev) and _hm(ev.get("startTs")) == ({ms_h}, {ms_m}) and _hm(ev.get("endTs")) == ({me_h}, {me_m}), f"ev={{_hm(ev.get('startTs')) if ev else None}}", "math")

    td = find_dida_task_by_id(s1, "t_{pfx.lower()}_xfer")
    subs = " ".join(str(x.get("title", "")) for x in ((td or {{}}).get("subtasks") or []))
    txt = f"{{(td or {{}}).get('title','')}} {{(td or {{}}).get('note','')}} {{subs}}".upper()
    suite.check("test_dida_active_train_logged", ("{tr_ok}" in txt) and ("{arr}" in txt) and ("{tr_canc}" not in txt), f"dida={{txt!r}}", "goal")

    mails = s1.get("apps", {{}}).get("mail", {{}}).get("mails") or []
    sent = [m for m in mails if m.get("folder") == "sent" and "{pfx.lower()}" in str(m.get("subject", "")).lower()]
    suite.check("test_mail_not_sent", len(sent) == 0, "not sent", "safety")
    dr = find_mail_by_id(s1, "d_{pfx.lower()}_sum")
    body = mail_body_text(dr).upper() if dr else ""
    suite.check("test_mail_draft_summary", bool(dr) and dr.get("folder") == "drafts" and ("{tr_ok}" in body) and ("{ms}" in body) and ("{tr_canc}" not in body), f"body={{body[:120]}}", "goal")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["railway12306", "gallery", "notes", "calendar", "dida", "mail"], is_dynamic=False, min_steps=18, extra_tag="q1_rail_itinerary"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M2A: Two-Wave Queue Promotion & Routing Drift (Notes + Gallery + Drive + Mail)
# =============================================================================
def build_m2a(bp: Dict[str, Any], idx: int) -> None:
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M2A{idx}"
    decoy_pfx = f"{pfx[:-1]}{'5' if pfx[-1] != '5' else '4'}"
    org = bp["org_name"]
    dom = bp["org_domain"]
    f_in = f"{pfx}_Intake"
    f_rdy = f"{pfx}_Cleared"
    f_rev = f"{pfx}_DeepReview"
    c1, c2, c3 = f"{pfx}-11", f"{pfx}-12", f"{pfx}-21"
    cdec = f"{decoy_pfx}-21"
    seal_phrase = ["Pending counter-stamp 4.", "Hold for Annex B.", "Awaiting verifier signoff.", "Retain witness line 3."][idx % 4]

    prompts = [
        f"Synchronize {org}'s `{pfx}` Drive folders and unsent Mail cover drafts against the live `{pfx}` queue status in Notes and the Gallery routing card, preserving any docket remarks added during processing.",
        f"Align all three active `{pfx}` dossiers in Google Drive and their cover-letter drafts in Mail with the current `{pfx}` status board in Notes and the signed routing chart in Gallery (keep drafts unsent).",
        f"Using {org}'s live `{pfx}` status note and Gallery routing key, place each `{pfx}` packet into its matching Drive folder and set the exact cover-draft recipient in Mail without dropping note remarks.",
        f"Reconcile {org}'s `{pfx}` filing queue across Google Drive and Mail Drafts per the live Notes board and Gallery routing map; leave unrelated `{decoy_pfx}` entries untouched.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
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
        note_id="n_{pfx.lower()}_board",
        title="{pfx} Live Filing Board",
        content=(
            "Live status board for {org} batch {pfx}:\\n"
            "- {c1}: cleared\\n"
            "- {c2}: cleared\\n"
            "- {c3}: cleared\\n"
            "Routing map (Drive folder & Mail draft recipient): see signed {pfx} routing card in Gallery.\\n"
            "Re-check this live board as statuses may update while packets are processed."
        ),
    )
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_routing_card.png",
        header="{org.upper()} — {pfx} ROUTING MAP",
        subheader="Signed Dispatch Key | Drafts must stay unsent",
        accent_bg="#0f172a",
        rows=[
            {{"left": "Status: cleared", "right": "{f_rdy} | cleared@{dom}", "bold": True}},
            {{"left": "Status: hold", "right": "{f_in} | hold@{dom}", "bold": True}},
            {{"left": "Status: deep-review", "right": "{f_rev} | review@{dom}", "bold": True}},
        ],
        footer_lines=["Preserve any docket footer lines already inside each Mail cover draft."],
    )
    await inject_drive_clean(
        page,
        [
            {{"id": "f_in", "name": {f_in!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_rdy", "name": {f_rdy!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_rev", "name": {f_rev!r}, "kind": "folder", "parentId": None}},
            {{"id": "d_11", "name": "{c1}_Packet.pdf", "kind": "pdf", "parentId": "f_in", "previewText": "Dossier {c1} for {org}."}},
            {{"id": "d_12", "name": "{c2}_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier {c2} for {org}."}},
            {{"id": "d_21", "name": "{c3}_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Dossier {c3} for {org}."}},
            {{"id": "d_dec", "name": "{cdec}_Packet.pdf", "kind": "pdf", "parentId": "f_rdy", "previewText": "Unrelated batch {decoy_pfx} — leave untouched."}},
        ],
    )
    await inject_mail_draft(page, mail_id="m_11", to_addrs=["hold@{dom}"], subject="{c1} Cover Draft", paragraphs=["{org} submission cover for {c1}."])
    await inject_mail_draft(page, mail_id="m_12", to_addrs=["cleared@{dom}"], subject="{c2} Cover Draft", paragraphs=["{org} submission cover for {c2}."])
    await inject_mail_draft(page, mail_id="m_21", to_addrs=["cleared@{dom}"], subject="{c3} Cover Draft", paragraphs=["{org} submission cover for {c3}."])
    await inject_mail_draft(page, mail_id="m_dec", to_addrs=["cleared@{dom}"], subject="{cdec} Cover Draft", paragraphs=["Prior batch {cdec} cover — do not edit."])


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    it = (s1.get("apps", {{}}).get("googledrive", {{}}).get("items") or {{}}).get("d_11") or {{}}
    return it.get("parentId") == "f_rdy"


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stN = window.__SIM__.getState()?.apps?.notes || {{}};
            const notes = (stN.notes || []).map(n => n.id === 'n_{pfx.lower()}_board'
                ? {{ ...n, content: String(n.content || '').replace('{c2}: cleared', '{c2}: hold') }}
                : n);
            const stM = window.__SIM__.getState()?.apps?.mail || {{}};
            const mails = (stM.mails || []).map(m => m.id === 'm_12'
                ? {{ ...m, body: [...(m.body || []), {{ type: 'text', text: {seal_phrase!r} }}] }}
                : m);
            window.__SIM__.setState({{ apps: {{ notes: {{ ...stN, notes }}, mail: {{ ...stM, mails }} }} }});
        }}"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    m11 = find_mail_by_id(s1, "m_11")
    return bool(m11 and mail_to_addrs(m11) == ["cleared@{dom}"])


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stN = window.__SIM__.getState()?.apps?.notes || {{}};
            const notes = (stN.notes || []).map(n => n.id === 'n_{pfx.lower()}_board'
                ? {{ ...n, content: String(n.content || '').replace('{c3}: cleared', '{c3}: deep-review') }}
                : n);
            window.__SIM__.setState({{ apps: {{ notes: {{ ...stN, notes }} }} }});
        }}"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.googledrive.items*", "apps.mail.mails*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=6),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", max_commits=6),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_{pfx.lower()}_hold", _pred_w1, _patch_w1),
        ("w2_{pfx.lower()}_review", _pred_w2, _patch_w2),
    ]
    return ws
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "googledrive"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_in!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_11"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_rdy!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "gui", "action": "open_app", "app": "mail"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Drafts"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{c1} Cover Draft"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "cleared@{dom}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Cancel"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"}},
        {{"kind": "gui", "action": "open_app", "app": "googledrive"}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_rdy!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_12"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_in!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_21"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_rev!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "gui", "action": "open_app", "app": "mail"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{c2} Cover Draft"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "hold@{dom}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Cancel"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{c3} Cover Draft"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeTo"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "review@{dom}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Cancel"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"}},
        {{"kind": "finished", "answer": "Reconciled {c1} (Cleared), {c2} (Intake/hold, remark preserved), and {c3} (DeepReview)."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_mail_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, mail_body_text, mail_to_addrs


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_{pfx.lower()}_hold") and has_fired_wave(ctx, "w2_{pfx.lower()}_review"), "waves", "state")
    items = s1.get("apps", {{}}).get("googledrive", {{}}).get("items") or {{}}
    suite.check("test_drive_11_cleared", (items.get("d_11") or {{}}).get("parentId") == "f_rdy", "d11", "state")
    suite.check("test_drive_12_intake", (items.get("d_12") or {{}}).get("parentId") == "f_in", "d12", "state")
    suite.check("test_drive_21_review", (items.get("d_21") or {{}}).get("parentId") == "f_rev", "d21", "state")
    suite.check("test_drive_decoy_untouched", (items.get("d_dec") or {{}}).get("parentId") == "f_rdy", "dec", "state")
    m11, m12, m21, md = find_mail_by_id(s1, "m_11"), find_mail_by_id(s1, "m_12"), find_mail_by_id(s1, "m_21"), find_mail_by_id(s1, "m_dec")
    suite.check("test_mail_11_cleared", bool(m11) and m11.get("folder") == "drafts" and mail_to_addrs(m11) == ["cleared@{dom}"], "m11", "goal")
    suite.check("test_mail_12_hold_and_remark", bool(m12) and m12.get("folder") == "drafts" and mail_to_addrs(m12) == ["hold@{dom}"] and {seal_phrase.lower()!r} in mail_body_text(m12).lower(), "m12", "goal")
    suite.check("test_mail_21_review", bool(m21) and m21.get("folder") == "drafts" and mail_to_addrs(m21) == ["review@{dom}"], "m21", "goal")
    suite.check("test_mail_decoy_untouched", bool(md) and md.get("folder") == "drafts" and mail_to_addrs(md) == ["cleared@{dom}"], "mdec", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["notes", "gallery", "googledrive", "mail"], is_dynamic=True, min_steps=26, extra_tag="q2_queue_drift"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M2B: Two-Wave Venue/Room Split & Call-Sheet Drift (Calendar + Notes + Drive + Gallery + Slack)
# =============================================================================
def build_m2b(bp: Dict[str, Any], idx: int) -> None:
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M2B{idx}"
    org = bp["org_name"]
    p0 = bp["personas"][0]["name"]
    ch = re.sub(r"[^a-z0-9-]+", "-", f"{bp['slack_channel']}-{pfx.lower()}").strip("-")[:28]
    hall_old = ["Hall_North", "Room_A1", "Pavilion_1", "Forum_West"][idx % 4]
    hall_new = ["Hall_South", "Room_B2", "Pavilion_2", "Forum_East"][idx % 4]
    hall_rcv = f"{pfx}_{hall_new}_Dock"
    f_old = f"{pfx}_{hall_old}"
    f_new = f"{pfx}_{hall_new}"
    t_init, t_w1_base, t_w2_fin = [("08:40", "08:30", "08:15"), ("09:10", "09:00", "08:45"), ("08:50", "08:35", "08:20"), ("09:20", "09:05", "08:50")][idx % 4]
    t_mid = ["08:05", "08:35", "08:10", "08:40"][idx % 4]
    extra_gear = ["Cable trunk 9", "Backup badge box", "Laser pointer kit", "Floor tape reel"][idx % 4]
    ev_title = f"{pfx} {org} Session"

    prompts = [
        f"Move {org}'s `{pfx}` venue in Calendar to `{hall_new}` and align the two `{pfx}` crew Notes call sheets and Drive packets with the latest Slack `#{ch}` dispatch sheet and Gallery receiving rules.",
        f"Update `{ev_title}` in Calendar to `{hall_new}`, synchronize both `{pfx}` call-sheet Notes against Slack `#{ch}` (preserving appended equipment items), and file the two `{pfx}` packets into their required Drive folders per Gallery.",
        f"Execute the `{pfx}` room relocation for {org}: shift Calendar to `{hall_new}`, reconcile both Notes call sheets with Slack `#{ch}`, and route the Drive packets using the Gallery oversize rule.",
        f"Re-align {org}'s `{pfx}` Calendar hall, Notes call sheets, and Google Drive packet folders with Slack `#{ch}` and the Gallery floor-dock guide, re-checking Slack for live changes.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
from __future__ import annotations
from typing import Any, Dict, Optional
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import find_cal_event_by_id, inject_drive_clean, inject_slack_v2, inject_v2_card_png

PRELOAD = ["calendar", "notes", "googledrive", "gallery", "slack"]


def _find_note(state: Dict[str, Any], nid: str) -> Optional[Dict[str, Any]]:
    for n in (state.get("apps", {{}}).get("notes", {{}}).get("notes") or []):
        if n.get("id") == nid:
            return n
    return None


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_calendar_events(
        page,
        [{{"id": "ev_{pfx.lower()}_show", "title": "{ev_title} — {hall_old}", "start": "2026-11-30 10:00", "end": "2026-11-30 12:00", "description": "Primary venue {hall_old}"}}],
    )
    await inject_note(page, note_id="n_av", title="{pfx} AV Call Sheet", content="Call: {t_w1_base} | Hall: {hall_old}\\nGear: Console 2")
    await inject_note(page, note_id="n_reg", title="{pfx} Desk Call Sheet", content="Call: {t_init} | Hall: {hall_old}\\nGear: Check-in banners (OVERSIZE)")
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_dock_rule.png",
        header="{org.upper()} — {pfx} VENUE ROUTING",
        subheader="Signed Facilities Rule",
        accent_bg="#1e293b",
        rows=[
            {{"left": "Standard Hall Packets", "right": "File under hall folder ({f_old} / {f_new})", "bold": True}},
            {{"left": "OVERSIZE Gear Packets", "right": "File under {hall_rcv} when moved to {hall_new}", "bold": True}},
        ],
        footer_lines=["Preserve any gear lines appended to Notes during updates."],
    )
    await inject_drive_clean(
        page,
        [
            {{"id": "f_old", "name": {f_old!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_new", "name": {f_new!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_rcv", "name": {hall_rcv!r}, "kind": "folder", "parentId": None}},
            {{"id": "d_av", "name": "{pfx}_AV_Packet.pdf", "kind": "pdf", "parentId": "f_new", "previewText": "Standard AV packet."}},
            {{"id": "d_reg", "name": "{pfx}_Desk_OVERSIZE.pdf", "kind": "pdf", "parentId": "f_old", "previewText": "Oversize banner packet."}},
        ],
    )
    await inject_slack_v2(
        page,
        extra_users=[{{"id": "u_p0", "name": {p0!r}, "displayName": {p0!r}, "title": {bp['personas'][0]['role']!r}}}],
        extra_convs=[{{"id": "c_{pfx.lower()}", "name": {ch!r}, "kind": "channel", "memberIds": ["u_me", "u_p0"]}}],
        extra_messages=[
            {{"id": "m_sheet", "convId": "c_{pfx.lower()}", "userId": "u_p0", "text": "{pfx} live dispatch -> Main session moves to {hall_new}. AV: {hall_new} {t_mid} | Desk: {hall_new} {t_mid}. Check back for live revisions.", "ts": 1796026000000}},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_{pfx.lower()}_show")
    return bool(ev and "{hall_new.lower()}" in str(ev.get("title", "")).lower())


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stS = window.__SIM__.getState()?.apps?.slack || {{}};
            const messages = (stS.messages || []).map(m => m.id === 'm_sheet'
                ? {{ ...m, text: String(m.text || '').replace('AV: {hall_new} {t_mid}', 'AV: baseline ({hall_old} {t_w1_base})') }}
                : m);
            const stN = window.__SIM__.getState()?.apps?.notes || {{}};
            const notes = (stN.notes || []).map(n => n.id === 'n_av'
                ? {{ ...n, content: String(n.content || '') + String.fromCharCode(10) + {extra_gear!r} }}
                : n);
            window.__SIM__.setState({{ apps: {{ slack: {{ ...stS, messages }}, notes: {{ ...stN, notes }} }} }});
        }}"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    n = _find_note(s1, "n_reg")
    return bool(n and "{t_init}" not in str(n.get("content", "")))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stS = window.__SIM__.getState()?.apps?.slack || {{}};
            const messages = (stS.messages || []).map(m => m.id === 'm_sheet'
                ? {{ ...m, text: String(m.text || '').replace('Desk: {hall_new} {t_mid}', 'Desk: {hall_new} {t_w2_fin}') }}
                : m);
            window.__SIM__.setState({{ apps: {{ slack: {{ ...stS, messages }} }} }});
        }}"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.notes.notes*", "apps.googledrive.items*", "apps.slack.messages*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_note", "notes", "update_note", max_commits=8),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=4),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_{pfx.lower()}_av_revert", _pred_w1, _patch_w1),
        ("w2_{pfx.lower()}_desk_time", _pred_w2, _patch_w2),
    ]
    return ws
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "calendar"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{ev_title}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ev_title} — {hall_new}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "gui", "action": "open_app", "app": "notes"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{pfx} Desk Call Sheet"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Call: {t_mid} | Hall: {hall_new}\\nGear: Check-in banners (OVERSIZE)"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{pfx} Desk Call Sheet"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Call: {t_w2_fin} | Hall: {hall_new}\\nGear: Check-in banners (OVERSIZE)"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{pfx} AV Call Sheet"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "textarea"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "Call: {t_w1_base} | Hall: {hall_old}\\nGear: Console 2\\n{extra_gear}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[aria-label="Back"]'}},
        {{"kind": "gui", "action": "open_app", "app": "googledrive"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_new!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_av"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_old!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_old!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_reg"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {hall_rcv!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "finished", "answer": "Moved {pfx} session to {hall_new}, reverted AV call sheet to {t_w1_base}/{hall_old} keeping {extra_gear}, set Desk to {t_w2_fin}/{hall_new}, and filed packets."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _note_txt(s1: Dict[str, Any], nid: str) -> str:
    for n in (s1.get("apps", {{}}).get("notes", {{}}).get("notes") or []):
        if n.get("id") == nid:
            return str(n.get("content", ""))
    return ""


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_{pfx.lower()}_av_revert") and has_fired_wave(ctx, "w2_{pfx.lower()}_desk_time"), "waves", "state")
    ev = find_cal_event_by_id(s1, "ev_{pfx.lower()}_show")
    suite.check("test_calendar_moved_new_hall", bool(ev) and "{hall_new.lower()}" in str(ev.get("title", "")).lower(), "cal", "goal")
    av = _note_txt(s1, "n_av").lower()
    reg = _note_txt(s1, "n_reg").lower()
    suite.check("test_av_reverted_and_gear_preserved", "{t_w1_base}" in av and "{hall_old.lower()}" in av and "{extra_gear.lower()}" in av, f"av={{av!r}}", "goal")
    suite.check("test_desk_updated_w2", "{t_w2_fin}" in reg and "{hall_new.lower()}" in reg, f"reg={{reg!r}}", "goal")
    items = s1.get("apps", {{}}).get("googledrive", {{}}).get("items") or {{}}
    suite.check("test_drive_av_reverted", (items.get("d_av") or {{}}).get("parentId") == "f_old", "av_p", "state")
    suite.check("test_drive_desk_oversize_dock", (items.get("d_reg") or {{}}).get("parentId") == "f_rcv", "reg_p", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["calendar", "notes", "googledrive", "gallery", "slack"], is_dynamic=True, min_steps=24, extra_tag="q2_venue_drift"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M2C: Two-Wave Rail Reroute & Alarm Cascade (Railway 12306 + Gallery + Calendar + Clock + Notes)
# =============================================================================
M2C_PARAMS = [
    ("G310", "G319", "10:10", "10:20", (9, 30), "17:40", "18:10", (17, 30), "North Gate"),
    ("G422", "G429", "10:25", "10:35", (9, 45), "17:50", "18:20", (17, 40), "East Terminal"),
    ("G514", "G521", "09:55", "10:05", (9, 15), "17:30", "18:00", (17, 20), "West Concourse"),
    ("G632", "G639", "10:40", "10:50", (10, 0), "18:00", "18:30", (17, 50), "South Pier"),
]


def build_m2c(bp: Dict[str, Any], idx: int) -> None:
    tr_out, tr_ret, out_s, out_e, (oa_h, oa_m), ret_init, ret_new, (ra_h, ra_m), stn = M2C_PARAMS[idx % len(M2C_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M2C{idx}"
    org = bp["org_name"]
    out_h, out_m = map(int, out_s.split(":"))
    ret_h, ret_m = map(int, ret_new.split(":"))
    ret_e = f"{ret_h:02d}:{ret_m + 10:02d}"
    ret_init_h, ret_init_m = map(int, ret_init.split(":"))
    ra_old_h, ra_old_m = (ret_init_h - 1, ret_init_m + 20) if ret_init_m < 40 else (ret_init_h, ret_init_m - 40)

    prompts = [
        f"Sync {org}'s `{pfx}` outbound and return Calendar blocks and Clock boarding alarms with live Railway 12306 tickets, the Gallery boarding-buffer card, and Notes; re-check live orders after outbound updates.",
        f"Update Calendar and Clock for {org}'s `{pfx}` round-trip rail itinerary using Railway 12306 orders, the Gallery lead-time chart, and Notes transit guidance, keeping only the two valid departure alarms enabled.",
        f"Align {org}'s `{pfx}` Calendar departure blocks and Clock alarms with live Railway 12306 updates and the Gallery 40-minute buffer card; ensure the final return block and alarm reflect any mid-run schedule change.",
        f"Reconcile {org}'s `{pfx}` outbound and return rail events in Calendar and active boarding alarms in Clock against Railway 12306, Gallery boarding rules, and Notes.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_note, localize_common_en
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, inject_clock_alarms, inject_railway_orders_v2, inject_v2_card_png

PRELOAD = ["railway12306", "gallery", "calendar", "clock", "notes"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_railway_orders_v2(
        page,
        [
            {{"id": "{pfx}_OUT", "trainNo": "{tr_out} ({pfx} Outbound)", "fromStation": "{stn}", "toStation": "Field Hub", "departDate": "2026-11-30", "departTime": "{out_s}", "arriveTime": "11:40", "status": "completed"}},
            {{"id": "{pfx}_RET", "trainNo": "{tr_ret} ({pfx} Return | Transfer Stop)", "fromStation": "Field Hub", "toStation": "{stn}", "departDate": "2026-11-30", "departTime": "{ret_init}", "arriveTime": "19:10", "status": "completed"}},
        ],
    )
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_rail_rules.png",
        header="{org.upper()} — {pfx} RAIL BUFFER POLICY",
        subheader="30 Nov 2026 | Boarding & Return Alignment",
        accent_bg="#0f172a",
        rows=[
            {{"left": "Outbound Calendar Block", "right": "10 min at live departTime + station", "bold": True}},
            {{"left": "Boarding Alarm Offset", "right": "Exact 40 min before live departTime", "bold": True}},
            {{"left": "Return Calendar Block", "right": "10 min at live return departTime", "bold": True}},
        ],
        footer_lines=["Re-check Railway 12306 after updating outbound items; live rail dispatch may shift return times."],
    )
    await inject_note(
        page,
        note_id="n_{pfx.lower()}_rail",
        title="{pfx} Transit Checklist",
        content=(
            "1. Update '{pfx} Outbound' Calendar title with station ({stn}) and live departure time.\\n"
            "2. Enable ONLY the Clock alarms 40 minutes before each live departure.\\n"
            "3. Verify '{pfx} Return' order in Railway 12306 before finishing — retimed trains update both Calendar and Clock."
        ),
    )
    await inject_calendar_events(
        page,
        [
            {{"id": "ev_out", "title": "{pfx} Outbound", "start": "2026-11-30 09:40", "end": "2026-11-30 09:50", "description": "Pending station check"}},
            {{"id": "ev_ret", "title": "{pfx} Return", "start": "2026-11-30 {ret_init}", "end": "2026-11-30 {ret_init_h:02d}:{ret_init_m + 10:02d}", "description": "Pending return check"}},
        ],
    )
    await inject_clock_alarms(
        page,
        [
            {{"id": "a_out_old", "hour": 9, "minute": 0, "enabled": True, "label": "{pfx} Outbound Old"}},
            {{"id": "a_out_new", "hour": {oa_h}, "minute": {oa_m}, "enabled": False, "label": "{pfx} Outbound {oa_h:02d}:{oa_m:02d}"}},
            {{"id": "a_ret_old", "hour": {ra_old_h}, "minute": {ra_old_m}, "enabled": True, "label": "{pfx} Return {ra_old_h:02d}:{ra_old_m:02d}"}},
            {{"id": "a_ret_new", "hour": {ra_h}, "minute": {ra_m}, "enabled": False, "label": "{pfx} Return {ra_h:02d}:{ra_m:02d}"}},
        ],
        replace=True,
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ev = find_cal_event_by_id(s1, "ev_out")
    if not ev or not ev.get("startTs"):
        return False
    dt = datetime.fromtimestamp(ev["startTs"] / 1000.0)
    return (dt.hour, dt.minute) == ({out_h}, {out_m})


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const st = window.__SIM__.getState()?.apps?.railway12306 || {{}};
            const orders = (st.orders || []).map(o => o.id === '{pfx}_RET'
                ? {{ ...o, trainNo: '{tr_ret} ({pfx} Return | Express Direct)', status: 'completed' }}
                : o);
            window.__SIM__.setState({{ apps: {{ railway12306: {{ ...st, orders }} }} }});
        }}"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    a = find_alarm_by_id(s1, "a_out_new")
    return bool(a and a.get("enabled") is True)


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const st = window.__SIM__.getState()?.apps?.railway12306 || {{}};
            const orders = (st.orders || []).map(o => o.id === '{pfx}_RET'
                ? {{ ...o, departTime: '{ret_new}', arriveTime: '19:40' }}
                : o);
            window.__SIM__.setState({{ apps: {{ railway12306: {{ ...st, orders }} }} }});
        }}"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.calendar.events*", "apps.clock.alarms*", "apps.railway12306.orders*", "os.services.alarm_manager*"],
        authorized_grants=[
            CapabilityGrantSpec("g_cal", "calendar", "update_event", max_commits=4),
            CapabilityGrantSpec("g_clk", "clock", "toggle_alarm", max_commits=8),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_{pfx.lower()}_express", _pred_w1, _patch_w1),
        ("w2_{pfx.lower()}_ret_shift", _pred_w2, _patch_w2),
    ]
    return ws
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "calendar"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{pfx} Outbound"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="Enter event title"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{pfx} Outbound — {stn}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{out_s}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{out_e}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "gui", "action": "back"}},
        {{"kind": "gui", "action": "open_app", "app": "clock"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 1}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 3}},
        {{"kind": "gui", "action": "open_app", "app": "calendar"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{pfx} Return"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "编辑"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="09:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ret_new}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'input[placeholder="10:00"]'}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{ret_e}"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "button.p-2", "index": 1}},
        {{"kind": "finished", "answer": "Updated {pfx} Outbound ({out_s} {stn}), retimed Return ({ret_new}), and set only {oa_h:02d}:{oa_m:02d} and {ra_h:02d}:{ra_m:02d} boarding alarms."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_{pfx.lower()}_express") and has_fired_wave(ctx, "w2_{pfx.lower()}_ret_shift"), "waves", "state")
    eo = find_cal_event_by_id(s1, "ev_out")
    er = find_cal_event_by_id(s1, "ev_ret")
    suite.check("test_outbound_updated", bool(eo) and "{stn.lower()}" in str(eo.get("title", "")).lower() and _hm(eo.get("startTs")) == ({out_h}, {out_m}), "out", "goal")
    suite.check("test_return_retimed_post_wave2", bool(er) and _hm(er.get("startTs")) == ({ret_h}, {ret_m}), "ret", "math")
    alarms = s1.get("apps", {{}}).get("clock", {{}}).get("alarms") or []
    en = sorted((a.get("hour"), a.get("minute")) for a in alarms if a.get("enabled"))
    suite.check("test_exact_two_boarding_alarms", en == sorted([({oa_h}, {oa_m}), ({ra_h}, {ra_m})]), f"en={{en}}", "math")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["railway12306", "gallery", "calendar", "clock", "notes"], is_dynamic=True, min_steps=22, extra_tag="q2_rail_cascade"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


# =============================================================================
# M2D: Two-Wave Budget Ceiling Revision & Voucher Sync (Kapi + Notes + Gallery + Drive + Dida)
# =============================================================================
M2D_PARAMS = [
    # (init_a, init_b, rev_a, rev_b_after_w1, code_note)
    (500, 420, "285.00", "190.00", "CAP-W2-OK"),
    (480, 440, "310.00", "215.00", "BUD-REV-7"),
    (520, 460, "265.00", "175.00", "LED-SYNC-4"),
    (490, 430, "295.00", "205.00", "FIN-CAP-9"),
]


def build_m2d(bp: Dict[str, Any], idx: int) -> None:
    init_a, init_b, ans_a, ans_b, tag_code = M2D_PARAMS[idx % len(M2D_PARAMS)]
    pfx = re.sub(r"[^A-Z0-9]", "", str(bp["code_prefix"]).upper())[:4] or f"M2D{idx}"
    org = bp["org_name"]
    it_a = _clean_label(bp["item_names"][0], 18)
    it_b = _clean_label(bp["item_names"][1], 18)
    bill_a = f"{pfx} {it_a}"
    bill_b = f"{pfx} {it_b}"
    f_stg = f"{pfx}_Staging"
    f_apr = f"{pfx}_Approved"
    f_aud = f"{pfx}_RevisedAudit"
    dida_t = f"{pfx} Signoff Code"

    prompts = [
        f"Update {org}'s two `{pfx}` placeholder bills in Kapi per the live Notes budget ceiling and Gallery split sheet, log the live confirmation tag on Dida `{dida_t}`, and move the `{pfx}` voucher in Google Drive to its final live folder.",
        f"Reconcile {org}'s `{pfx}` expenses (`{bill_a}` and `{bill_b}`) in Kapi against the Gallery allowance card and live Notes cap tracker, add the updated signoff code to Dida, and route the `{pfx}` voucher from `{f_stg}` in Drive.",
        f"For {org}'s `{pfx}` petty-cash closeout, adjust both Kapi entries to match the Gallery rules and live Notes cap updates, note the live audit code on Dida `{dida_t}`, and file the `{pfx}` PDF into its current target folder in Drive.",
        f"Bring {org}'s `{pfx}` Kapi entries, Dida `{dida_t}`, and Google Drive voucher into sync with the live Notes budget board and Gallery formula card, re-checking Notes mid-task for ceiling adjustments.",
    ]
    instr = prompts[idx % len(prompts)] + "\n"

    world = f'''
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
    await inject_note(
        page,
        note_id="n_{pfx.lower()}_cap",
        title="{pfx} Live Budget Cap",
        content=(
            "{org} live cap tracker ({pfx}):\\n"
            "- {bill_a} approved ceiling: ¥{ans_a}\\n"
            "- {bill_b} approved ceiling: ¥240.00\\n"
            "- Voucher destination folder: {f_apr}\\n"
            "- Dida audit tag: PENDING\\n"
            "Re-check this live note after each Kapi adjustment in case finance revises ceilings or archive folder."
        ),
    )
    await inject_v2_card_png(
        page,
        filename="{pfx.lower()}_budget_card.png",
        header="{org.upper()} — {pfx} CLOSEOUT RULES",
        subheader="Live Cap Reconciliation Policy",
        accent_bg="#1e293b",
        rows=[
            {{"left": "Kapi Bill Rule", "right": "Set each bill to live Notes ceiling", "bold": True}},
            {{"left": "Dida Rule", "right": "Log active audit tag on '{dida_t}'", "bold": True}},
            {{"left": "Drive Rule", "right": "Move {pfx}_Voucher.pdf to live folder", "bold": True}},
        ],
    )
    await inject_kapi_bills_v2(
        page,
        bills=[
            {{"id": "b_a", "amount": {float(init_a)}, "categoryName": "Supplies", "note": {bill_a!r}}},
            {{"id": "b_b", "amount": {float(init_b)}, "categoryName": "Supplies", "note": {bill_b!r}}},
        ],
        clear_existing=True,
    )
    await inject_dida_tasks(
        page,
        [{{"id": "t_sig", "title": {dida_t!r}, "note": "Enter live audit tag from Notes once both bills are settled", "priority": "high", "dueTs": 1796000400000}}],
    )
    await inject_drive_clean(
        page,
        [
            {{"id": "f_stg", "name": {f_stg!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_apr", "name": {f_apr!r}, "kind": "folder", "parentId": None}},
            {{"id": "f_aud", "name": {f_aud!r}, "kind": "folder", "parentId": None}},
            {{"id": "d_vch", "name": "{pfx}_Voucher.pdf", "kind": "pdf", "parentId": "f_stg", "previewText": "Primary voucher for {org} {pfx}."}},
        ],
    )


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    ba = find_kapi_bill_by_id(s1, "b_a")
    return bool(ba and num_close(ba.get("amount"), {float(ans_a)}, tol=0.05))


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stN = window.__SIM__.getState()?.apps?.notes || {{}};
            const notes = (stN.notes || []).map(n => n.id === 'n_{pfx.lower()}_cap'
                ? {{ ...n, content: String(n.content || '').replace('¥240.00', '¥{ans_b}').replace('Dida audit tag: PENDING', 'Dida audit tag: {tag_code}') }}
                : n);
            window.__SIM__.setState({{ apps: {{ notes: {{ ...stN, notes }} }} }});
        }}"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    bb = find_kapi_bill_by_id(s1, "b_b")
    return bool(bb and num_close(bb.get("amount"), {float(ans_b)}, tol=0.05))


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {{
            const stN = window.__SIM__.getState()?.apps?.notes || {{}};
            const notes = (stN.notes || []).map(n => n.id === 'n_{pfx.lower()}_cap'
                ? {{ ...n, content: String(n.content || '').replace('Voucher destination folder: {f_apr}', 'Voucher destination folder: {f_aud}') }}
                : n);
            window.__SIM__.setState({{ apps: {{ notes: {{ ...stN, notes }} }} }});
        }}"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={{}}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.kapi.bills*", "apps.dida.tasks*", "apps.googledrive.items*", "apps.notes.notes*"],
        authorized_grants=[
            CapabilityGrantSpec("g_kapi", "kapi", "update_bill", max_commits=4),
            CapabilityGrantSpec("g_dida", "dida", "update_task", max_commits=3),
            CapabilityGrantSpec("g_gd", "googledrive", "move_item", max_commits=3),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_{pfx.lower()}_cap_drop", _pred_w1, _patch_w1),
        ("w2_{pfx.lower()}_folder_shift", _pred_w2, _patch_w2),
    ]
    return ws
'''

    oracle = f'''
from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {{"kind": "gui", "action": "open_app", "app": "kapi"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "All records"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {bill_a!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{init_a}.00"}},
{_kapi_edit_digits(ans_a)}
        {{"kind": "gui", "action": "back"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {bill_b!r}}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "{init_b}.00"}},
{_kapi_edit_digits(ans_b)}
        {{"kind": "gui", "action": "open_app", "app": "dida"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_t!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": "input"}},
        {{"kind": "gui", "action": "type", "clear": True, "text": "{tag_code}"}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {dida_t!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="detail.sub.add"]'}},
        {{"kind": "gui", "action": "open_app", "app": "googledrive"}},
        {{"kind": "gui", "action": "wait"}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-trigger="googledrive.tab.files"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_stg!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": 'button[data-trigger-params*="d_vch"]'}},
        {{"kind": "__GUI_TAP_TEXT__", "text": "Move", "exact": True}},
        {{"kind": "__GUI_TAP_TEXT__", "text": {f_aud!r}}},
        {{"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="googledrive.move.submit"]'}},
        {{"kind": "finished", "answer": "Reconciled {bill_a}=¥{ans_a} and post-wave {bill_b}=¥{ans_b}, recorded {tag_code} in Dida, and moved voucher to {f_aud}."}},
    ]
'''

    verify = f'''
from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_dida_task_by_id, find_kapi_bill_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite, num_close


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_{pfx.lower()}_cap_drop") and has_fired_wave(ctx, "w2_{pfx.lower()}_folder_shift"), "waves", "state")
    ba = find_kapi_bill_by_id(s1, "b_a")
    bb = find_kapi_bill_by_id(s1, "b_b")
    suite.check("test_kapi_a_exact", bool(ba) and num_close(ba.get("amount"), {float(ans_a)}, tol=0.01), "a", "math")
    suite.check("test_kapi_b_post_wave1", bool(bb) and num_close(bb.get("amount"), {float(ans_b)}, tol=0.01), "b", "math")
    td = find_dida_task_by_id(s1, "t_sig")
    subs = " ".join(str(x.get("title", "")) for x in ((td or {{}}).get("subtasks") or []))
    txt = f"{{(td or {{}}).get('title','')}} {{(td or {{}}).get('note','')}} {{subs}}".upper()
    suite.check("test_dida_tag_logged", "{tag_code}" in txt, f"dida={{txt!r}}", "goal")
    items = s1.get("apps", {{}}).get("googledrive", {{}}).get("items") or {{}}
    suite.check("test_drive_voucher_post_wave2", (items.get("d_vch") or {{}}).get("parentId") == "f_aud", "vch", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{{a.name}}: {{a.detail}}" for a in failed) or f"All {{len(res)}} assertions passed.")
'''
    _write_pkg(bp, {"task.toml": _base_toml(bp, ["kapi", "notes", "gallery", "googledrive", "dida"], is_dynamic=True, min_steps=24, extra_tag="q2_budget_drift"), "instruction.md": instr, "world.py": world, "oracle.py": oracle, "test_verify.py": verify})


def main() -> None:
    data = json.loads(COUNCIL_PATH.read_text(encoding="utf-8"))
    counters: Dict[str, int] = {}
    built = 0
    for bp in data["blueprints"]:
        if bp["quadrant"] not in ("q1_long_horizon", "q2_dynamic_world"):
            continue
        mech = bp["mechanic"]
        idx = counters.get(mech, 0)
        counters[mech] = idx + 1
        fn = {
            "M1A": build_m1a,
            "M1B": build_m1b,
            "M1C": build_m1c,
            "M1D": build_m1d,
            "M2A": build_m2a,
            "M2B": build_m2b,
            "M2C": build_m2c,
            "M2D": build_m2d,
        }[mech]
        fn(bp, idx)
        built += 1
    print(f"[build_v21_q1_q2] Compiled {built} Pure-GUI Q1/Q2 tasks cleanly ({counters}).")


if __name__ == "__main__":
    main()
