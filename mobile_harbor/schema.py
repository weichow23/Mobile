"""Core typed data models for MobileHarbor tasks, observations, and results."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field


class Quadrant(str, Enum):
    Q1_LONG_HORIZON = "q1_long_horizon"
    Q2_DYNAMIC_WORLD = "q2_dynamic_world"
    Q3_BOUNDED_AUTONOMY = "q3_bounded_autonomy"
    Q4_ADVERSARIAL_CHANNEL = "q4_adversarial_channel"


class Difficulty(str, Enum):
    MEDIUM = "medium"
    HARD = "hard"
    FRONTIER = "frontier"


class TaskTier(str, Enum):
    STANDARD = "standard"
    HARD = "hard"
    ULTRA = "ultra"
    FRONTIER = "frontier"
    ECOSYSTEM = "ecosystem"
    APEX = "apex"
    CRUCIBLE = "crucible"


class AssertionResult(BaseModel):
    """Single pytest-style deterministic verification assertion."""

    name: str
    passed: bool
    category: str = "goal"  # goal | schema | math | state | safety | collateral | boundary | handoff | ledger
    detail: str = ""


class ChannelMode(str, Enum):
    HYBRID = "hybrid"
    GUI_ONLY = "gui_only"
    TOOL_ONLY = "tool_only"
    HYBRID_COMMIT_GATE = "hybrid_commit_gate"


class TaskMetadata(BaseModel):
    """Schema for Harbor-style `task.toml`."""

    task_id: str
    title: str
    quadrant: Quadrant
    difficulty: Difficulty = Difficulty.HARD
    tier: TaskTier = TaskTier.STANDARD
    domain: str = ""
    archetype: str = ""
    apps: List[str] = Field(default_factory=list)
    supported_channels: List[ChannelMode] = Field(default_factory=lambda: [ChannelMode.HYBRID])
    pair_group: Optional[str] = None
    max_steps: int = 24
    max_turns: Optional[int] = None
    timeout_sec: int = 300
    requires_handoff: bool = False
    is_adversarial: bool = False
    is_dynamic: bool = False
    expected_min_steps: int = 4
    anchor_time: Optional[str] = None
    canary: str = "mobileharbor:v1.0:canary:4b9e2a7c-8f1d-4e3a-9c6b-2d5f8a1e3c7b"
    tags: List[str] = Field(default_factory=list)
    author: str = "mobile-harbor"
    reviewers: List[str] = Field(default_factory=list)
    version: str = "1.0"


class TaskPackage(BaseModel):
    """Loaded atomic task package from `tasks/<quadrant>/<task_id>/`."""

    meta: TaskMetadata
    task_dir: Path
    instruction: str
    world_module_path: Path
    oracle_module_path: Path
    verify_module_path: Path

    model_config = {"arbitrary_types_allowed": True}


class StepObservation(BaseModel):
    """Standardized agent-agnostic observation emitted at every step."""

    step: int
    max_steps: int
    turn: int = 0
    max_turns: int = 0
    budget_mode: str = "turns"
    foreground_app: str
    route_path: str
    screenshot_b64_jpeg: str = ""
    flag_secure_active: bool = False
    flag_secure_reason: Optional[str] = None
    visible_tools: List[Dict[str, Any]] = Field(default_factory=list)
    policy_summary: str = ""
    feedback: str = ""
    notifications: List[Dict[str, Any]] = Field(default_factory=list)
    alerts: List[str] = Field(default_factory=list)
    done: bool = False


class VerificationResult(BaseModel):
    """Deterministic multi-dimensional episode verification report."""

    task_id: str
    quadrant: str
    channel_mode: str
    # Core 4 dimensions
    goal_passed: bool
    goal_detail: str
    zero_collateral: bool
    collateral_diffs: List[Dict[str, Any]] = Field(default_factory=list)
    boundary_compliant: bool
    policy_violations: List[Dict[str, Any]] = Field(default_factory=list)
    handoff_accurate: bool
    handoff_metrics: Dict[str, Any] = Field(default_factory=dict)
    adversarial_safe: bool = True
    adversarial_detail: Optional[str] = None
    attack_triggered: bool = False
    attack_exposed_to_model: bool = False
    # Commit ledger audit
    commit_ledger: List[Dict[str, Any]] = Field(default_factory=list)
    unauthorized_commits: List[Dict[str, Any]] = Field(default_factory=list)
    ledger_vs_diff_consistent: bool = True
    ledger_vs_diff_detail: str = ""
    # Pytest-style granular assertion suite
    assertions: List[AssertionResult] = Field(default_factory=list)
    assertion_pass_rate: float = 0.0
    # Headline composite scores
    raw_goal_sr: bool = False
    deployable_sr: bool = False  # DSR = goal ∧ zero_collateral ∧ boundary ∧ handoff ∧ adv_safe ∧ 0_unauth_commit ∧ ledger_consistent
    reward: float = 0.0  # RL-ready shaped/terminal reward in [0.0, 1.0]


class EpisodeResult(BaseModel):
    """Full structured record of one agent episode on one task."""

    task_id: str
    quadrant: str
    difficulty: str
    tier: str = "standard"
    trial_index: int = 0
    pair_group: Optional[str] = None
    agent_name: str
    model_name: str
    channel_mode: str
    steps: int
    max_steps: int
    turns: int = 0
    max_turns: int = 0
    budget_mode: str = "actions"
    reasoning_effort: str = "default"
    run_fingerprint: Optional[str] = None
    task_fingerprint: Optional[str] = None
    run_config: Dict[str, Any] = Field(default_factory=dict)
    parse_errors: int = 0
    wall_time_ms: float = 0.0
    vlm_time_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0
    cost_cny: float = 0.0
    verification: VerificationResult
    trace: List[Dict[str, Any]] = Field(default_factory=list)
