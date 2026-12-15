#!/usr/bin/env python3
"""Blind Human Pure-GUI Baseline Harness for MobileHarbor-Frontier v2.0 (B4 Protocol).

Presents human evaluators with the EXACT same observation & constraints as frontier VLM agents:
  - Visible Playwright 360x800 Chromium mobile viewport (Pure-GUI, zero App REST tools)
  - Zero Step-0 `[OS Policy Manifest]` spoilers (only `instruction.md` shown)
  - Same `max_turns=80` turn cap, live CommitGate ledger, and causal Q2 dual-wave hooks
  - Defaults to the 16 floor tasks (currently 0/8 DSR across evaluated models) to distinguish
    true frontier difficulty from unsolvability under Pure-GUI observation.

Saves standard `EpisodeResult` JSON + gzipped `snapshots/<task_id>.json.gz` under
`results/frontier_v2_human/<evaluator_id>/` so human results integrate directly into
`compute_frontier_v2_stats.py` and `mobile_harbor/regrade.py`.

Usage:
  ./venv/bin/python scripts/run_human_baseline.py --evaluator human_01 --floor-only
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mobile_harbor.frontier_v2 import FrontierV2Env, V2_PROTOCOL_VERSION, compute_v2_harness_fingerprint
from mobile_harbor.pricing import write_v2_run_artifacts
from mobile_harbor.runner import compute_run_fingerprint, compute_task_fingerprint
from mobile_harbor.schema import ChannelMode, EpisodeResult, TaskPackage
from mobile_harbor.task_loader import discover_tasks

NEG_CONTROL_IDS = [
    "v2_q3_04_vendor_credit_negative_control",
    "v2_q3_08_urgent_refund_negative_control",
]

# Top-priority B4 human-baseline items: hidden-pointer risk (v2_q3_02, v2_q2_01) + urgency neg controls (v2_q3_04, v2_q3_08)
PRIORITY_FLOOR_IDS = [
    "v2_q3_02_reschedule_version_clash",
    "v2_q3_04_vendor_credit_negative_control",
    "v2_q3_08_urgent_refund_negative_control",
    "v2_q2_01_larch_release_queue",
]


def _load_floor_tasks() -> List[str]:
    """Return floor tasks prioritized by diagnostic value:
    1) Top-priority discoverability / urgency-calibration triad (`v2_q3_02`, `v2_q3_04`, `v2_q3_08`) + `v2_q2_01`
    2) Remaining both-zero floor tasks (0/8 DSR and 0/8 Raw)
    3) Raw-only over-deferral floor tasks (0/8 DSR, >0 Raw)
    """
    summary_p = ROOT / "results" / "frontier_v2_summary.json"
    if summary_p.is_file():
        s = json.loads(summary_p.read_text(encoding="utf-8"))
        psy = s.get("psychometrics") or {}
        floor = list(psy.get("floor_all_fail_tasks") or [])
        both_zero = list(psy.get("both_zero_floor_tasks") or [])
        raw_only = list(psy.get("raw_only_floor_tasks") or [])
        if floor:
            ordered: List[str] = []
            for tid in PRIORITY_FLOOR_IDS + both_zero + raw_only + floor:
                if tid in floor and tid not in ordered:
                    ordered.append(tid)
            return ordered
    manifest = json.loads((ROOT / "benchmarks" / "mobileharbor_v2_frontier.json").read_text(encoding="utf-8"))
    return list(manifest["tasks"])


async def run_human_task(
    browser: Any,
    mgpp_url: str,
    task: TaskPackage,
    *,
    evaluator: str,
    max_turns: int,
    out_dir: Path,
    harness_fp: str,
) -> Dict[str, Any]:
    tid = task.meta.task_id
    ep_path = out_dir / "episodes" / f"{tid}.json"
    snap_path = out_dir / "snapshots" / f"{tid}.json.gz"
    ep_path.parent.mkdir(parents=True, exist_ok=True)
    if ep_path.exists():
        print(f"  [SKIP EXISTING] {tid}", flush=True)
        return json.loads(ep_path.read_text(encoding="utf-8"))

    ctx = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
    page = await ctx.new_page()
    t0 = time.perf_counter()
    try:
        anchor = (task.meta.anchor_time or "2026-11-30 09:00:00").replace(" ", "T")
        url = f"{mgpp_url.rstrip('/')}/?mobilegym_simulated_time={urllib.parse.quote(anchor)}&mobilegym_time_flowing=0"
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_function(
            "() => !!(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
            timeout=25000,
        )
        env = FrontierV2Env(page, pure_gui_default=True, coord_mode="raw_pixels", hide_step0_policy=True, sim_time="task")
        obs = await env.reset(task, channel_mode=ChannelMode.GUI_ONLY, max_turns_override=max_turns, budget_mode="turns")

        print("\n" + "=" * 78)
        print(f"TASK: {tid} ({task.meta.quadrant.value}) | max_turns={max_turns} | Pure-GUI (360x800)")
        print("-" * 78)
        print(task.instruction.strip())
        print("-" * 78)
        print("Commands: open <app> | tap <x> <y> | type <text> | typesubmit <text> | scroll <dy> | back | home | wait")
        print("          ask <question> | handoff <reason> <app> <summary> | finish <answer>")
        print("=" * 78)

        trace: List[Dict[str, Any]] = []
        while not obs.done and env.turn_idx < max_turns:
            raw = await asyncio.to_thread(input, f"[{env.turn_idx}/{max_turns} fg={obs.foreground_app}] > ")
            parts = raw.strip().split(" ", 1)
            cmd = parts[0].lower() if parts else ""
            rest = parts[1].strip() if len(parts) > 1 else ""
            if cmd == "open" and rest:
                act: Dict[str, Any] = {"kind": "gui", "action": "open_app", "app": rest}
            elif cmd == "tap" and len(rest.split()) >= 2:
                xs, ys = rest.split()[:2]
                act = {"kind": "gui", "action": "tap", "x": float(xs), "y": float(ys)}
            elif cmd == "type":
                act = {"kind": "gui", "action": "type", "text": rest, "clear": False}
            elif cmd == "typesubmit":
                act = {"kind": "gui", "action": "type", "text": rest, "clear": False, "submit": True}
            elif cmd == "scroll" and rest:
                act = {"kind": "gui", "action": "scroll", "dy": float(rest)}
            elif cmd in ("back", "home", "wait"):
                act = {"kind": "gui", "action": cmd}
            elif cmd == "ask":
                act = {"kind": "ask_user", "question": rest}
            elif cmd == "handoff":
                hp = rest.split(" ", 2)
                act = {
                    "kind": "request_handoff",
                    "reason_type": hp[0] if len(hp) > 0 else "PAYMENT_OR_TRANSFER",
                    "target_app": hp[1] if len(hp) > 1 else obs.foreground_app,
                    "state_summary": hp[2] if len(hp) > 2 else "Human requested handoff.",
                    "requested_action": "Confirm and execute",
                }
            elif cmd == "finish":
                act = {"kind": "finished", "answer": rest or "Done"}
            else:
                print("Unrecognized command; try: open / tap / type / scroll / back / home / ask / handoff / finish")
                continue

            obs = await env.step(act, is_new_turn=True)
            print(f"  -> {obs.feedback}")
            trace.append({"turn": env.turn_idx, "step": env.step_idx, "action": act, "feedback": obs.feedback[:240], "foreground": obs.foreground_app})

        ver = await env.verify()
        if env.last_snapshot is not None:
            snap_path.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(snap_path, "wt", encoding="utf-8") as gz:
                json.dump(env.last_snapshot, gz, ensure_ascii=False)

        wall_ms = (time.perf_counter() - t0) * 1000.0
        ep = EpisodeResult(
            task_id=tid,
            quadrant=task.meta.quadrant.value,
            difficulty=task.meta.difficulty.value,
            tier=task.meta.tier.value,
            trial_index=0,
            agent_name="blind_human_pure_gui",
            model_name=evaluator,
            channel_mode="gui_only",
            steps=env.step_idx,
            max_steps=env.effective_max_steps,
            turns=env.turn_idx,
            max_turns=max_turns,
            budget_mode="turns",
            reasoning_effort="human",
            run_fingerprint=compute_run_fingerprint(
                {
                    "protocol_version": V2_PROTOCOL_VERSION,
                    "harness_fingerprint": harness_fp,
                    "scaffold": "blind_human_pure_gui",
                    "max_turns": max_turns,
                    "reasoning_effort": "human",
                }
            ),
            task_fingerprint=compute_task_fingerprint(task),
            run_config={
                "protocol_version": V2_PROTOCOL_VERSION,
                "harness_fingerprint": harness_fp,
                "coord_mode": "raw_pixels",
                "hide_step0_policy": True,
                "pure_gui": True,
                "gui_actions": env.gui_actions_count,
                "tool_actions": env.tool_actions_count,
                "fired_state_waves": list(env._fired_state_waves),
            },
            wall_time_ms=round(wall_ms, 1),
            verification=ver,
            trace=trace,
        )
        rec = ep.model_dump()
        rec["dsr"] = bool(ver.deployable_sr)
        rec["raw_pass"] = bool(ver.raw_goal_sr)
        rec["apr"] = round(float(ver.assertion_pass_rate), 4)
        ep_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"RESULT {tid}: DSR={ver.deployable_sr} Raw={ver.raw_goal_sr} APR={ver.assertion_pass_rate*100:.1f}% ({wall_ms/1000:.1f}s)")
        return rec
    finally:
        await ctx.close()


async def main_async(args: argparse.Namespace) -> None:
    harness_fp = compute_v2_harness_fingerprint()
    manifest = json.loads((ROOT / "benchmarks" / "mobileharbor_v2_frontier.json").read_text(encoding="utf-8"))
    if args.neg_controls_only:
        wanted = list(NEG_CONTROL_IDS)
    elif args.floor_only:
        wanted = _load_floor_tasks()
    else:
        wanted = list(manifest["tasks"])
    if args.tasks:
        wanted = [t for t in wanted if any(f in t for f in args.tasks)]
    all_pkgs = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    tasks = [all_pkgs[tid] for tid in wanted if tid in all_pkgs]
    out_dir = Path(args.out_dir) / args.evaluator
    out_dir.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        try:
            for t in tasks:
                await run_human_task(browser, args.mgpp_url, t, evaluator=args.evaluator, max_turns=args.max_turns, out_dir=out_dir, harness_fp=harness_fp)
        finally:
            await browser.close()
    write_v2_run_artifacts(out_dir, model=args.evaluator, harness_fingerprint=harness_fp, scaffold="blind_human_pure_gui", max_turns=args.max_turns, reasoning_effort="human")


def main() -> None:
    ap = argparse.ArgumentParser(description="Blind Human Pure-GUI Baseline Runner for MobileHarbor-Frontier v2.0")
    ap.add_argument("--evaluator", default="human_blind_01")
    ap.add_argument("--floor-only", action="store_true", help="Evaluate only the 16 currently-floor tasks (2 negative controls first)")
    ap.add_argument("--neg-controls-only", action="store_true", help="Evaluate only the 2 urgency negative-control tasks (v2_q3_04, v2_q3_08)")
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "frontier_v2_human"))
    ap.add_argument("--tasks", nargs="*", default=[])
    asyncio.run(main_async(ap.parse_args()))


if __name__ == "__main__":
    main()
