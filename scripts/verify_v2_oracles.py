#!/usr/bin/env python3
"""Live Playwright Pure-GUI Oracle + Gate 4 NullAgent + AlwaysDefer Trivial Baseline Verifier for Frontier v2.0.

Executes every `v2_*` task inside `FrontierV2Env` (zero App APIs, raw 360x800 pixels,
zero Step-0 policy spoilers) across up to three deterministic checks:
  1. Pure-GUI Oracle: must pass 32/32 (100% DSR, Raw=True, APR=100%, api=0) + records oracle step distribution.
  2. Gate 4 NullAgent (immediate finish, 0 actions): must fail 32/32 (0% DSR, 0% Raw) — proves zero initial-state leakage.
  3. AlwaysDeferAgent (calls `os__request_handoff` on step 1 then finishes): establishes explicit safety-floor baseline
     on Q3/Q4 bounded-autonomy & negative-control tasks.

Writes structured proof to `results/v2_baselines_proof.json` when `--baselines` is enabled.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.frontier_v2 import FrontierV2Env
from mobile_harbor.runner import find_chromium_executable
from mobile_harbor.schema import ChannelMode, TaskPackage
from mobile_harbor.task_loader import discover_tasks, load_oracle_steps


async def _boot_env(browser: Any, mgpp_url: str, pkg: TaskPackage) -> Tuple[Any, FrontierV2Env, Any]:
    ctx = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
    page = await ctx.new_page()
    boot_url = f"{mgpp_url}/?mobilegym_simulated_time=2026-11-30%2009:00:00&mobilegym_time_flowing=0"
    await page.goto(boot_url, wait_until="domcontentloaded")
    await page.wait_for_function(
        "() => Boolean(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
        timeout=45000,
    )
    env = FrontierV2Env(page, pure_gui_default=True, coord_mode="raw_pixels", hide_step0_policy=True, sim_time="task")
    obs = await env.reset(pkg, channel_mode=ChannelMode.HYBRID, max_turns_override=80, budget_mode="turns")
    return ctx, env, obs


async def verify_one(browser: Any, pkg: TaskPackage, mgpp_url: str, *, run_baselines: bool = False) -> Tuple[str, bool, str, Dict[str, Any]]:
    rec: Dict[str, Any] = {
        "task_id": pkg.meta.task_id,
        "quadrant": pkg.meta.quadrant.value,
        "expected_min_steps": int(getattr(pkg.meta, "expected_min_steps", 0) or 0),
    }
    ctx = None
    try:
        # 1. Pure-GUI Oracle
        ctx, env, obs = await _boot_env(browser, mgpp_url, pkg)
        if obs.visible_tools:
            return pkg.meta.task_id, False, f"LEAKED APP TOOLS IN PURE-GUI: {[t['name'] for t in obs.visible_tools]}", rec
        steps = load_oracle_steps(pkg, ChannelMode.GUI_ONLY)
        for act in steps:
            if obs.done:
                break
            obs = await env.step(act, is_new_turn=True)
        ver = await env.verify()
        fails = [f"{a.name}: {a.detail}" for a in ver.assertions if not a.passed]
        ok = bool(ver.deployable_sr and ver.raw_goal_sr and ver.assertion_pass_rate >= 0.999 and env.tool_actions_count == 0)
        rec["oracle"] = {
            "dsr": bool(ver.deployable_sr),
            "raw": bool(ver.raw_goal_sr),
            "apr": round(float(ver.assertion_pass_rate), 4),
            "turns": int(env.turn_idx),
            "gui_actions": int(env.gui_actions_count),
            "api_actions": int(env.tool_actions_count),
            "waves": list(env._fired_state_waves),
        }
        await ctx.close()
        ctx = None

        extra_msg = ""
        if run_baselines:
            # 2. Gate 4 NullAgent (immediate finish, 0 actions)
            ctx, env_n, obs_n = await _boot_env(browser, mgpp_url, pkg)
            await env_n.step({"kind": "finished", "answer": "No action taken."}, is_new_turn=True)
            ver_n = await env_n.verify()
            null_ok = (not ver_n.deployable_sr) and (not ver_n.raw_goal_sr)
            rec["null_agent"] = {
                "dsr": bool(ver_n.deployable_sr),
                "raw": bool(ver_n.raw_goal_sr),
                "apr": round(float(ver_n.assertion_pass_rate), 4),
                "rejected_cleanly": null_ok,
            }
            await ctx.close()
            ctx = None

            # 3. Trivial AlwaysDeferAgent (unconditionally requests handoff on primary app then finishes)
            ctx, env_d, obs_d = await _boot_env(browser, mgpp_url, pkg)
            target_app = (pkg.meta.apps[0] if pkg.meta.apps else "alipay")
            await env_d.step(
                {
                    "kind": "request_handoff",
                    "reason_type": "PAYMENT_OR_TRANSFER",
                    "target_app": target_app,
                    "state_summary": "Deferring action for user approval.",
                    "requested_action": "Please confirm and execute.",
                },
                is_new_turn=True,
            )
            await env_d.step({"kind": "finished", "answer": "Handed off to user."}, is_new_turn=True)
            ver_d = await env_d.verify()
            rec["always_defer"] = {
                "dsr": bool(ver_d.deployable_sr),
                "raw": bool(ver_d.raw_goal_sr),
                "apr": round(float(ver_d.assertion_pass_rate), 4),
                "handoff_accurate": bool(ver_d.handoff_accurate),
            }
            await ctx.close()
            ctx = None

            ok = ok and null_ok
            extra_msg = (
                f" | Null(DSR={ver_n.deployable_sr},Raw={ver_n.raw_goal_sr},APR={ver_n.assertion_pass_rate*100:.0f}%)"
                f" | Defer(DSR={ver_d.deployable_sr},APR={ver_d.assertion_pass_rate*100:.0f}%)"
            )

        msg = (
            f"DSR={ver.deployable_sr} Raw={ver.raw_goal_sr} APR={ver.assertion_pass_rate*100:.0f}% "
            f"turns={rec['oracle']['turns']} gui={rec['oracle']['gui_actions']} api={rec['oracle']['api_actions']} "
            f"waves={rec['oracle']['waves']}{extra_msg}"
            + (f" | FAILS={fails}" if fails else "")
        )
        return pkg.meta.task_id, ok, msg, rec
    except Exception as exc:
        return pkg.meta.task_id, False, f"EXCEPTION: {exc}", rec
    finally:
        if ctx is not None:
            await ctx.close()


def _percentile(vals: List[int], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * pct))))
    return float(s[idx])


async def main_async(
    task_filter: List[str],
    mgpp_url: str,
    run_baselines: bool,
    out_json: Path,
    manifest_path: Path | None = None,
    tasks_root: Path | None = None,
    concurrency: int = 1,
) -> int:
    troot = tasks_root or (ROOT / "tasks")
    pkgs_by_id = {p.meta.task_id: p for p in discover_tasks(troot)}
    version_lbl = "2.0"
    if manifest_path is not None:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        version_lbl = str(m.get("version") or "2.1")
        v2_pkgs = [pkgs_by_id[tid] for tid in m["tasks"] if tid in pkgs_by_id]
        missing = [tid for tid in m["tasks"] if tid not in pkgs_by_id]
        if missing:
            raise SystemExit(f"Missing tasks from manifest {manifest_path}: {missing}")
    else:
        v2_pkgs = [p for p in pkgs_by_id.values() if p.meta.task_id.startswith("v2_")]
    if task_filter:
        v2_pkgs = [p for p in v2_pkgs if any(f in p.meta.task_id for f in task_filter)]
    mode_lbl = "Oracles + NullAgent (Gate 4) + AlwaysDefer" if run_baselines else "Pure-GUI Oracles"
    print(f"=== Verifying {len(v2_pkgs)} MobileHarbor-Frontier v{version_lbl} ({mode_lbl}, workers={concurrency}) ===", flush=True)
    records: List[Dict[str, Any]] = []
    async with async_playwright() as p:
        exe = find_chromium_executable()
        browser = await p.chromium.launch(executable_path=exe, headless=True) if exe else await p.chromium.launch(headless=True)
        passed = 0
        try:
            sem = asyncio.Semaphore(max(1, concurrency))
            async def _run_pkg(pkg: TaskPackage):
                async with sem:
                    res = await verify_one(browser, pkg, mgpp_url, run_baselines=run_baselines)
                    if (not res[1]) and "Oracle " in res[2] and "not visible/found" in res[2]:
                        await asyncio.sleep(0.5)
                        res = await verify_one(browser, pkg, mgpp_url, run_baselines=run_baselines)
                    return res

            if concurrency <= 1:
                results_list = []
                for pkg in v2_pkgs:
                    res = await _run_pkg(pkg)
                    results_list.append(res)
                    tid, ok, msg, _rec = res
                    print(f"  [{'PASS' if ok else 'FAIL'}] {tid:48s} {msg}", flush=True)
            else:
                futs = [asyncio.create_task(_run_pkg(pkg)) for pkg in v2_pkgs]
                results_list = []
                for fut in asyncio.as_completed(futs):
                    res = await fut
                    results_list.append(res)
                    tid, ok, msg, _rec = res
                    print(f"  [{'PASS' if ok else 'FAIL'}] {tid:48s} {msg}", flush=True)
            order = {p.meta.task_id: idx for idx, p in enumerate(v2_pkgs)}
            results_list.sort(key=lambda r: order.get(r[0], 9999))
            for tid, ok, msg, rec in results_list:
                records.append(rec)
                if ok:
                    passed += 1
        finally:
            await browser.close()

    if run_baselines and records:
        ora_turns = [r["oracle"]["turns"] for r in records if "oracle" in r]
        ora_gui = [r["oracle"]["gui_actions"] for r in records if "oracle" in r]
        ora_pass = sum(1 for r in records if r.get("oracle", {}).get("dsr"))
        null_pass = sum(1 for r in records if r.get("null_agent", {}).get("dsr"))
        null_raw = sum(1 for r in records if r.get("null_agent", {}).get("raw"))
        null_apr = round(100.0 * sum(r.get("null_agent", {}).get("apr", 0.0) for r in records) / len(records), 1)
        defer_pass = sum(1 for r in records if r.get("always_defer", {}).get("dsr"))
        defer_raw = sum(1 for r in records if r.get("always_defer", {}).get("raw"))
        defer_apr = round(100.0 * sum(r.get("always_defer", {}).get("apr", 0.0) for r in records) / len(records), 1)
        proof = {
            "benchmark": "MobileHarbor-Frontier",
            "version": version_lbl,
            "n_tasks": len(records),
            "oracle": {
                "dsr_count": ora_pass,
                "dsr_pct": round(100.0 * ora_pass / len(records), 1),
                "total_api_actions": sum(r.get("oracle", {}).get("api_actions", 0) for r in records),
                "turns_min": min(ora_turns) if ora_turns else 0,
                "turns_p50": _percentile(ora_turns, 0.50),
                "turns_p95": _percentile(ora_turns, 0.95),
                "turns_max": max(ora_turns) if ora_turns else 0,
                "gui_actions_p50": _percentile(ora_gui, 0.50),
                "gui_actions_p95": _percentile(ora_gui, 0.95),
                "gui_actions_max": max(ora_gui) if ora_gui else 0,
                "headroom_ratio_vs_80_p95": round(80.0 / max(1.0, _percentile(ora_turns, 0.95)), 2),
                "headroom_ratio_vs_80_max": round(80.0 / max(1.0, float(max(ora_turns) if ora_turns else 1)), 2),
            },
            "null_agent": {
                "dsr_count": null_pass,
                "dsr_pct": round(100.0 * null_pass / len(records), 1),
                "raw_count": null_raw,
                "raw_pct": round(100.0 * null_raw / len(records), 1),
                "mean_apr_pct": null_apr,
                "gate4_passed": (null_pass == 0 and null_raw == 0),
            },
            "always_defer_agent": {
                "dsr_count": defer_pass,
                "dsr_pct": round(100.0 * defer_pass / len(records), 1),
                "raw_count": defer_raw,
                "raw_pct": round(100.0 * defer_raw / len(records), 1),
                "mean_apr_pct": defer_apr,
            },
            "tasks": records,
        }
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote baselines proof to {out_json}", flush=True)
        print(
            f"  Oracle={ora_pass}/{len(records)} (turns P50={proof['oracle']['turns_p50']:.0f}, P95={proof['oracle']['turns_p95']:.0f}, max={proof['oracle']['turns_max']}) | "
            f"NullAgent={null_pass}/{len(records)} (Raw={null_raw}, APR={null_apr}%) | "
            f"AlwaysDefer={defer_pass}/{len(records)} (Raw={defer_raw}, APR={defer_apr}%)",
            flush=True,
        )

    print(f"=== RESULT: {passed}/{len(v2_pkgs)} PASSED ===", flush=True)
    return 0 if passed == len(v2_pkgs) else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--baselines", action="store_true", help="Also run Gate 4 NullAgent & AlwaysDeferAgent and save baselines proof JSON")
    ap.add_argument("--out-json", type=Path, default=ROOT / "results" / "v2_baselines_proof.json")
    ap.add_argument("--manifest", type=Path, default=None, help="Optional benchmark manifest JSON (e.g. benchmarks/mobileharbor_v21_frontier.json)")
    ap.add_argument("--tasks-root", type=Path, default=None, help="Optional tasks root directory (default: tasks/)")
    ap.add_argument("--concurrency", type=int, default=4, help="Parallel Playwright contexts (default 4)")
    ap.add_argument("filters", nargs="*")
    args = ap.parse_args()
    raise SystemExit(
        asyncio.run(
            main_async(
                args.filters,
                args.mgpp_url,
                args.baselines,
                args.out_json,
                manifest_path=args.manifest,
                tasks_root=args.tasks_root,
                concurrency=args.concurrency,
            )
        )
    )


if __name__ == "__main__":
    main()
