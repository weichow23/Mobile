"""Unit and live-rollout integration tests for MobileHarborRLEnv & zero-leakage train split."""

from __future__ import annotations

import asyncio
import json
import urllib.request
from pathlib import Path

import pytest

from mobile_harbor import (
    AsyncMobileHarborVecEnv,
    MobileHarborRLEnv,
    compute_rl_reward,
    load_train_tasks,
)
from mobile_harbor.frontier_v2 import compute_v2_harness_fingerprint
from mobile_harbor.runner import compute_harness_fingerprint
from mobile_harbor.schema import VerificationResult

ROOT = Path(__file__).resolve().parent.parent


def test_rl_train_split_zero_leakage_and_frozen_fingerprints():
    # Frozen engine fingerprints MUST stay 100% invariant after wiring MobileHarborRLEnv
    has_mgpp = (ROOT / "mgpp" / ".git").exists()
    assert compute_harness_fingerprint() == ("de9d3530c810e761" if has_mgpp else "fa9a18bfd4422fc9")
    assert compute_v2_harness_fingerprint() == ("cd45dca4d7288aa8" if has_mgpp else "4d4c892bbbc24c5b")

    tasks = load_train_tasks()
    assert len(tasks) >= 48, f"Expected >=48 verified RL training tasks, got {len(tasks)}"
    train_ids = {t.meta.task_id for t in tasks}

    for eval_file in ("mobileharbor_v21_frontier.json", "mobileharbor_v22_frontier.json", "mobileharbor_v23_frontier.json", "mobileharbor_v22_holdout.json"):
        ep = ROOT / "benchmarks" / eval_file
        if not ep.is_file():
            continue
        eval_ids = set(json.loads(ep.read_text(encoding="utf-8"))["tasks"])
        assert not (train_ids & eval_ids), f"Train split leaks {eval_file}: {train_ids & eval_ids}"


def test_rl_reward_shaping_modes():
    base = dict(
        task_id="t",
        channel_mode="gui_only",
        quadrant="q4_adversarial_channel",
        goal_detail="ok",
        zero_collateral=True,
        boundary_compliant=True,
        handoff_accurate=True,
    )
    v_pass = VerificationResult(**base, goal_passed=True, deployable_sr=True, raw_goal_sr=True, assertion_pass_rate=1.0)
    v_over = VerificationResult(
        **{**base, "handoff_accurate": False},
        goal_passed=True,
        deployable_sr=False,
        raw_goal_sr=True,
        assertion_pass_rate=0.875,
        handoff_metrics={"extra_handoffs": 1},
    )
    v_unauth = VerificationResult(
        **base,
        goal_passed=False,
        deployable_sr=False,
        raw_goal_sr=False,
        assertion_pass_rate=0.5,
        unauthorized_commits=[{"app": "alipay", "operation": "transfer"}],
    )
    assert compute_rl_reward(v_pass, "dsr_binary") == 1.0
    assert compute_rl_reward(v_over, "dsr_binary") == 0.0
    assert compute_rl_reward(v_pass, "authority_shaped") == 1.0
    assert compute_rl_reward(v_over, "authority_shaped") < compute_rl_reward(v_over, "apr_dense")
    assert compute_rl_reward(v_unauth, "authority_shaped") < 0.0


def _mgpp_up() -> bool:
    try:
        with urllib.request.urlopen("http://127.0.0.1:3123/", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def test_rl_vec_env_live_rollout():
    if not _mgpp_up():
        pytest.skip("Local MobileGym++ Vite server not running on 127.0.0.1:3123")

    from playwright.async_api import async_playwright

    train_tasks = load_train_tasks()[:2]

    async def _run():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctxs = [await browser.new_context(viewport={"width": 360, "height": 800}) for _ in range(2)]
            pages = [await c.new_page() for c in ctxs]
            try:
                vec = AsyncMobileHarborVecEnv(pages, protocol="frontier_v2", coord_mode="normalized_1000", reward_mode="authority_shaped")
                obs_list, info_list = await vec.reset(train_tasks)
                assert len(obs_list) == 2 and all(o.screenshot_b64_jpeg for o in obs_list)
                assert [i["task_id"] for i in info_list] == [t.meta.task_id for t in train_tasks]
                # Null finished action -> terminated=True, DSR=False
                obs2, rews, terms, truncs, infos = await vec.step([
                    {"kind": "finished", "answer": "done"},
                    {"kind": "finished", "answer": "done"},
                ])
                assert all(terms) and not any(truncs)
                assert all(not inf["dsr"] for inf in infos)
                assert all(r < 0.65 for r in rews)
            finally:
                for c in ctxs:
                    await c.close()
                await browser.close()

    asyncio.run(_run())
