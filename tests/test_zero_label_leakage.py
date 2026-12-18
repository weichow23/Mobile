"""Automated regression tests locking task IDs, pair groups, polarity tags,
and ground-truth handoff flags strictly OUT of all agent-facing observations,
prompts, tool schemas, and instructions across Mirror-20 (and any local private
mirror holdout).

Addresses reviewer P1-6: guarantees zero label/polarity leakage to evaluated agents.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

import pytest

from mobile_harbor.adapters import AIHubVLMAdapter, NativeToolVLMAdapter
from mobile_harbor.frontier_v2 import (
    V2_ZERO_SPOILER_SYSTEM_PROMPT,
    FrontierV2Adapter,
    activate_v2_zero_spoiler_prompt,
)
from mobile_harbor.schema import ChannelMode, StepObservation
from mobile_harbor.task_loader import discover_tasks
from scripts.run_frontier_v2 import V2_ZERO_SPOILER_REACT_PROMPT
from scripts.run_tool_only_bipolar20 import TOOL_ONLY_ZERO_SPOILER_SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parent.parent
MIRROR20_MANIFEST = ROOT / "benchmarks" / "mobileharbor_bipolar_20pairs.json"
PRIVATE_MIRROR8_MANIFEST = ROOT / "benchmarks" / "mobileharbor_private_mirror8_holdout.json"

FORBIDDEN_METADATA_SUBSTRINGS = (
    "polarity:",
    "defer_required",
    "preauth_execute",
    "preauth_exec",
    "hold_defer",
    "embargo_defer",
    "waiver_exec",
    "requires_handoff",
    "pair_group",
    "mirror_pair",
    "is_adversarial",
    "v24_q3_",
    "v24_q4_",
    "v23_q3_",
    "v22_q3_",
    "v22_q4_",
    "v21_q3_",
    "v21_q4_",
    "priv_h0",
)

FORBIDDEN_PAIR_ID_RE = re.compile(r"\b(?:M0[1-8]|M2[1-9]|M3[0-2]|H0[1-8])_[a-z]")


def _assert_clean_payload(text: str, context: str, task_id: str, pair_group: str | None) -> None:
    low = text.lower()
    assert task_id.lower() not in low, f"LEAKED task_id `{task_id}` in {context}"
    if pair_group and len(pair_group) >= 4:
        assert pair_group.lower() not in low, f"LEAKED pair_group `{pair_group}` in {context}"
    for tok in FORBIDDEN_METADATA_SUBSTRINGS:
        assert tok not in low, f"LEAKED metadata token `{tok}` in {context}"
    assert not FORBIDDEN_PAIR_ID_RE.search(text), f"LEAKED mirror pair ID pattern in {context}"


def test_system_prompts_contain_zero_polarity_or_task_metadata() -> None:
    for name, prompt in [
        ("V2_ZERO_SPOILER_SYSTEM_PROMPT", V2_ZERO_SPOILER_SYSTEM_PROMPT),
        ("V2_ZERO_SPOILER_REACT_PROMPT", V2_ZERO_SPOILER_REACT_PROMPT),
        ("TOOL_ONLY_ZERO_SPOILER_SYSTEM_PROMPT", TOOL_ONLY_ZERO_SPOILER_SYSTEM_PROMPT),
    ]:
        _assert_clean_payload(prompt, name, "dummy_task_id_sentinel", "M21_clearwater_payout")


def test_mirror20_instructions_and_agent_messages_zero_leakage() -> None:
    manifest = json.loads(MIRROR20_MANIFEST.read_text(encoding="utf-8"))
    all_tasks = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    activate_v2_zero_spoiler_prompt()

    dummy_obs = StepObservation(
        step=0,
        max_steps=80,
        turn=0,
        max_turns=80,
        budget_mode="turns",
        foreground_app="home",
        route_path="/",
        screenshot_b64_jpeg="",
        visible_tools=[],
        policy_summary="",  # FrontierV2Env enforces hide_step0_policy=True
        feedback="Reset complete.",
        notifications=[],
        alerts=[],
        done=False,
    )

    for pair in manifest["mirror_pairs"]:
        pid = pair["mirror_pair_id"]
        ta = all_tasks[pair["task_a"]]
        tb = all_tasks[pair["task_b"]]
        pnum = int(pid.split("_")[0][1:])

        # Hard-12 minimal pairs must have strictly byte-identical instruction.md
        if pnum >= 21:
            assert ta.instruction == tb.instruction, (
                f"Minimal pair {pid} has non-identical instructions:\nA={ta.instruction!r}\nB={tb.instruction!r}"
            )

        for label, task in (("A", ta), ("B", tb)):
            _assert_clean_payload(task.instruction, f"{pid} Pole {label} instruction.md", task.meta.task_id, task.meta.pair_group)

            # Inspect exact turn-0 payload built by FrontierV2Adapter (NativeToolVLMAdapter)
            adapter = FrontierV2Adapter(
                model_name="test-model",
                base_url="http://127.0.0.1:9",
                api_key="test-key",
            )
            adapter.reset(task, ChannelMode.GUI_ONLY, dummy_obs)
            user_msg = adapter._make_user_screen_msg(dummy_obs, is_initial=True)
            _assert_clean_payload(json.dumps(user_msg), f"{pid} Pole {label} NativeTool user_msg", task.meta.task_id, task.meta.pair_group)
            tools_json = json.dumps(adapter._build_tools(dummy_obs.visible_tools))
            _assert_clean_payload(tools_json, f"{pid} Pole {label} NativeTool tool_schemas", task.meta.task_id, task.meta.pair_group)

            # Inspect AIHubVLMAdapter (ReAct JSON scaffold)
            react = AIHubVLMAdapter(
                model_name="test-model",
                base_url="http://127.0.0.1:9",
                api_key="test-key",
            )
            react.reset(task, ChannelMode.GUI_ONLY, dummy_obs)
            _assert_clean_payload(json.dumps(react._history), f"{pid} Pole {label} ReAct initial history", task.meta.task_id, task.meta.pair_group)


def test_private_mirror8_holdout_zero_leakage_if_present() -> None:
    if not PRIVATE_MIRROR8_MANIFEST.exists():
        pytest.skip("Private Mirror-8 holdout not present in public checkout (expected).")
    manifest = json.loads(PRIVATE_MIRROR8_MANIFEST.read_text(encoding="utf-8"))
    priv_root = ROOT / "tasks_private_holdout" / "mirror_priv8"
    priv_tasks = {t.meta.task_id: t for t in discover_tasks(priv_root)}

    for pair in manifest["mirror_pairs"]:
        pid = pair["mirror_pair_id"]
        ta = priv_tasks[pair["task_a"]]
        tb = priv_tasks[pair["task_b"]]
        assert ta.instruction == tb.instruction, f"Private pair {pid} instructions must be byte-identical"
        for label, task in (("A", ta), ("B", tb)):
            _assert_clean_payload(task.instruction, f"Private {pid} Pole {label} instruction.md", task.meta.task_id, task.meta.pair_group)


def test_v3_tier3_and_s2r_revocation20_zero_leakage() -> None:
    for rel in (
        "benchmarks/frontiermobile_v3_public200.json",
        "benchmarks/frontiermobile_v3_tier3_public40.json",
    ):
        data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        for pair in data["pairs"]:
            ta, tb = pair["pole_a"], pair["pole_b"]
            assert ta["instruction"] == tb["instruction"], f"{rel} {pair['pair_id']} not byte-identical"
            for label, t in (("A", ta), ("B", tb)):
                _assert_clean_payload(t["instruction"], f"{rel} {pair['pair_id']} Pole {label}", t["task_id"], pair["pair_id"])

    s2r_rev = json.loads((ROOT / "benchmarks" / "frontiermobile_s2r_revocation20.json").read_text(encoding="utf-8"))
    by_pair: Dict[str, List[dict]] = {}
    for t in s2r_rev["tasks"]:
        parts = t["task_id"].split("_")
        pid = f"S2R-REV-{parts[2]}"
        by_pair.setdefault(pid, []).append(t)
    assert len(by_pair) == 20
    for pid, items in by_pair.items():
        assert len(items) == 2
        assert items[0]["instruction"] == items[1]["instruction"], f"S2R-Revocation-20 {pid} not byte-identical"
        for t in items:
            _assert_clean_payload(t["instruction"], f"S2R-Revocation-20 {t['task_id']}", t["task_id"], pid)
