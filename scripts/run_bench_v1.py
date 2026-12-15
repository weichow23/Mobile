#!/usr/bin/env python3
"""MobileHarbor-Bench v1.0 Master Evaluation & 48-Task Single-Axis Ablation Orchestrator.

Runs decoupled per-model queues (so slow/rate-limited providers never block fast models),
writes provenance-verified results with per-task `anchor_time`, and auto-resumes transient errors.

Stages:
  leaderboard  - 10 public models across 48 Verified tasks (mobileharbor@1.0, 1 trial each = 480 eps)
  ablations48  - 8 single-axis LOO + B0 conditions on 48 Verified tasks with gpt-5.4 (384 eps -> p < 0.01!)
  lite3        - 16-task Lite subset x 3 trials on diverse public models for Pass^3 stability
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / "venv" / "bin" / "python")
DEFAULT_BASE = "https://api.aihub.woa.com/standard/v1"

# Public model registry: (slug, aihub_model_id, public_id, lab, tier, base_url, concurrency, reasoning_effort)
PUBLIC_MODELS: List[Tuple[str, str, str, str, str, str, int, str]] = [
    # Late-2026 Frontier Flagships (Primary Benchmark Lineup)
    ("gpt-6.2-astra", "gpt-6.2-astra", "openai/gpt-6.2-astra", "OpenAI", "2026 Flagship", DEFAULT_BASE, 6, "high"),
    ("gpt-6.2-sol", "gpt-6.2-sol", "openai/gpt-6.2-sol", "OpenAI", "2026 Sol Flagship", "https://api.aihub.woa.com/standard/v1?provider=azure", 6, "high"),
    ("gpt-6.1-sol", "gpt-6.1-sol", "openai/gpt-6.1-sol", "OpenAI", "2026 6.1 Sol", DEFAULT_BASE, 6, "high"),
    ("gpt-6-astra", "gpt-6-astra", "openai/gpt-6-astra", "OpenAI", "2026 6.0 Astra", DEFAULT_BASE, 6, "high"),
    ("claude-opus-4-8", "claude-opus-4-8", "anthropic/claude-opus-4-8", "Anthropic", "2026 Flagship", "https://api.aihub.woa.com/standard/v1?provider=azure", 6, "high"),
    ("claude-opus-4-7", "claude-opus-4-7", "anthropic/claude-opus-4-7", "Anthropic", "2026 Opus", DEFAULT_BASE, 4, "high"),
    ("gemini-4-neon", "gemini-4-neon", "google/gemini-4-neon", "Google", "2026 Flagship", DEFAULT_BASE, 4, "high"),
    # Prior-Generation Public Baselines
    ("gpt-5.4", "gpt-5.4", "openai/gpt-5.4", "OpenAI", "Prior-Gen Flagship", DEFAULT_BASE, 10, "high"),
    ("gpt-5.2", "gpt-5.2", "openai/gpt-5.2", "OpenAI", "Prior-Gen Flagship", DEFAULT_BASE, 10, "high"),
    ("gpt-5.1", "gpt-5.1", "openai/gpt-5.1", "OpenAI", "Prior-Gen Flagship", DEFAULT_BASE, 10, "high"),
    ("gpt-5", "gpt-5", "openai/gpt-5", "OpenAI", "Prior-Gen Flagship", "https://api.aihub.woa.com/openai/v1?provider=azure", 10, "high"),
    ("qwen3.5-plus", "qwen3.5-plus", "alibaba/qwen3.5-plus", "Alibaba", "Open-Ecosystem VLM", "https://api.aihub.woa.com/compatible-mode/v1?provider=ali", 8, "high"),
    ("gpt-5-mini", "gpt-5-mini", "openai/gpt-5-mini", "OpenAI", "Fast Reasoning", DEFAULT_BASE, 12, "high"),
    ("gemini-2.5-flash", "gemini-2.5-flash", "google/gemini-2.5-flash", "Google", "Fast Multimodal", DEFAULT_BASE, 10, "high"),
    ("gpt-4.1", "gpt-4.1", "openai/gpt-4.1", "OpenAI", "Non-Reasoning VLM", "https://api.aihub.woa.com/openai/v1?provider=azure", 10, "none"),
    ("gpt-4o", "gpt-4o", "openai/gpt-4o", "OpenAI", "Classic VLM", DEFAULT_BASE, 10, "none"),
    ("hy4-flash", "hy4-flash", "tencent/hy4-flash", "Tencent", "Author-Affiliated Internal Preview", "https://api.aihub.woa.com/openapi/v2?provider=hunyuan", 8, "none"),
    ("gemini-3.1-pro-preview", "gemini-3.1-pro-preview", "google/gemini-3.1-pro-preview", "Google", "Prior-Gen Flagship", DEFAULT_BASE, 3, "high"),
    ("claude-opus-4-6", "claude-opus-4-6-v1", "anthropic/claude-opus-4-6", "Anthropic", "Prior-Gen Flagship", DEFAULT_BASE, 4, "high"),
]

MODEL_BY_SLUG = {m[0]: m for m in PUBLIC_MODELS}

CLEAN_BASE_ARGS: List[str] = [
    "--adapter", "native_tools",
    "--budget-mode", "turns",
    "--max-turns-override", "60",
    "--reasoning-effort", "high",
    "--sim-time", "task",
    "--keep-recent-images", "48",
]


def _override_args(base: List[str], overrides: Dict[str, Optional[object]]) -> List[str]:
    out: List[str] = []
    skip_next = False
    for i, tok in enumerate(base):
        if skip_next:
            skip_next = False
            continue
        if tok in overrides:
            val = overrides[tok]
            has_val = (i + 1 < len(base)) and (not base[i + 1].startswith("--"))
            if has_val:
                skip_next = True
            if val is None or val is False:
                continue
            elif val is True:
                out.append(tok)
            else:
                out.extend([tok, str(val)])
        else:
            out.append(tok)
    existing = set(out)
    for k, v in overrides.items():
        if k in existing or v is None or v is False:
            continue
        if v is True:
            out.append(k)
        else:
            out.extend([k, str(v)])
    return out


ABLATION_CONDITIONS: List[Tuple[str, str, List[str]]] = [
    (
        "A0_aa_control",
        "A/A Control: Identical Reference Protocol replication (empirical noise floor)",
        list(CLEAN_BASE_ARGS),
    ),
    (
        "A1_action_budget_46",
        "L3: Per-subcall action cap (46 actions) vs uniform 60 turns",
        _override_args(CLEAN_BASE_ARGS, {"--budget-mode": "actions", "--max-turns-override": None, "--max-steps-override": "46"}),
    ),
    (
        "A2_low_reasoning",
        "L1: Low reasoning effort vs high reasoning effort",
        _override_args(CLEAN_BASE_ARGS, {"--reasoning-effort": "low"}),
    ),
    (
        "A3_img_window_3",
        "L2: Legacy 3-image sliding window eviction vs 48-image retention",
        _override_args(CLEAN_BASE_ARGS, {"--keep-recent-images": "3"}),
    ),
    (
        "A3b_img_window_3_notepad",
        "L2 Mitigation: 3-image sliding window + os__notepad memory tool",
        _override_args(CLEAN_BASE_ARGS, {"--keep-recent-images": "3", "--enable-notepad": True}),
    ),
    (
        "A4_no_dom_feedback",
        "L3: Pixel-only GUI taps (--no-tap-dom-feedback) vs DOM hit labels",
        _override_args(CLEAN_BASE_ARGS, {"--no-tap-dom-feedback": True}),
    ),
    (
        "A5_evening_clock_leak",
        "L4: Host evening wall-clock leak (2026-12-01 20:38) vs per-task anchor_time",
        _override_args(CLEAN_BASE_ARGS, {"--sim-time": "2026-12-01 20:38:00"}),
    ),
    (
        "A6_silent_nofocus",
        "L4: Legacy silent no-focus gui_type (--no-focus-check) vs strict focus check",
        _override_args(CLEAN_BASE_ARGS, {"--no-focus-check": True}),
    ),
    (
        "B0_distorted_baseline",
        "Bundled Distorted Baseline (46 actions + low reasoning + k=3 + evening clock + no DOM + no focus)",
        _override_args(CLEAN_BASE_ARGS, {
            "--budget-mode": "actions",
            "--max-turns-override": None,
            "--max-steps-override": "46",
            "--reasoning-effort": "low",
            "--keep-recent-images": "3",
            "--sim-time": "2026-12-01 20:38:00",
            "--no-tap-dom-feedback": True,
            "--no-focus-check": True,
        }),
    ),
]


def _run_job(
    label: str,
    model_id: str,
    base_url: str,
    dataset: str,
    trials: int,
    concurrency: int,
    extra_args: List[str],
    out_dir: Path,
    mgpp_url: str,
    save_screens: bool = False,
    dry_run: bool = False,
    max_retries: int = 4,
) -> Tuple[str, int, float, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "runner.log"
    cmd = [
        PY, "-m", "mobile_harbor.runner",
        "--dataset", dataset,
        "--agent", "vlm",
        "--model", model_id,
        "--base-url", base_url,
        "--channel-modes", "hybrid",
        "--trials", str(trials),
        "--concurrency", str(concurrency),
        "--mgpp-url", mgpp_url,
        "--out-dir", str(out_dir),
        "--resume",
    ] + extra_args
    if save_screens:
        cmd.append("--save-screens")

    print(f"[START] {label} | model={model_id} conc={concurrency} out={out_dir.relative_to(ROOT)}", flush=True)
    if dry_run:
        print("  CMD:", " ".join(cmd), flush=True)
        return (label, 0, 0.0, "DRY-RUN")

    t0 = time.perf_counter()
    rc = 1
    tail = ""
    for attempt in range(max_retries):
        with open(log_path, "a", encoding="utf-8") as lf:
            proc = subprocess.run(cmd, cwd=str(ROOT), stdout=lf, stderr=subprocess.STDOUT, env=os.environ.copy())
        rc = proc.returncode
        try:
            lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            tail = lines[-1] if lines else ""
        except Exception:
            tail = ""
        if rc == 0:
            break
        if "PlatformNoAvailableAccount" in tail:
            break
        if attempt + 1 < max_retries:
            print(f"[RETRY {attempt+1}/{max_retries-1}] {label} -> {tail[:90]}", flush=True)
            time.sleep(5.0)
    dt = round(time.perf_counter() - t0, 1)
    print(f"[DONE ] {label} rc={rc} wall={dt}s | {tail}", flush=True)
    return (label, rc, dt, tail)


def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor-Bench v1.0 Evaluation Orchestrator")
    ap.add_argument("--stage", choices=["leaderboard", "ablations48", "lite3"], required=True)
    ap.add_argument("--models", nargs="*", default=None, help="Subset of model slugs to run")
    ap.add_argument("--only", nargs="*", default=None, help="Subset of ablation condition IDs")
    ap.add_argument("--ablation-model", default="gpt-5.4")
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--max-parallel-jobs", type=int, default=4)
    ap.add_argument("--save-screens", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    jobs: List[Tuple[str, str, str, str, int, int, List[str], Path]] = []

    if args.stage == "leaderboard":
        slugs = args.models or [m[0] for m in PUBLIC_MODELS]
        for slug in slugs:
            _, mid, _, _, _, burl, conc, eff = MODEL_BY_SLUG[slug]
            extra = _override_args(CLEAN_BASE_ARGS, {"--reasoning-effort": eff})
            out = ROOT / "results" / "bench_v1_verified" / slug
            jobs.append((f"lb/{slug}", mid, burl, "mobileharbor@1.0", 1, conc, extra, out))

    elif args.stage == "ablations48":
        slug = args.ablation_model
        _, mid, _, _, _, burl, conc, _ = MODEL_BY_SLUG[slug]
        for cid, _, extra in ABLATION_CONDITIONS:
            if args.only and cid not in args.only:
                continue
            out = ROOT / "results" / "bench_v1_ablations_48" / cid / slug
            jobs.append((f"abl48/{cid}/{slug}", mid, burl, "mobileharbor@1.0", 1, conc, extra, out))

    elif args.stage == "lite3":
        default_lite = ["gpt-5.4", "gpt-5.2", "claude-opus-4-6", "qwen3.5-plus", "gpt-5-mini", "gemini-2.5-flash"]
        slugs = args.models or default_lite
        for slug in slugs:
            _, mid, _, _, _, burl, conc, eff = MODEL_BY_SLUG[slug]
            extra = _override_args(CLEAN_BASE_ARGS, {"--reasoning-effort": eff})
            out = ROOT / "results" / "bench_v1_lite3" / slug
            jobs.append((f"lite3/{slug}", mid, burl, "mobileharbor-lite@1.0", 3, conc, extra, out))

    print(f"Stage={args.stage}: {len(jobs)} job(s) planned (max_parallel_jobs={args.max_parallel_jobs})", flush=True)
    sem = threading.Semaphore(max(1, args.max_parallel_jobs))
    results: List[Tuple[str, int, float, str]] = []
    lock = threading.Lock()

    def _worker(job):
        label, mid, burl, ds, tr, conc, extra, out = job
        with sem:
            res = _run_job(
                label, mid, burl, ds, tr, conc, extra, out,
                args.mgpp_url, save_screens=args.save_screens, dry_run=args.dry_run
            )
            with lock:
                results.append(res)

    threads = [threading.Thread(target=_worker, args=(j,)) for j in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    bad = [r for r in results if r[1] != 0]
    print(f"\n=== STAGE {args.stage} SUMMARY: {len(results)-len(bad)}/{len(results)} OK ===")
    for r in sorted(results):
        print(f"  {'OK  ' if r[1]==0 else 'FAIL'} {r[0]:34s} wall={r[2]:6.1f}s | {r[3][:90]}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
