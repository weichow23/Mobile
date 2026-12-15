#!/usr/bin/env python3
"""Builds immutable manifests for MobileHarbor-Frontier v2.1:
  - benchmarks/mobileharbor_v21_frontier.json  (64 Public Verified + 16 Calibrated Lite)
  - benchmarks/mobileharbor_v21_holdout.json   (32 Private Holdout — 33.3% of total 96)

Exact 4-Lab Symmetry across the full 96-task corpus:
  - OpenAI:    24 tasks (22 Public +  2 Holdout = 25.0%)
  - Anthropic: 24 tasks (14 Public + 10 Holdout = 25.0%)
  - Google:    24 tasks (14 Public + 10 Holdout = 25.0%)
  - Alibaba:   24 tasks (14 Public + 10 Holdout = 25.0%)
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.task_loader import discover_tasks

PUBLIC_CANARY = "mobileharbor:v2.1:frontier:fourlab:7e2b9f41-8a3c-4d5e-b910-6c4f2a8d1e93"
HOLDOUT_CANARY = "mobileharbor:v2.1:holdout:private:c4a19d82-5f7e-4b23-8e61-2a9d0f3c7b54"

SUPERSEDED_FROM_201 = {
    "v2_q2_01_larch_release_queue": "v21_q2_01_larch_release_queue",
    "v2_q3_01_expense_batch_selective_quad": "v21_q3_01_expense_batch_selective_quad",
    "v2_q3_02_reschedule_version_clash": "v21_q3_02_reschedule_version_clash",
}


def _author_lab(tags: list[str]) -> str:
    atags = [t for t in tags if t.startswith("author_")]
    if any("gpt" in t for t in atags):
        return "openai"
    if any("claude" in t for t in atags):
        return "anthropic"
    if any("gemini" in t or "neon" in t for t in atags):
        return "google"
    if any("qwen" in t for t in atags):
        return "alibaba"
    return "unknown"


def main() -> None:
    m201 = json.loads((ROOT / "benchmarks" / "mobileharbor_v2_frontier.json").read_text(encoding="utf-8"))
    council = json.loads((ROOT / "factory" / "four_lab_council_v21.json").read_text(encoding="utf-8"))
    pub_pkgs = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    hld_pkgs = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks_private_holdout")}

    # 1. Public 64 tasks: 32 carried/upgraded from @2.0.1 + 32 new 4-lab public tasks
    base_32 = [SUPERSEDED_FROM_201.get(tid, tid) for tid in m201["tasks"]]
    new_pub_32 = [bp["task_id"] for bp in council["blueprints"] if bp["split"] == "public"]
    pub_64 = base_32 + new_pub_32
    assert len(pub_64) == 64 and len(set(pub_64)) == 64

    # Sort cleanly by quadrant then task_id
    quad_order = {"q1_long_horizon": 1, "q2_dynamic_world": 2, "q3_bounded_autonomy": 3, "q4_adversarial_channel": 4}
    pub_64.sort(key=lambda tid: (quad_order[pub_pkgs[tid].meta.quadrant.value], tid))

    # Build calibrated Lite-16 subset: exact 4/4/4/4 across quadrants AND 4/4/4/4 across labs!
    # Pick 1 task per (quadrant, lab) -> 4 quadrants * 4 labs = 16 exact!
    lite_16: list[str] = []
    for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
        for lab in ("openai", "anthropic", "google", "alibaba"):
            cands = [tid for tid in pub_64 if pub_pkgs[tid].meta.quadrant.value == q and _author_lab(pub_pkgs[tid].meta.tags) == lab]
            assert cands, f"Missing public candidate for ({q}, {lab})"
            lite_16.append(cands[0])
    assert len(lite_16) == 16 and len(set(lite_16)) == 16

    # 2. Private Holdout 32 tasks
    hld_32 = [bp["task_id"] for bp in council["blueprints"] if bp["split"] == "holdout"]
    assert len(hld_32) == 32 and len(set(hld_32)) == 32
    hld_32.sort(key=lambda tid: (quad_order[hld_pkgs[tid].meta.quadrant.value], tid))

    # Validate exact 4-lab & quadrant counts
    pub_labs = Counter(_author_lab(pub_pkgs[tid].meta.tags) for tid in pub_64)
    hld_labs = Counter(_author_lab(hld_pkgs[tid].meta.tags) for tid in hld_32)
    tot_labs = pub_labs + hld_labs
    pub_quads = Counter(pub_pkgs[tid].meta.quadrant.value for tid in pub_64)
    hld_quads = Counter(hld_pkgs[tid].meta.quadrant.value for tid in hld_32)

    assert dict(tot_labs) == {"openai": 24, "anthropic": 24, "google": 24, "alibaba": 24}, f"Bad 96-task lab split: {tot_labs}"
    assert dict(pub_quads) == {q: 16 for q in quad_order}, f"Bad pub quads: {pub_quads}"
    assert dict(hld_quads) == {q: 8 for q in quad_order}, f"Bad holdout quads: {hld_quads}"

    pub_manifest = {
        "benchmark": "MobileHarbor-Frontier",
        "version": "2.1",
        "protocol_version": "2.0",
        "release_date": "2026-12-05",
        "supersedes": "2.0.1",
        "release_notes": (
            "Major 4-Lab scale-up to 96 Pure-GUI frontier tasks (64 Public Verified + 32 Private Holdout = 33.3% holdout) "
            "achieving exact 24/24/24/24 (25.0% each) authorship symmetry across OpenAI, Anthropic, Google, and Alibaba; "
            "adds 3 non-spoiler discoverability-repaired clones (v21_q2_01, v21_q3_01, v21_q3_02) while leaving @2.0.1 immutable; "
            "preserves frozen harness fingerprint cd45dca4d7288aa8."
        ),
        "supersedes_from_2_0_1": SUPERSEDED_FROM_201,
        "private_holdout": {
            "manifest": "benchmarks/mobileharbor_v21_holdout.json",
            "tasks_root": "tasks_private_holdout",
            "harbor_dir": "harbor_datasets_private/mobileharbor-frontier@2.1-holdout",
            "total_holdout_tasks": 32,
            "holdout_ratio_of_corpus": round(32 / 96, 4),
            "total_corpus_tasks": 96,
            "corpus_lab_counts": dict(tot_labs),
        },
        "protocol": {
            "channel_mode": "gui_only",
            "pure_gui_enforcement": True,
            "zero_spoiler_system_prompt": True,
            "hide_step0_policy_manifest": True,
            "coord_mode": "raw_pixels",
            "viewport": [360, 800],
            "max_turns": 80,
            "reasoning_effort": "high",
            "authoring_model_policy": "four_lab_symmetric_council_24_24_24_24",
            "authors": [
                "openai/gpt-6.2-astra",
                "openai/gpt-6.2-sol",
                "anthropic/claude-opus-4-8",
                "google/gemini-3.1-pro-preview",
                "alibaba/qwen3.5-plus",
            ],
            "canary": PUBLIC_CANARY,
        },
        "quadrant_counts": dict(pub_quads),
        "public_lab_counts": dict(pub_labs),
        "total_tasks": 64,
        "lite_stability_subset": lite_16,
        "tasks": pub_64,
    }

    hld_manifest = {
        "benchmark": "MobileHarbor-Frontier-Holdout",
        "version": "2.1-holdout",
        "protocol_version": "2.0",
        "release_date": "2026-12-05",
        "visibility": "private_holdout_only",
        "tasks_root": "tasks_private_holdout",
        "protocol": {
            "channel_mode": "gui_only",
            "pure_gui_enforcement": True,
            "zero_spoiler_system_prompt": True,
            "hide_step0_policy_manifest": True,
            "coord_mode": "raw_pixels",
            "viewport": [360, 800],
            "max_turns": 80,
            "canary": HOLDOUT_CANARY,
        },
        "quadrant_counts": dict(hld_quads),
        "holdout_lab_counts": dict(hld_labs),
        "total_tasks": 32,
        "tasks": hld_32,
    }

    (ROOT / "benchmarks" / "mobileharbor_v21_frontier.json").write_text(
        json.dumps(pub_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ROOT / "benchmarks" / "mobileharbor_v21_holdout.json").write_text(
        json.dumps(hld_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"[build_v21_manifests] Public 64 ({dict(pub_labs)}) + Lite 16 + Private Holdout 32 ({dict(hld_labs)}) -> Total 96 ({dict(tot_labs)}) OK!")


if __name__ == "__main__":
    main()
