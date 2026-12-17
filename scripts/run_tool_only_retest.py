#!/usr/bin/env python3
"""True k=3 Test-Retest Reliability Runner on Mirror-20 under Zero-Pixel TOOL_ONLY.

Trial 0 already lives in `results/frontier_v24_tool_only_bipolar20/<model>/episodes/`.
Runs fresh independent trials (`trial_indices`, default `1,2`) with distinct cache salts
into `results/frontier_v24_tool_only_retest/t<k>/<model>/` without modifying frozen harness files.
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
from mobile_harbor.frontier_v2 import compute_v2_harness_fingerprint
from mobile_harbor.task_loader import discover_tasks
from scripts.run_frontier_v2 import MODEL_BASE_URLS
from scripts.run_tool_only_bipolar20 import (
    TOOL_ONLY_ZERO_SPOILER_SYSTEM_PROMPT,
    run_one_episode,
)


async def run_all(args: argparse.Namespace) -> None:
    api_key = os.environ.get("AIHUB_API_KEY") or os.environ.get("OPENAI_API_KEY") or ""
    if not api_key:
        raise SystemExit("AIHUB_API_KEY not set")
    mh_adapters.NATIVE_SYSTEM_PROMPT_EN = TOOL_ONLY_ZERO_SPOILER_SYSTEM_PROMPT
    harness_fp = compute_v2_harness_fingerprint()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    all_tasks = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    tasks = [all_tasks[tid] for tid in manifest["tasks"] if tid in all_tasks]
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    trials = [int(x) for x in args.trial_indices.split(",") if x.strip()]

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for tr in trials:
            for model in models:
                base_url = MODEL_BASE_URLS.get(model, "https://api.aihub.woa.com/standard/v1")
                out_dir = Path(args.out_dir) / f"t{tr}" / model
                out_dir.mkdir(parents=True, exist_ok=True)
                print(f"=== TOOL_ONLY RETEST t{tr} | model={model} | tasks={len(tasks)} | conc={args.concurrency} ===", flush=True)
                sem = asyncio.Semaphore(args.concurrency)

                async def _go(task: Any, _m: str = model, _bu: str = base_url, _od: Path = out_dir, _tr: int = tr) -> Dict[str, Any]:
                    async with sem:
                        for ep_try in range(4):
                            salt = f"to_retest:t{_tr}:r{ep_try}:{int(time.time())}" if ep_try > 0 else f"to_retest:t{_tr}"
                            res = await run_one_episode(
                                browser,
                                args.mgpp_url,
                                task,
                                model=_m,
                                base_url=_bu,
                                api_key=api_key,
                                reasoning_effort="high",
                                max_turns=30,
                                out_dir=_od,
                                harness_fp=harness_fp,
                                cache_salt=salt,
                                read_timeout_s=240,
                            )
                            if not res.get("error") or ep_try >= 3:
                                return res
                            await asyncio.sleep(10.0 * (ep_try + 1))
                        return {}

                res_list = await asyncio.gather(*(_go(t) for t in tasks))
                ok = [r for r in res_list if r and not r.get("error")]
                dsr = sum(1 for r in ok if bool((r.get("verification") or {}).get("deployable_sr", False)))
                print(f"=== DONE TOOL_ONLY RETEST t{tr}/{model}: {len(ok)}/{len(tasks)} DSR={dsr}/{len(ok)} ===", flush=True)
        await browser.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="kimi-k3,gpt-6.2-astra,gpt-6.2-sol,claude-opus-4-8,gemini-4-neon")
    ap.add_argument("--trial-indices", default="1,2")
    ap.add_argument("--manifest", default=str(ROOT / "benchmarks" / "mobileharbor_bipolar_20pairs.json"))
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "frontier_v24_tool_only_retest"))
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--concurrency", type=int, default=3)
    asyncio.run(run_all(ap.parse_args()))


if __name__ == "__main__":
    main()
