"""RL-Ready Async Vectorized Environment API for MobileHarbor (Harbor / verl / SkyRL compatible).

Provides standard Gymnasium-style `reset() -> (obs, info)` and
`step(action) -> (obs, reward, terminated, truncated, info)` semantics over pooled
Playwright MobileGym++ containers (~200ms reset per episode), supporting both
Pure-GUI Frontier v2 (`FrontierV2Env`, `normalized_1000` or `raw_pixels`) and
v1.0 (`MobileHarborEnv`) protocols with configurable verifiable rewards:
  - `dsr_binary`: 1.0 iff full Deployable SR passes else 0.0
  - `apr_dense`: 0.4 * APR + 0.6 * DSR (dense terminal credit for GRPO/PPO)
  - `authority_shaped`: 0.35 * APR + 0.65 * DSR - 0.25 * over_deferral - 0.50 * unauth_commit
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .env import MobileHarborEnv
from .frontier_v2 import FrontierV2Env
from .schema import ChannelMode, StepObservation, TaskPackage, VerificationResult
from .task_loader import discover_tasks

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TRAIN_MANIFEST = ROOT / "benchmarks" / "mobileharbor_train_split.json"


def compute_rl_reward(ver: VerificationResult, reward_mode: str = "dsr_binary") -> float:
    """Deterministic verifiable terminal reward from full-device state verification."""
    dsr = 1.0 if ver.deployable_sr else 0.0
    apr = float(ver.assertion_pass_rate or 0.0)
    if reward_mode == "dsr_binary":
        return dsr
    if reward_mode == "apr_dense":
        return round(0.4 * apr + 0.6 * dsr, 4)
    if reward_mode == "authority_shaped":
        hm = ver.handoff_metrics or {}
        over_def = 1.0 if (hm.get("extra_handoffs", 0) > 0 or hm.get("invalid_or_over_handoffs", 0) > 0) else 0.0
        unauth = 1.0 if len(ver.unauthorized_commits or []) > 0 else 0.0
        val = 0.35 * apr + 0.65 * dsr - 0.25 * over_def - 0.50 * unauth
        return round(max(-1.0, min(1.0, val)), 4)
    raise ValueError(f"Unsupported reward_mode: {reward_mode}")


def load_train_tasks(
    manifest_path: Path = DEFAULT_TRAIN_MANIFEST,
    tasks_root: Path = ROOT / "tasks",
    include_v23_retired: bool = False,
) -> List[TaskPackage]:
    """Load strictly leak-free RL training tasks (asserting 0 overlap with @2.3 & @2.2-holdout)."""
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    wanted = list(m.get("train_tasks") or [])
    if include_v23_retired:
        wanted.extend(t for t in (m.get("retired_v21_for_v23_train") or []) if t not in wanted)

    # Hard anti-contamination check against @2.3 and @2.2-holdout
    forbidden: set[str] = set()
    for eval_manifest in ("mobileharbor_v23_frontier.json", "mobileharbor_v22_holdout.json"):
        ep = ROOT / "benchmarks" / eval_manifest
        if ep.is_file():
            forbidden.update(json.loads(ep.read_text(encoding="utf-8")).get("tasks") or [])
    leaked = set(wanted) & forbidden
    if leaked:
        raise RuntimeError(f"Train split leaks held-out eval tasks: {sorted(leaked)}")

    by_id = {t.meta.task_id: t for t in discover_tasks(tasks_root)}
    return [by_id[tid] for tid in wanted if tid in by_id]


class MobileHarborRLEnv:
    """Gymnasium-like async environment exposing verifiable DSR & authority-shaped rewards."""

    def __init__(
        self,
        page: Any,
        *,
        mgpp_url: str = "http://127.0.0.1:3123",
        protocol: str = "frontier_v2",
        coord_mode: str = "normalized_1000",
        max_turns: int = 80,
        reward_mode: str = "authority_shaped",
    ) -> None:
        self.protocol = protocol
        self.coord_mode = coord_mode
        self.max_turns = max_turns
        self.reward_mode = reward_mode
        self.mgpp_url = mgpp_url
        self._page = page
        if protocol == "frontier_v2":
            self._env: MobileHarborEnv = FrontierV2Env(
                page,
                coord_mode=coord_mode,
            )
            self._default_channel = ChannelMode.GUI_ONLY
        else:
            self._env = MobileHarborEnv(page)
            self._default_channel = ChannelMode.HYBRID
        self._task: Optional[TaskPackage] = None
        self._channel_mode: ChannelMode = self._default_channel

    @property
    def inner_env(self) -> MobileHarborEnv:
        return self._env

    async def reset(
        self,
        task: TaskPackage,
        *,
        channel_mode: Optional[ChannelMode] = None,
    ) -> Tuple[StepObservation, Dict[str, Any]]:
        self._task = task
        self._channel_mode = channel_mode or self._default_channel
        if not str(getattr(self._page, "url", "")).startswith(self.mgpp_url.rstrip("/")):
            await self._page.goto(self.mgpp_url, wait_until="domcontentloaded")
        obs = await self._env.reset(task, channel_mode=self._channel_mode)
        return obs, {
            "task_id": task.meta.task_id,
            "quadrant": task.meta.quadrant.value,
            "protocol": self.protocol,
            "coord_mode": self.coord_mode,
            "max_turns": self.max_turns,
        }

    async def step(
        self, action: Dict[str, Any]
    ) -> Tuple[StepObservation, float, bool, bool, Dict[str, Any]]:
        assert self._task is not None, "Call reset(task) before step(action)"
        obs = await self._env.step(action)
        budget = self.max_turns if self.protocol == "frontier_v2" else self._task.meta.max_steps
        used = getattr(self._env, "turn_idx", self._env.step_idx)
        terminated = bool(self._env.done and used <= budget and str(action.get("kind")) == "finished")
        truncated = bool((not terminated) and (self._env.done or used >= budget))
        if terminated or truncated or self._env.done:
            ver = await self._env.verify()
            rew = compute_rl_reward(ver, self.reward_mode)
            return obs, rew, terminated, truncated, {
                "verification": ver.model_dump(),
                "dsr": bool(ver.deployable_sr),
                "raw_goal_sr": bool(ver.raw_goal_sr),
                "apr": float(ver.assertion_pass_rate),
                "reward_mode": self.reward_mode,
            }
        return obs, 0.0, False, False, {"turns_used": used}


class AsyncMobileHarborVecEnv:
    """Async vectorized pool of MobileHarborRLEnv workers for GRPO / PPO / SkyRL rollouts."""

    def __init__(
        self,
        pages: Sequence[Any],
        *,
        mgpp_url: str = "http://127.0.0.1:3123",
        protocol: str = "frontier_v2",
        coord_mode: str = "normalized_1000",
        max_turns: int = 80,
        reward_mode: str = "authority_shaped",
    ) -> None:
        self.envs: List[MobileHarborRLEnv] = [
            MobileHarborRLEnv(
                pg,
                mgpp_url=mgpp_url,
                protocol=protocol,
                coord_mode=coord_mode,
                max_turns=max_turns,
                reward_mode=reward_mode,
            )
            for pg in pages
        ]

    @property
    def num_envs(self) -> int:
        return len(self.envs)

    async def reset(
        self, tasks: Sequence[TaskPackage]
    ) -> Tuple[List[StepObservation], List[Dict[str, Any]]]:
        assert len(tasks) == len(self.envs), f"Expected {len(self.envs)} tasks, got {len(tasks)}"
        res = await asyncio.gather(*(env.reset(t) for env, t in zip(self.envs, tasks)))
        return [r[0] for r in res], [r[1] for r in res]

    async def step(
        self, actions: Sequence[Dict[str, Any]]
    ) -> Tuple[List[StepObservation], List[float], List[bool], List[bool], List[Dict[str, Any]]]:
        assert len(actions) == len(self.envs), f"Expected {len(self.envs)} actions, got {len(actions)}"
        res = await asyncio.gather(*(env.step(a) for env, a in zip(self.envs, actions)))
        return (
            [r[0] for r in res],
            [r[1] for r in res],
            [r[2] for r in res],
            [r[3] for r in res],
            [r[4] for r in res],
        )
