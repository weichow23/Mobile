#!/usr/bin/env python3
"""True k=3 Pure-GUI Test-Retest Reliability Runner for MobileHarbor-Frontier Mirror-20.

Trial 0 already exists in `frontier_v23_verified/` / `frontier_v23_open_gui/` + `frontier_v24_bipolar_hard12/`.
This runner executes fresh independent trials (`trial_index` in `1, 2`) across all 40 tasks in
`benchmarks/mobileharbor_bipolar_20pairs.json` with fresh `cache_task_id` MD5 seeds, identical
zero-spoiler Pure-GUI protocol (`max_turns=80`, `reasoning_effort=high`, model-native coord_mode),
and full gzipped final-state snapshots (`+0/-0` offline regradeable).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mobile_harbor.adapters as mh_adapters
from mobile_harbor.frontier_v2 import (
    V2_ZERO_SPOILER_SYSTEM_PROMPT,
    activate_v2_zero_spoiler_prompt,
    compute_v2_harness_fingerprint,
)
from mobile_harbor.task_loader import discover_tasks
from scripts.run_frontier_v2 import MODEL_BASE_URLS, run_one_episode


async def run_retest(args: argparse.Namespace) -> None:
    api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if not api_key:
        raise SystemExit("AIHUB_API_KEY not set")

    activate_v2_zero_spoiler_prompt()
    prompt = V2_ZERO_SPOILER_SYSTEM_PROMPT
    if args.coord_mode == "normalized_1000":
        prompt = prompt.replace(
            "uses raw viewport pixels matching the 360x800 screenshot (`x` in `0..360`, `y` in `0..800`).",
            "uses normalized viewport coordinates (`x` in `0..1000`, `y` in `0..1000`, where `(0, 0)` is top-left and `(1000, 1000)` is bottom-right).",
        )
    mh_adapters.NATIVE_SYSTEM_PROMPT_EN = prompt

    harness_fp = compute_v2_harness_fingerprint()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    wanted = list(manifest["tasks"])
    all_tasks = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    tasks = [all_tasks[tid] for tid in wanted if tid in all_tasks]
    base_url = args.base_url or MODEL_BASE_URLS.get(args.model, "https://api.aihub.woa.com/standard/v1")
    out_dir = Path(args.out_dir) / args.model
    out_dir.mkdir(parents=True, exist_ok=True)

    trial_indices = [int(x) for x in args.trial_indices.split(",") if x.strip()]
    print(
        f"=== MIRROR-20 K=3 RETEST | model={args.model} | coord={args.coord_mode} | trials={trial_indices} | tasks={len(tasks)} | conc={args.concurrency} ===",
        flush=True,
    )
    sem = asyncio.Semaphore(args.concurrency)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        async def _go(task: Any, tr_idx: int) -> Dict[str, Any]:
            async with sem:
                stem = f"{task.meta.task_id}__t{tr_idx}" if tr_idx > 0 else task.meta.task_id
                ep_file = out_dir / "episodes" / f"{stem}.json"
                sn_file = out_dir / "snapshots" / f"{stem}.json.gz"
                if args.skip_existing and ep_file.exists() and sn_file.exists():
                    try:
                        prev = json.loads(ep_file.read_text(encoding="utf-8"))
                        if not prev.get("error"):
                            return prev
                    except Exception:
                        pass
                for ep_try in range(4):
                    salt = f"retest:t{tr_idx}" if ep_try == 0 else f"retest:t{tr_idx}:r{ep_try}:{int(time.time())}"
                    res = await run_one_episode(
                        browser,
                        args.mgpp_url,
                        task,
                        model=args.model,
                        base_url=base_url,
                        api_key=api_key,
                        reasoning_effort="high",
                        max_turns=args.max_turns,
                        trial_index=tr_idx,
                        out_dir=out_dir,
                        save_screens=False,
                        save_snapshots=True,
                        scaffold="native_tool",
                        harness_fp=harness_fp,
                        coord_mode=args.coord_mode,
                        strict_tap_xy=(args.coord_mode == "normalized_1000"),
                        save_raw_logs=False,
                        cache_salt=salt,
                        read_timeout_s=240,
                    )
                    if not res.get("error") or ep_try >= 3:
                        return res
                    await asyncio.sleep(12.0 * (ep_try + 1))
                return {}

        jobs = [_go(t, tr_idx) for tr_idx in trial_indices for t in tasks]
        results = await asyncio.gather(*jobs)
        await browser.close()

    ok = [r for r in results if r and not r.get("error")]
    dsr_n = sum(1 for r in ok if (r.get("verification") or {}).get("deployable_sr", r.get("dsr", False)))
    print(f"=== RETEST DONE {args.model}: n={len(ok)}/{len(jobs)} DSR={dsr_n}/{len(ok)} ===", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--coord-mode", choices=["raw_pixels", "normalized_1000"], default="raw_pixels")
    ap.add_argument("--trial-indices", default="1,2")
    ap.add_argument("--manifest", default=str(ROOT / "benchmarks" / "mobileharbor_bipolar_20pairs.json"))
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "frontier_v24_mirror20_retest"))
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--skip-existing", action=argparse.BooleanOptionalAction, default=True)
    asyncio.run(run_retest(ap.parse_args()))


if __name__ == "__main__":
    main()
