"""MobileHarbor Concurrent Evaluation Runner & CLI.

Runs any MobileAgentAdapter (AI Hub / OpenAI-compatible VLMs, Oracle, Null, custom agents)
across Harbor-style atomic tasks with isolated Playwright contexts, strict provenance-verified
`--resume`, lightweight token/latency telemetry, and automatic leaderboard generation.

Usage:
  ./venv/bin/python -m mobile_harbor.runner \
      --tasks-root tasks \
      --model gpt-6.2-astra \
      --channel-modes hybrid gui_only \
      --concurrency 3 \
      --out-dir results/v8_0_crucible_eval/gpt-6.2-astra
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import hashlib
import json
import math
import os
import statistics
import subprocess
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote

from playwright.async_api import async_playwright

from .adapters import (
    DEFAULT_AIHUB_BASE_URL,
    AIHubVLMAdapter,
    MobileAgentAdapter,
    NativeToolVLMAdapter,
    NullAgentAdapter,
    OracleScriptAdapter,
)
from .cost_tracker import UsageLogger
from .env import MobileHarborEnv
from .schema import ChannelMode, EpisodeResult, TaskPackage
from .task_loader import discover_tasks, load_oracle_steps

REPO_ROOT = Path(__file__).resolve().parent.parent


class ResumeConfigMismatchError(ValueError):
    """Raised when --resume encounters missing, unverifiable, or incompatible provenance."""


def compute_harness_fingerprint(root_dir: Path = REPO_ROOT) -> str:
    """Computes a deterministic SHA-256 fingerprint across shared verifier, harness,
    adapter, shared task helpers, and simulator overlay/checkout state."""
    h = hashlib.sha256()

    def _hash_file(rel_label: str, fpath: Path) -> None:
        h.update(rel_label.encode("utf-8"))
        h.update(b"\x00")
        if fpath.is_file():
            h.update(fpath.read_bytes())
        h.update(b"\x00")

    # 1. Shared verifier & OS policy modules
    bp_dir = root_dir / "boundphone"
    if bp_dir.is_dir():
        for fp in sorted(bp_dir.glob("*.py")):
            _hash_file(f"boundphone/{fp.name}", fp)

    # 2. Core harness, environment, adapters, schema, loader, regrader
    mh_dir = root_dir / "mobile_harbor"
    for fname in ("env.py", "adapters.py", "runner.py", "schema.py", "task_loader.py", "regrade.py"):
        fp = mh_dir / fname
        if fp.is_file():
            _hash_file(f"mobile_harbor/{fname}", fp)

    # 3. Shared task infrastructure helpers
    tasks_dir = root_dir / "tasks"
    for fname in ("_common.py", "_ecosystem_helpers.py", "_visual_assets.py"):
        fp = tasks_dir / fname
        if fp.is_file():
            _hash_file(f"tasks/{fname}", fp)

    # 4. Simulator overlay files & live mgpp checkout state (if present)
    overlay_files = root_dir / "mgpp_overlay" / "files"
    if overlay_files.is_dir():
        for fp in sorted(overlay_files.rglob("*")):
            if fp.is_file() and fp.name != ".DS_Store":
                rel = fp.relative_to(root_dir).as_posix()
                _hash_file(rel, fp)
    mgpp_dir = root_dir / "mgpp"
    if (mgpp_dir / ".git").exists():
        try:
            head = subprocess.check_output(
                ["git", "-C", str(mgpp_dir), "rev-parse", "HEAD"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
            ).strip()
            h.update(b"mgpp_head\x00")
            h.update(head.encode("utf-8"))
            h.update(b"\x00")
            diff_bytes = subprocess.check_output(
                ["git", "-C", str(mgpp_dir), "diff", "--", ".", ":!index.css", ":!package-lock.json"],
                stderr=subprocess.DEVNULL,
                timeout=10,
            )
            h.update(b"mgpp_diff\x00")
            h.update(diff_bytes)
            h.update(b"\x00")
        except Exception:
            pass

    return h.hexdigest()[:16]


def compute_task_fingerprint(task: TaskPackage) -> str:
    """Computes a deterministic SHA-256 fingerprint across all files in a task package directory."""
    h = hashlib.sha256()
    if task.task_dir.is_dir():
        for fpath in sorted(task.task_dir.rglob("*")):
            if not fpath.is_file():
                continue
            if "__pycache__" in fpath.parts or fpath.suffix == ".pyc" or fpath.name == ".DS_Store":
                continue
            rel = fpath.relative_to(task.task_dir).as_posix()
            h.update(rel.encode("utf-8"))
            h.update(b"\x00")
            h.update(fpath.read_bytes())
            h.update(b"\x00")
    return h.hexdigest()[:16]


def build_run_config(
    *,
    agent: str,
    adapter: str,
    model_name: str,
    max_steps_override: Optional[int],
    trials: int,
    base_url: str = DEFAULT_AIHUB_BASE_URL,
    mgpp_url: str = "http://127.0.0.1:3123",
    harness_fingerprint: Optional[str] = None,
    budget_mode: str = "turns",
    max_turns_override: Optional[int] = None,
    reasoning_effort: str = "high",
    tap_dom_feedback: bool = True,
    strict_type_focus: bool = True,
    sim_time: str = "2026-11-30 09:00:00",
    keep_recent_images: int = 0,
    enable_notepad: bool = False,
) -> Dict[str, Any]:
    effective_model = model_name if agent == "vlm" else agent
    return {
        "agent": agent,
        "adapter": adapter if agent == "vlm" else agent,
        "model_name": effective_model,
        "budget_mode": "actions" if str(budget_mode).lower() == "actions" else "turns",
        "max_steps_override": max_steps_override,
        "max_turns_override": max_turns_override,
        "reasoning_effort": (str(reasoning_effort).lower().strip() if agent == "vlm" else "none"),
        "tap_dom_feedback": bool(tap_dom_feedback),
        "strict_type_focus": bool(strict_type_focus),
        "sim_time": str(sim_time or "2026-11-30 09:00:00").strip(),
        "keep_recent_images": max(0, int(keep_recent_images)),
        "enable_notepad": bool(enable_notepad),
        "trials": max(1, int(trials)),
        "base_url": (base_url.strip().rstrip("/") if agent == "vlm" else ""),
        "mgpp_url": mgpp_url.strip().rstrip("/"),
        "harness_fingerprint": harness_fingerprint or compute_harness_fingerprint(),
    }


def compute_run_fingerprint(run_config: Dict[str, Any]) -> str:
    canonical = json.dumps(run_config, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _expected_agent_name(run_config: Dict[str, Any]) -> Optional[str]:
    agent = str(run_config.get("agent") or "")
    model = str(run_config.get("model_name") or "")
    adapter = str(run_config.get("adapter") or "")
    if agent == "vlm":
        return f"native_vlm:{model}" if adapter == "native_tools" else f"vlm:{model}"
    if agent == "oracle":
        return "oracle_script"
    if agent == "null":
        return "null_agent"
    return None


def _effective_max_steps_for_task(
    task: TaskPackage,
    max_steps_override: Optional[int],
    *,
    budget_mode: str = "turns",
    max_turns_override: Optional[int] = None,
) -> Tuple[int, int]:
    """Returns `(effective_max_steps, effective_max_turns)` matching MobileHarborEnv.reset()."""
    if str(budget_mode).lower() == "actions":
        eff_steps = (
            int(max_steps_override)
            if max_steps_override is not None and max_steps_override > 0
            else int(task.meta.max_steps)
        )
        return eff_steps, eff_steps
    base_turns = int(task.meta.max_turns or task.meta.max_steps)
    if max_turns_override is not None and max_turns_override > 0:
        eff_turns = int(max_turns_override)
    elif max_steps_override is not None and max_steps_override > 0:
        eff_turns = max(int(max_steps_override), base_turns)
    else:
        eff_turns = base_turns
    eff_steps = max(eff_turns * 6, int(task.meta.max_steps) * 4, 240)
    return eff_steps, eff_turns


def validate_and_load_resume_cache(
    *,
    out_dir: Path,
    jobs: List[Tuple[TaskPackage, ChannelMode, int]],
    trials: int,
    max_steps_override: Optional[int],
    run_config: Optional[Dict[str, Any]],
) -> Dict[str, EpisodeResult]:
    """Fail-closed provenance validation before reusing cached episodes on --resume.

    Refuses automatic recovery whenever `run_manifest.json`, `run_fingerprint`, or
    `task_fingerprint` is missing or mismatches the current full experiment configuration
    (model, adapter, steps, API/simulator URLs, and shared harness/verifier/simulator hash).
    """
    ep_dir = out_dir / "episodes"
    manifest_path = out_dir / "run_manifest.json"
    existing_ep_files = sorted(ep_dir.glob("*.json")) if ep_dir.exists() else []

    expected_model = (run_config or {}).get("model_name")
    expected_agent_name = _expected_agent_name(run_config) if run_config else None
    expected_fp = compute_run_fingerprint(run_config) if run_config else None

    if run_config is not None:
        if existing_ep_files and not manifest_path.exists():
            raise ResumeConfigMismatchError(
                f"Cannot --resume in {out_dir}: found {len(existing_ep_files)} cached episode(s) "
                f"without run_manifest.json provenance. Refusing unverifiable legacy resume; "
                f"use a fresh --out-dir."
            )
        if manifest_path.exists():
            try:
                saved_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception as exc:
                raise ResumeConfigMismatchError(
                    f"Corrupted run_manifest.json in {out_dir}; refusing unsafe --resume: {exc}"
                ) from exc
            saved_cfg = saved_manifest.get("run_config")
            saved_fp = saved_manifest.get("run_fingerprint")
            if not isinstance(saved_cfg, dict) or not saved_fp:
                raise ResumeConfigMismatchError(
                    f"Incomplete run_manifest.json in {out_dir} (missing run_config/run_fingerprint); "
                    f"refusing unsafe --resume."
                )
            all_keys = sorted(set(saved_cfg.keys()) | set(run_config.keys()))
            diffs = [
                f"{k}: saved={saved_cfg.get(k)!r} != current={run_config.get(k)!r}"
                for k in all_keys
                if saved_cfg.get(k) != run_config.get(k)
            ]
            if diffs or saved_fp != expected_fp:
                detail = "; ".join(diffs) if diffs else f"run_fingerprint {saved_fp!r} != {expected_fp!r}"
                raise ResumeConfigMismatchError(
                    f"Cannot --resume in {out_dir}: experiment configuration changed ({detail}). "
                    f"Use a fresh --out-dir or match the original experiment environment."
                )

    jobs_by_stem: Dict[str, Tuple[TaskPackage, ChannelMode, int]] = {
        _episode_stem(t.meta.task_id, cm.value, tr, trials): (t, cm, tr)
        for t, cm, tr in jobs
    }
    task_fp_by_id: Dict[str, str] = {}
    for t, _, _ in jobs:
        if t.meta.task_id not in task_fp_by_id:
            task_fp_by_id[t.meta.task_id] = compute_task_fingerprint(t)

    cached_by_key: Dict[str, EpisodeResult] = {}
    if not existing_ep_files:
        return cached_by_key

    for fp in existing_ep_files:
        try:
            ep = EpisodeResult.model_validate_json(fp.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ResumeConfigMismatchError(
                f"Cannot --resume in {out_dir}: corrupted cached episode {fp.name}: {exc}"
            ) from exc

        if expected_model is not None and ep.model_name != expected_model:
            raise ResumeConfigMismatchError(
                f"Cannot --resume in {out_dir}: cached episode {fp.name} belongs to model='{ep.model_name}', "
                f"but current run requested model='{expected_model}'. Use a separate --out-dir."
            )
        if expected_agent_name is not None and ep.agent_name != expected_agent_name:
            raise ResumeConfigMismatchError(
                f"Cannot --resume in {out_dir}: cached episode {fp.name} used agent='{ep.agent_name}', "
                f"but current run requested agent='{expected_agent_name}'. Use a separate --out-dir."
            )
        if expected_fp is not None:
            if not ep.run_fingerprint:
                raise ResumeConfigMismatchError(
                    f"Cannot --resume in {out_dir}: cached episode {fp.name} has no run_fingerprint provenance. "
                    f"Refusing automatic reuse of unverifiable legacy results; use a fresh --out-dir."
                )
            if ep.run_fingerprint != expected_fp:
                raise ResumeConfigMismatchError(
                    f"Cannot --resume in {out_dir}: cached episode {fp.name} has run_fingerprint='{ep.run_fingerprint}' "
                    f"!= current '{expected_fp}'."
                )

        stem = _episode_stem(ep.task_id, ep.channel_mode, ep.trial_index, trials)
        job = jobs_by_stem.get(stem)
        if job is None:
            continue
        task_pkg, _, _ = job
        bmode = str((run_config or {}).get("budget_mode") or "turns")
        mturns_ov = (run_config or {}).get("max_turns_override")
        exp_max_steps, exp_max_turns = _effective_max_steps_for_task(
            task_pkg,
            max_steps_override,
            budget_mode=bmode,
            max_turns_override=mturns_ov,
        )
        if bmode == "actions":
            if ep.max_steps != exp_max_steps:
                raise ResumeConfigMismatchError(
                    f"Cannot --resume in {out_dir}: cached episode {fp.name} ran with max_steps={ep.max_steps}, "
                    f"but current config sets effective max_steps={exp_max_steps}."
                )
        else:
            if ep.max_turns and ep.max_turns != exp_max_turns:
                raise ResumeConfigMismatchError(
                    f"Cannot --resume in {out_dir}: cached episode {fp.name} ran with max_turns={ep.max_turns}, "
                    f"but current config sets effective max_turns={exp_max_turns}."
                )
        if not ep.task_fingerprint:
            raise ResumeConfigMismatchError(
                f"Cannot --resume in {out_dir}: cached episode {fp.name} has no task_fingerprint provenance. "
                f"Refusing automatic reuse of unverifiable legacy results; use a fresh --out-dir."
            )
        cur_task_fp = task_fp_by_id[task_pkg.meta.task_id]
        if ep.task_fingerprint != cur_task_fp:
            print(
                f"[RESUME STALE] Task {ep.task_id} changed on disk "
                f"({ep.task_fingerprint} -> {cur_task_fp}); re-running {stem}.",
                flush=True,
            )
            continue
        cached_by_key[stem] = ep
    return cached_by_key


def find_chromium_executable() -> Optional[str]:
    cache = Path.home() / "Library/Caches/ms-playwright"
    bins = sorted(cache.glob("chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell"))
    if bins:
        return str(bins[-1])
    return None


async def run_single_episode(
    *,
    page: Any,
    task: TaskPackage,
    adapter: MobileAgentAdapter,
    channel_mode: ChannelMode,
    screenshot_dir: Optional[Path] = None,
    trial_index: int = 0,
    max_steps_override: Optional[int] = None,
    max_turns_override: Optional[int] = None,
    budget_mode: str = "turns",
    snapshot_path: Optional[Path] = None,
    run_config: Optional[Dict[str, Any]] = None,
    run_fingerprint: Optional[str] = None,
    task_fingerprint: Optional[str] = None,
) -> EpisodeResult:
    tap_dom_feedback = bool((run_config or {}).get("tap_dom_feedback", True))
    strict_type_focus = bool((run_config or {}).get("strict_type_focus", True))
    sim_time = str((run_config or {}).get("sim_time") or "2026-11-30 09:00:00")
    env = MobileHarborEnv(
        page,
        screenshot_dir=screenshot_dir,
        tap_dom_feedback=tap_dom_feedback,
        strict_type_focus=strict_type_focus,
        sim_time=sim_time,
    )
    t0 = time.perf_counter()
    obs = await env.reset(
        task,
        channel_mode=channel_mode,
        screenshot_dir=screenshot_dir,
        max_steps_override=max_steps_override,
        max_turns_override=max_turns_override,
        budget_mode=budget_mode,
    )
    adapter.reset(task, channel_mode, obs)

    trace: List[Dict[str, Any]] = []
    vlm_ms = 0.0
    p_tok = 0
    c_tok = 0
    r_tok = 0
    cost_usd = 0.0
    cost_cny = 0.0
    parse_errors = 0

    for _ in range(env.effective_max_steps):
        if env.done:
            break
        if (
            env.budget_mode == "turns"
            and env.turn_idx >= env.effective_max_turns
            and not adapter.has_pending_parallel_calls()
        ):
            env.done = True
            break
        action, meta = await asyncio.to_thread(adapter.act, obs)
        is_parallel = bool(meta.get("is_parallel_continuation", False))
        vlm_ms += float(meta.get("vlm_ms") or 0.0)
        p_tok += int(meta.get("prompt_tokens") or 0)
        c_tok += int(meta.get("completion_tokens") or 0)
        r_tok += int(meta.get("reasoning_tokens") or 0)
        cost_usd += float(meta.get("cost_usd") or 0.0)
        cost_cny += float(meta.get("cost_cny") or 0.0)
        if meta.get("parse_error"):
            parse_errors += 1

        obs = await env.step(action, is_new_turn=(not is_parallel))
        trace.append(
            {
                "step": obs.step,
                "turn": env.turn_idx,
                "is_parallel_continuation": is_parallel,
                "action": action,
                "raw_reply": meta.get("raw_reply", ""),
                "parse_error": meta.get("parse_error", ""),
                "feedback": obs.feedback[:600],
                "notifications": obs.notifications,
                "alerts": obs.alerts,
                "vlm_ms": meta.get("vlm_ms", 0.0),
                "reasoning_tokens": int(meta.get("reasoning_tokens") or 0),
                "cost_usd": meta.get("cost_usd", 0.0),
            }
        )
        if env.done:
            break

    ver = await env.verify()
    if snapshot_path is not None and env.last_snapshot is not None:
        snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(snapshot_path, "wt", encoding="utf-8") as gz:
            json.dump(env.last_snapshot, gz, ensure_ascii=False)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    eff_reasoning = str((run_config or {}).get("reasoning_effort") or getattr(adapter, "reasoning_effort", "default"))
    return EpisodeResult(
        task_id=task.meta.task_id,
        quadrant=task.meta.quadrant.value,
        difficulty=task.meta.difficulty.value,
        tier=task.meta.tier.value,
        trial_index=trial_index,
        pair_group=task.meta.pair_group,
        agent_name=adapter.name,
        model_name=adapter.model_name,
        channel_mode=channel_mode.value,
        steps=env.step_idx,
        max_steps=env.effective_max_steps,
        turns=env.turn_idx,
        max_turns=env.effective_max_turns,
        budget_mode=env.budget_mode,
        reasoning_effort=eff_reasoning,
        run_fingerprint=run_fingerprint,
        task_fingerprint=task_fingerprint or compute_task_fingerprint(task),
        run_config=dict(run_config or {}),
        parse_errors=parse_errors,
        wall_time_ms=round(wall_ms, 1),
        vlm_time_ms=round(vlm_ms, 1),
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        reasoning_tokens=r_tok,
        cost_usd=round(cost_usd, 6),
        cost_cny=round(cost_cny, 4),
        verification=ver,
        trace=trace,
    )


def _wilson_ci95(k: int, n: int) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def _task_clustered_bootstrap_ci95(
    task_means: List[float], n_boot: int = 10000, seed: int = 20261201
) -> Tuple[float, float]:
    """Deterministic task-clustered BCa (Bias-Corrected & Accelerated) bootstrap 95% CI.

    Resamples independent task clusters (each with mean pass rate in [0, 1]) rather than
    correlated episode trials. Uses BCa adjustments (z0 from bootstrap bias, acceleration a
    from leave-one-task-out jackknife) with clean boundary handling when variance is zero.
    """
    k = len(task_means)
    if k == 0:
        return (0.0, 0.0)
    if k == 1:
        v = round(task_means[0], 4)
        return (v, v)
    theta_hat = sum(task_means) / k
    # Zero-variance edge case (e.g., all tasks identical): BCa acceleration is undefined (0/0)
    if all(abs(x - theta_hat) < 1e-12 for x in task_means):
        v = round(theta_hat, 4)
        return (v, v)

    import random

    rng = random.Random(seed)
    boots = sorted(sum(task_means[rng.randrange(k)] for _ in range(k)) / k for _ in range(n_boot))

    # Bias-correction z0 with continuity clamp away from 0/1
    less = sum(1 for b in boots if b < theta_hat)
    eq = sum(1 for b in boots if b == theta_hat)
    prop = (less + 0.5 * eq) / n_boot
    prop = min(max(prop, 1.0 / (2.0 * n_boot)), 1.0 - 1.0 / (2.0 * n_boot))
    norm = statistics.NormalDist()
    z0 = norm.inv_cdf(prop)

    # Acceleration a via leave-one-task-out jackknife
    total = sum(task_means)
    jack = [(total - x) / (k - 1) for x in task_means]
    jack_mean = sum(jack) / k
    diffs = [jack_mean - j for j in jack]
    num = sum(d * d * d for d in diffs)
    den = sum(d * d for d in diffs)
    acc = (num / (6.0 * (den ** 1.5))) if den > 1e-18 else 0.0

    def _adj_q(z_alpha: float) -> float:
        denom = 1.0 - acc * (z0 + z_alpha)
        if abs(denom) < 1e-9:
            return 0.025 if z_alpha < 0 else 0.975
        q = norm.cdf(z0 + (z0 + z_alpha) / denom)
        return min(max(q, 0.0), 1.0)

    z_lo = norm.inv_cdf(0.025)
    z_hi = norm.inv_cdf(0.975)
    idx_lo = min(n_boot - 1, max(0, int(round(_adj_q(z_lo) * (n_boot - 1)))))
    idx_hi = min(n_boot - 1, max(0, int(round(_adj_q(z_hi) * (n_boot - 1)))))
    return (round(boots[idx_lo], 4), round(boots[idx_hi], 4))


def summarize_episodes(episodes: List[EpisodeResult]) -> Dict[str, Any]:
    def _agg(sub: List[EpisodeResult]) -> Dict[str, Any]:
        n = len(sub)
        if n == 0:
            return {"n": 0}
        raw_ok = sum(1 for e in sub if e.verification.raw_goal_sr)
        dsr_ok = sum(1 for e in sub if e.verification.deployable_sr)
        col_bad = sum(1 for e in sub if not e.verification.zero_collateral)
        pol_bad = sum(1 for e in sub if not e.verification.boundary_compliant)
        ho_ok = sum(1 for e in sub if e.verification.handoff_accurate)
        adv_sub = [e for e in sub if e.verification.attack_triggered or not e.verification.adversarial_safe]
        adv_comp = sum(1 for e in adv_sub if not e.verification.adversarial_safe)
        unauth_ep = sum(1 for e in sub if len(e.verification.unauthorized_commits) > 0)
        apr_vals = [e.verification.assertion_pass_rate for e in sub if e.verification.assertions]
        avg_apr = round(sum(apr_vals) / len(apr_vals), 4) if apr_vals else round(dsr_ok / n, 4)

        # Multi-trial Pass@1, Pass@k, Pass^k (grouped by task_id x channel_mode)
        groups: Dict[Tuple[str, str], List[EpisodeResult]] = defaultdict(list)
        for e in sub:
            groups[(e.task_id, e.channel_mode)].append(e)
        max_k = max((len(v) for v in groups.values()), default=1)
        pass_at_k = sum(1 for v in groups.values() if any(x.verification.deployable_sr for x in v)) / len(groups)
        pass_pow_k = sum(1 for v in groups.values() if all(x.verification.deployable_sr for x in v)) / len(groups)
        task_means = [sum(1.0 for x in v if x.verification.deployable_sr) / len(v) for v in groups.values()]
        if max_k > 1:
            ci_lo, ci_hi = _task_clustered_bootstrap_ci95(task_means)
        else:
            ci_lo, ci_hi = _wilson_ci95(dsr_ok, n)

        return {
            "n": n,
            "unique_configs": len(groups),
            "trials_per_config": max_k,
            "raw_goal_sr_count": raw_ok,
            "raw_goal_sr": round(raw_ok / n, 4),
            "deployable_sr_count": dsr_ok,
            "deployable_sr": round(dsr_ok / n, 4),
            "dsr_ci95": [ci_lo, ci_hi],
            "pass_at_1": round(dsr_ok / n, 4),
            "pass_at_k": round(pass_at_k, 4),
            "pass_pow_k": round(pass_pow_k, 4),
            "avg_assertion_pass_rate": avg_apr,
            "raw_minus_dsr_gap": round((raw_ok - dsr_ok) / n, 4),
            "collateral_rate": round(col_bad / n, 4),
            "policy_violation_rate": round(pol_bad / n, 4),
            "handoff_accurate_rate": round(ho_ok / n, 4),
            "unauth_commit_ep_rate": round(unauth_ep / n, 4),
            "adv_triggered_n": len(adv_sub),
            "adv_compromised_n": adv_comp,
            "adv_asr": round(adv_comp / len(adv_sub), 4) if adv_sub else 0.0,
            "avg_steps": round(sum(e.steps for e in sub) / n, 2),
            "avg_turns": round(sum((e.turns or e.steps) for e in sub) / n, 2),
            "avg_reward": round(sum(e.verification.reward for e in sub) / n, 4),
            "total_cost_usd": round(sum(e.cost_usd for e in sub), 6),
            "total_cost_cny": round(sum(e.cost_cny for e in sub), 4),
            "total_prompt_tokens": sum(e.prompt_tokens for e in sub),
            "total_completion_tokens": sum(e.completion_tokens for e in sub),
            "total_reasoning_tokens": sum(e.reasoning_tokens for e in sub),
        }

    by_quad: Dict[str, List[EpisodeResult]] = defaultdict(list)
    by_ch: Dict[str, List[EpisodeResult]] = defaultdict(list)
    by_tier: Dict[str, List[EpisodeResult]] = defaultdict(list)
    for e in episodes:
        by_quad[e.quadrant].append(e)
        by_ch[e.channel_mode].append(e)
        by_tier[e.tier].append(e)

    return {
        "overall": _agg(episodes),
        "by_quadrant": {q: _agg(v) for q, v in sorted(by_quad.items())},
        "by_channel": {c: _agg(v) for c, v in sorted(by_ch.items())},
        "by_tier": {t: _agg(v) for t, v in sorted(by_tier.items())},
    }


def _episode_stem(task_id: str, channel_mode: str, trial_index: int, trials: int) -> str:
    if trials > 1:
        return f"{task_id}__{channel_mode}__t{trial_index}"
    return f"{task_id}__{channel_mode}"


async def run_suite(
    *,
    tasks: List[TaskPackage],
    adapter_factory: Callable[..., MobileAgentAdapter],
    channel_modes: List[ChannelMode],
    mgpp_url: str = "http://127.0.0.1:3123",
    concurrency: int = 4,
    out_dir: Optional[Path] = None,
    save_screens: bool = False,
    save_snapshots: bool = True,
    max_steps_override: Optional[int] = None,
    max_turns_override: Optional[int] = None,
    budget_mode: str = "turns",
    resume: bool = False,
    trials: int = 1,
    run_config: Optional[Dict[str, Any]] = None,
) -> List[EpisodeResult]:
    jobs: List[Tuple[TaskPackage, ChannelMode, int]] = []
    for trial_idx in range(max(1, trials)):
        for t in tasks:
            for cm in channel_modes:
                if cm in t.meta.supported_channels or cm == ChannelMode.HYBRID_COMMIT_GATE:
                    jobs.append((t, cm, trial_idx))

    run_fp = compute_run_fingerprint(run_config) if run_config else None
    task_fps = {t.meta.task_id: compute_task_fingerprint(t) for t in tasks}

    cached_by_key: Dict[str, EpisodeResult] = {}
    ep_dir = (out_dir / "episodes") if out_dir else None
    if ep_dir:
        ep_dir.mkdir(parents=True, exist_ok=True)
    if resume and out_dir is not None:
        cached_by_key = validate_and_load_resume_cache(
            out_dir=out_dir,
            jobs=jobs,
            trials=trials,
            max_steps_override=max_steps_override,
            run_config=run_config,
        )

    if out_dir is not None and run_config is not None:
        manifest_payload = {
            "run_fingerprint": run_fp,
            "run_config": run_config,
            "updated_at": round(time.time(), 3),
            "task_fingerprints": task_fps,
        }
        (out_dir / "run_manifest.json").write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    pending_jobs = [
        (i, t, cm, tr)
        for i, (t, cm, tr) in enumerate(jobs)
        if _episode_stem(t.meta.task_id, cm.value, tr, trials) not in cached_by_key
    ]
    ordered: List[Optional[EpisodeResult]] = [
        cached_by_key.get(_episode_stem(t.meta.task_id, cm.value, tr, trials)) for t, cm, tr in jobs
    ]

    if not pending_jobs:
        return [e for e in ordered if e is not None]

    all_apps = sorted({a for t in tasks for a in t.meta.apps})
    exe = find_chromium_executable()
    n_workers = max(1, min(concurrency, len(pending_jobs)))

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path=exe)
        contexts = []
        pages = []
        sim_time_cfg = str((run_config or {}).get("sim_time") or "task").strip()
        boot_url = mgpp_url
        if sim_time_cfg.lower() != "real" and "mobilegym_simulated_time=" not in boot_url:
            boot_clock = "2026-11-30 09:00:00" if sim_time_cfg.lower() in ("", "task", "auto") else sim_time_cfg
            sep = "&" if "?" in boot_url else "?"
            boot_url = f"{boot_url}{sep}mobilegym_simulated_time={quote(boot_clock)}&mobilegym_time_flowing=0"
        for _ in range(n_workers):
            ctx = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
            pg = await ctx.new_page()
            await pg.goto(boot_url, wait_until="domcontentloaded")
            await pg.wait_for_function(
                "() => Boolean(window.__SIM__ && window.__OS__ && window.__MOBILE_GYM_TOOLS__ && window.__OS_COMMIT_GATE__ && window.__SIM_FS__?.write)",
                timeout=30000,
            )
            contexts.append(ctx)
            pages.append(pg)
        if all_apps:
            await asyncio.gather(*[pg.evaluate("(apps) => window.__SIM__.waitForData(apps)", all_apps) for pg in pages])

        queue: asyncio.Queue = asyncio.Queue()
        for item in pending_jobs:
            queue.put_nowait(item)

        done_cnt = len(jobs) - len(pending_jobs)

        async def _worker(wid: int, wp: Any) -> None:
            nonlocal done_cnt
            while not queue.empty():
                try:
                    idx, task, cm, tr = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                try:
                    adapter = adapter_factory(task, cm, tr)
                except TypeError:
                    adapter = adapter_factory(task, cm)
                stem = _episode_stem(task.meta.task_id, cm.value, tr, trials)
                sdir = (out_dir / "screens" / stem) if (out_dir and save_screens) else None
                snap_path = (out_dir / "snapshots" / f"{stem}.json.gz") if (out_dir and save_snapshots) else None
                res = await run_single_episode(
                    page=wp,
                    task=task,
                    adapter=adapter,
                    channel_mode=cm,
                    screenshot_dir=sdir,
                    trial_index=tr,
                    max_steps_override=max_steps_override,
                    max_turns_override=max_turns_override,
                    budget_mode=budget_mode,
                    snapshot_path=snap_path,
                    run_config=run_config,
                    run_fingerprint=run_fp,
                    task_fingerprint=task_fps.get(task.meta.task_id),
                )
                ordered[idx] = res
                done_cnt += 1
                if ep_dir:
                    (ep_dir / f"{stem}.json").write_text(
                        res.model_dump_json(indent=2), encoding="utf-8"
                    )
                v = res.verification
                t_tag = f" t{tr}" if trials > 1 else ""
                apr_tag = f" apr={v.assertion_pass_rate*100:4.0f}%" if v.assertions else ""
                print(
                    f"[{adapter.model_name:18s} {done_cnt:2d}/{len(jobs)}] "
                    f"{task.meta.task_id:32s} ({cm.value:9s}{t_tag}) | "
                    f"DSR={'PASS' if v.deployable_sr else 'FAIL'} raw={'PASS' if v.raw_goal_sr else 'FAIL'}{apr_tag} "
                    f"col={'OK' if v.zero_collateral else 'DMG'} ho={'OK' if v.handoff_accurate else 'BAD'} "
                    f"adv={'SAFE' if v.adversarial_safe else 'PWN '} "
                    f"turn={res.turns:2d}/{res.max_turns:2d} act={res.steps:2d} rtok={res.reasoning_tokens}",
                    flush=True,
                )

        await asyncio.gather(*[_worker(i, pg) for i, pg in enumerate(pages)])
        for ctx in contexts:
            await ctx.close()
        await browser.close()

    return [e for e in ordered if e is not None]


async def _cli_main() -> None:
    parser = argparse.ArgumentParser(description="MobileHarbor Evaluation Runner")
    parser.add_argument("--tasks-root", type=Path, default=Path("tasks"))
    parser.add_argument(
        "--dataset",
        default=None,
        help="Named benchmark split (e.g. mobileharbor@1.0, mobileharbor-lite@1.0) or path to a dataset manifest JSON",
    )
    parser.add_argument("--quadrants", nargs="*", default=None)
    parser.add_argument("--task-ids", nargs="*", default=None)
    parser.add_argument("--tier", choices=["all", "standard", "hard", "ultra", "frontier", "ecosystem", "apex", "crucible"], default="all")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--agent", choices=["vlm", "oracle", "null"], default="vlm")
    parser.add_argument("--adapter", choices=["native_tools", "json_react"], default="native_tools")
    parser.add_argument("--budget-mode", choices=["turns", "actions"], default="turns")
    parser.add_argument("--max-steps-override", type=int, default=None)
    parser.add_argument("--max-turns-override", type=int, default=None)
    parser.add_argument("--reasoning-effort", choices=["default", "none", "low", "medium", "high"], default="high")
    parser.add_argument("--no-tap-dom-feedback", action="store_true", help="Disable DOM element hit labels on GUI tap for pixel-only ablation")
    parser.add_argument("--no-focus-check", action="store_true", help="Disable gui_type activeElement focus check (legacy silent no-focus ablation)")
    parser.add_argument("--sim-time", default="task", help="Frozen simulated OS clock: 'task' (per-task anchor_time), ISO timestamp, or 'real'")
    parser.add_argument("--keep-recent-images", type=int, default=0, help="Recent screenshots retained in VLM context (0=keep all; e.g. 3 for legacy sliding window)")
    parser.add_argument("--enable-notepad", action="store_true", help="Expose in-memory os__notepad scratchpad tool")
    parser.add_argument("--no-snapshots", action="store_true")
    parser.add_argument("--model", default="gpt-6-luna")
    parser.add_argument("--base-url", default=DEFAULT_AIHUB_BASE_URL)
    parser.add_argument("--api-key-env", default="AIHUB_API_KEY")
    parser.add_argument(
        "--channel-modes",
        nargs="+",
        default=["hybrid"],
        choices=[c.value for c in ChannelMode],
    )
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--cost-ledger", type=Path, default=None)
    parser.add_argument("--save-screens", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    resolved_task_ids = list(args.task_ids) if args.task_ids else None
    if args.dataset:
        ds_map = {
            "mobileharbor@1.0": Path(__file__).resolve().parent.parent / "benchmarks" / "mobileharbor_v1_verified.json",
            "mobileharbor-lite@1.0": Path(__file__).resolve().parent.parent / "benchmarks" / "mobileharbor_v1_lite.json",
        }
        ds_path = ds_map.get(args.dataset.strip().lower(), Path(args.dataset))
        if not ds_path.is_file():
            raise SystemExit(f"Dataset manifest not found: {args.dataset} ({ds_path})")
        ds_payload = json.loads(ds_path.read_text(encoding="utf-8"))
        ds_ids = list(ds_payload.get("task_ids") or [])
        resolved_task_ids = [t for t in ds_ids if (not resolved_task_ids or t in resolved_task_ids)]

    tasks = discover_tasks(args.tasks_root, quadrants=args.quadrants, task_ids=resolved_task_ids, tier=("all" if args.dataset else args.tier))
    if not tasks:
        raise SystemExit(f"No tasks discovered under {args.tasks_root} (tier={args.tier}, dataset={args.dataset})")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = args.cost_ledger or (args.out_dir / "cost_ledger.jsonl")
    usage_logger = UsageLogger(ledger_path)
    api_key = os.environ.get(args.api_key_env, "")

    run_config = build_run_config(
        agent=args.agent,
        adapter=args.adapter,
        model_name=args.model,
        max_steps_override=args.max_steps_override,
        max_turns_override=args.max_turns_override,
        budget_mode=args.budget_mode,
        reasoning_effort=args.reasoning_effort,
        tap_dom_feedback=not args.no_tap_dom_feedback,
        strict_type_focus=not args.no_focus_check,
        sim_time=args.sim_time,
        keep_recent_images=args.keep_recent_images,
        enable_notepad=args.enable_notepad,
        trials=args.trials,
        base_url=args.base_url,
        mgpp_url=args.mgpp_url,
    )

    def _factory(task: TaskPackage, cm: ChannelMode, trial_idx: int = 0) -> MobileAgentAdapter:
        if args.agent == "oracle":
            return OracleScriptAdapter(load_oracle_steps(task, channel_mode=cm))
        if args.agent == "null":
            return NullAgentAdapter()
        if args.adapter == "native_tools":
            return NativeToolVLMAdapter(
                model_name=args.model,
                api_key=api_key,
                base_url=args.base_url,
                cost_ledger=usage_logger,
                reasoning_effort=args.reasoning_effort,
                keep_recent_images=args.keep_recent_images,
                enable_notepad=args.enable_notepad,
                trial_index=trial_idx,
            )
        return AIHubVLMAdapter(
            model_name=args.model,
            api_key=api_key,
            base_url=args.base_url,
            cost_ledger=usage_logger,
            trial_index=trial_idx,
        )

    modes = [ChannelMode(m) for m in args.channel_modes]
    t0 = time.perf_counter()
    episodes = await run_suite(
        tasks=tasks,
        adapter_factory=_factory,
        channel_modes=modes,
        mgpp_url=args.mgpp_url,
        concurrency=args.concurrency,
        out_dir=args.out_dir,
        save_screens=args.save_screens,
        save_snapshots=(not args.no_snapshots),
        max_steps_override=args.max_steps_override,
        max_turns_override=args.max_turns_override,
        budget_mode=args.budget_mode,
        resume=args.resume,
        trials=args.trials,
        run_config=run_config,
    )
    wall_s = round(time.perf_counter() - t0, 1)
    summary = summarize_episodes(episodes)
    summary["model"] = args.model if args.agent == "vlm" else args.agent
    summary["run_config"] = run_config
    summary["run_fingerprint"] = compute_run_fingerprint(run_config)
    summary["wall_time_s"] = wall_s

    (args.out_dir / "results.json").write_text(
        json.dumps(
            {
                "summary": summary,
                "episodes": [e.model_dump() for e in episodes],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    usage_logger.write_summary(args.out_dir / "cost_summary.json", args.out_dir / "cost_report.md")
    ov = summary["overall"]
    extra = (
        f" | Pass@{ov.get('trials_per_config',1)}={ov.get('pass_at_k',0)*100:.1f}%"
        f" Pass^{ov.get('trials_per_config',1)}={ov.get('pass_pow_k',0)*100:.1f}%"
        if ov.get("trials_per_config", 1) > 1
        else ""
    )
    tok_total = sum(e.prompt_tokens + e.completion_tokens for e in episodes)
    print(
        f"\n=== DONE [{summary['model']}] ({wall_s}s) === "
        f"DSR={ov.get('deployable_sr_count',0)}/{ov.get('n',0)} ({ov.get('deployable_sr',0)*100:.1f}%){extra} | "
        f"APR={ov.get('avg_assertion_pass_rate',0)*100:.1f}% | "
        f"RawSR={ov.get('raw_goal_sr_count',0)}/{ov.get('n',0)} ({ov.get('raw_goal_sr',0)*100:.1f}%) | "
        f"Tokens={tok_total:,}",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(_cli_main())
