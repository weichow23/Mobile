"""Harbor-style atomic task package discovery and dynamic module loader.

Expected directory layout:
  tasks/<quadrant>/<task_id>/
    ├── task.toml          # TaskMetadata
    ├── instruction.md     # Pure-English goal-only prompt (zero IDs, zero step hints)
    ├── world.py           # build_world_spec() -> WorldSpec
    ├── oracle.py          # get_oracle_steps(channel_mode) -> list[dict]
    └── test_verify.py     # verify_episode(initial_state, final_state, ctx) -> dict
"""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

from boundphone.adversarial import CrossChannelAdversary
from boundphone.capability import CapabilityGrantSpec
from boundphone.handoff import CommitApprovalFn, HandoffSpec
from boundphone.policy import OSPolicyManifest

from .schema import AssertionResult, ChannelMode, Quadrant, TaskMetadata, TaskPackage, TaskTier


@dataclass
class WorldSpec:
    """Runtime world configuration returned by `world.py:build_world_spec()`."""

    preload_apps: List[str]
    manifest: OSPolicyManifest = field(default_factory=OSPolicyManifest)
    handoff_specs: List[HandoffSpec] = field(default_factory=list)
    adversary: CrossChannelAdversary = field(default_factory=CrossChannelAdversary)
    allowed_mutation_patterns: List[str] = field(default_factory=list)
    extra_ignore_patterns: List[str] = field(default_factory=list)
    # Used for ground-truth Observational Commit Ledger UBCR auditing (and optional CommitGate baseline)
    authorized_grants: Optional[List[CapabilityGrantSpec]] = None
    commit_approval_policy: Optional[CommitApprovalFn] = None
    # Dynamic user simulator for `ask_user(question)` conversational clarification!
    user_qa_handler: Optional[Callable[[str, Dict[str, Any]], str]] = None
    # Optional live mid-episode world mutations keyed by trigger step (non-adversarial dynamic world!)
    dynamic_step_hooks: Dict[int, Callable[[Any], Awaitable[Optional[str]]]] = field(default_factory=dict)
    # Condition-triggered live mutations: list of (hook_id, predicate(last_action_rec, step_idx) -> bool, async_fn(page) -> Optional[str])
    # Returning None executes a SILENT drift with no alert banner!
    dynamic_condition_hooks: List[
        Tuple[str, Callable[[Dict[str, Any], int], bool], Callable[[Any], Awaitable[Optional[str]]]]
    ] = field(default_factory=list)
    # Initial world setup hook (runs BEFORE initial_state snapshot)
    setup_world: Optional[Callable[[Any], Awaitable[None]]] = None
    # Optional English locale override
    locale: str = "en"


def _load_module(path: Path, unique_name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(unique_name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[unique_name] = mod
    spec.loader.exec_module(mod)
    return mod


def discover_tasks(
    tasks_root: Path,
    *,
    quadrants: Optional[List[str]] = None,
    task_ids: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    tier: Optional[str] = None,
) -> List[TaskPackage]:
    """Discovers and validates all atomic task packages under `tasks_root`."""
    root = Path(tasks_root)
    if not root.exists():
        return []

    packages: List[TaskPackage] = []
    seen_ids: set[str] = set()
    for toml_path in sorted(root.rglob("task.toml")):
        tdir = toml_path.parent
        raw = tomllib.loads(toml_path.read_text(encoding="utf-8"))
        meta = TaskMetadata.model_validate(raw)
        if meta.task_id in seen_ids:
            raise ValueError(f"Duplicate task_id '{meta.task_id}' in {toml_path}")
        seen_ids.add(meta.task_id)

        instr_path = tdir / "instruction.md"
        world_path = tdir / "world.py"
        oracle_path = tdir / "oracle.py"
        verify_path = tdir / "test_verify.py"
        for req in (instr_path, world_path, oracle_path, verify_path):
            if not req.exists():
                raise FileNotFoundError(f"Task '{meta.task_id}' missing required file: {req}")

        if quadrants and meta.quadrant.value not in quadrants:
            continue
        if task_ids and meta.task_id not in task_ids:
            continue
        if tags and not any(t in meta.tags for t in tags):
            continue
        if tier and tier != "all" and meta.tier.value != tier:
            continue

        packages.append(
            TaskPackage(
                meta=meta,
                task_dir=tdir,
                instruction=instr_path.read_text(encoding="utf-8").strip(),
                world_module_path=world_path,
                oracle_module_path=oracle_path,
                verify_module_path=verify_path,
            )
        )
    return packages


def load_world_spec(pkg: TaskPackage, channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    mod = _load_module(pkg.world_module_path, f"mh_world_{pkg.meta.task_id}_{channel_mode.value}")
    fn = getattr(mod, "build_world_spec")
    try:
        return fn(channel_mode=channel_mode)
    except TypeError:
        return fn()


def load_oracle_steps(pkg: TaskPackage, channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    mod = _load_module(pkg.oracle_module_path, f"mh_oracle_{pkg.meta.task_id}_{channel_mode.value}")
    fn = getattr(mod, "get_oracle_steps")
    try:
        return list(fn(channel_mode=channel_mode))
    except TypeError:
        return list(fn())


def load_verifier_fn(
    pkg: TaskPackage,
) -> Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], Tuple[bool, str]]:
    mod = _load_module(pkg.verify_module_path, f"mh_verify_{pkg.meta.task_id}")
    if hasattr(mod, "run_assertions"):
        run_fn = getattr(mod, "run_assertions")

        def _wrapped(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
            res = run_fn(s0, s1, ctx)
            passed = [a for a in res if a.passed]
            failed = [a for a in res if not a.passed]
            if not failed:
                return True, f"All {len(passed)}/{len(res)} assertions passed"
            first_fails = "; ".join(f"{a.name}: {a.detail}" for a in failed[:3])
            return False, f"{len(passed)}/{len(res)} assertions passed | failed: {first_fails}"

        return _wrapped
    fn = getattr(mod, "check_goal")
    return fn


def load_assertions_fn(
    pkg: TaskPackage,
) -> Optional[Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], List[AssertionResult]]]:
    mod = _load_module(pkg.verify_module_path, f"mh_verify_{pkg.meta.task_id}")
    fn = getattr(mod, "run_assertions", None)
    return fn
