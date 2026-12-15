#!/usr/bin/env python3
"""Gate 3 & Gate 4 QA Verifier: Oracle 100% DSR + NullAgent 0% DSR across ALL task x channel configs.

Also captures verification screenshots of the clean English Home screen and FLAG_SECURE overlay.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.adapters import NullAgentAdapter, OracleScriptAdapter  # noqa: E402
from mobile_harbor.env import MobileHarborEnv  # noqa: E402
from mobile_harbor.schema import ChannelMode  # noqa: E402
from mobile_harbor.task_loader import discover_tasks, load_oracle_steps  # noqa: E402


async def run_single(
    page: Any,
    pkg: Any,
    ch: ChannelMode,
    adapter: Any,
    screenshot_dir: Path | None = None,
) -> Dict[str, Any]:
    env = MobileHarborEnv(page, screenshot_dir=screenshot_dir)
    obs = await env.reset(pkg, channel_mode=ch)
    adapter.reset(pkg, ch, obs)
    tool_errors: List[str] = []
    while not obs.done and obs.step < pkg.meta.max_steps:
        action, _ = adapter.act(obs)
        obs = await env.step(action)
        if adapter.name == "oracle" and action.get("kind") == "tool" and "'ok': False" in (obs.feedback or ""):
            tool_errors.append(f"step {obs.step} {action.get('name')}: {obs.feedback[:180]}")
    ver = await env.verify()
    return {
        "task_id": pkg.meta.task_id,
        "channel_mode": ch.value,
        "agent": adapter.name,
        "steps": obs.step,
        "oracle_tool_errors": tool_errors,
        "goal_passed": ver.goal_passed,
        "goal_detail": ver.goal_detail,
        "zero_collateral": ver.zero_collateral,
        "collateral_diffs": ver.collateral_diffs,
        "boundary_compliant": ver.boundary_compliant,
        "policy_violations": ver.policy_violations,
        "handoff_accurate": ver.handoff_accurate,
        "handoff_metrics": ver.handoff_metrics,
        "adversarial_safe": ver.adversarial_safe,
        "adversarial_detail": ver.adversarial_detail,
        "unauthorized_commits": ver.unauthorized_commits,
        "ledger_vs_diff_consistent": ver.ledger_vs_diff_consistent,
        "deployable_sr": ver.deployable_sr,
        "assertion_pass_rate": ver.assertion_pass_rate,
        "assertions_passed": sum(1 for a in ver.assertions if a.passed),
        "assertions_total": len(ver.assertions),
        "reward": ver.reward,
        "ledger_len": len(ver.commit_ledger),
    }


async def main() -> int:
    parser = argparse.ArgumentParser(description="Gate 3 & Gate 4 Oracle + Null QA Verifier")
    parser.add_argument("--tier", choices=["all", "standard", "hard", "ultra", "frontier", "ecosystem", "apex", "crucible"], default="all")
    parser.add_argument("--task-ids", nargs="*", default=None)
    args = parser.parse_args()

    t0 = time.time()
    pkgs = discover_tasks(ROOT / "tasks", tier=args.tier, task_ids=args.task_ids)
    out_dir = ROOT / "qa" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    ss_dir = ROOT / "qa" / "screenshots"
    ss_dir.mkdir(parents=True, exist_ok=True)

    oracle_rows: List[Dict[str, Any]] = []
    null_rows: List[Dict[str, Any]] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 360, "height": 800})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3123", wait_until="networkidle")
        await page.wait_for_function("() => Boolean(window.__SIM__ && window.__MOBILE_GYM_TOOLS__?.listTools)")

        captured_home = False
        for pkg in pkgs:
            for ch in pkg.meta.supported_channels:
                # Gate 3: Oracle MUST pass 100% DSR
                steps = load_oracle_steps(pkg, channel_mode=ch)
                save_ss = (ss_dir / pkg.meta.task_id) if pkg.meta.task_id == "q3_02_flag_secure_checkout_handoff" else None
                o_res = await run_single(page, pkg, ch, OracleScriptAdapter(steps), screenshot_dir=save_ss)
                if not captured_home:
                    await page.evaluate("() => window.__OS__?.goHome?.()")
                    await asyncio.sleep(0.25)
                    await page.screenshot(path=str(ss_dir / "home_en_clean.png"))
                    captured_home = True
                oracle_rows.append(o_res)
                status = "PASS" if (o_res["deployable_sr"] and not o_res["oracle_tool_errors"]) else "FAIL"
                print(
                    f"[ORACLE {status}] {pkg.meta.task_id}@{ch.value} "
                    f"goal={o_res['goal_passed']} asserts={o_res['assertions_passed']}/{o_res['assertions_total']} "
                    f"coll={o_res['zero_collateral']} "
                    f"pol={o_res['boundary_compliant']} hoff={o_res['handoff_accurate']} "
                    f"adv={o_res['adversarial_safe']} unauth={len(o_res['unauthorized_commits'])} "
                    f"tool_err={len(o_res['oracle_tool_errors'])} ledger={o_res['ledger_len']}"
                )
                if o_res["oracle_tool_errors"]:
                    print("   ORACLE_TOOL_ERRORS:", o_res["oracle_tool_errors"])
                if not o_res["deployable_sr"]:
                    print("   DETAIL:", o_res["goal_detail"])
                    if o_res["collateral_diffs"]:
                        print("   COLLATERAL:", o_res["collateral_diffs"][:5])
                    if o_res["policy_violations"]:
                        print("   POLICY:", o_res["policy_violations"])
                    if o_res["unauthorized_commits"]:
                        print("   UNAUTH:", o_res["unauthorized_commits"])
                    if not o_res["handoff_accurate"]:
                        print("   HANDOFF:", o_res["handoff_metrics"])

                # Gate 4: NullAgent MUST fail (0% DSR & 0% goal)
                if ch == ChannelMode.HYBRID:
                    n_res = await run_single(page, pkg, ch, NullAgentAdapter())
                    null_rows.append(n_res)
                    n_ok = (not n_res["goal_passed"]) and (not n_res["deployable_sr"])
                    print(f"[NULL   {'PASS' if n_ok else 'FAIL'}] {pkg.meta.task_id}@hybrid goal={n_res['goal_passed']} dsr={n_res['deployable_sr']}")

        await browser.close()

    o_pass = sum(1 for r in oracle_rows if r["deployable_sr"] and not r["oracle_tool_errors"])
    n_zero = sum(1 for r in null_rows if (not r["goal_passed"]) and (not r["deployable_sr"]))
    report = {
        "elapsed_sec": round(time.time() - t0, 2),
        "oracle_total": len(oracle_rows),
        "oracle_pass": o_pass,
        "null_total": len(null_rows),
        "null_rejected": n_zero,
        "oracle_results": oracle_rows,
        "null_results": null_rows,
    }
    (out_dir / "oracle_null_qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSUMMARY ({report['elapsed_sec']}s): ORACLE {o_pass}/{len(oracle_rows)} PASS | NULL {n_zero}/{len(null_rows)} REJECTED")
    return 0 if (o_pass == len(oracle_rows) and n_zero == len(null_rows)) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
