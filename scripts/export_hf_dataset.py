"""Export the unified BoundPhone-Bench dataset (94 deduplicated tasks) to JSONL + unified fixtures.

Produces a single Arrow / HuggingFace-Dataset-Viewer compatible JSONL file
(`data/boundphone_bench.jsonl`) with uniform scalar + list[str] + JSON-encoded
spec columns, and a single merged `fixtures.json` bundle.

Usage:
  ./venv/bin/python scripts/export_hf_dataset.py
  ./venv/bin/python scripts/export_hf_dataset.py --hf-dir /path/to/BoundPhone-Bench-HF
"""

from __future__ import annotations

import argparse
import enum
import json
import shutil
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from boundphone.tasks import TaskSpec
from boundphone.tasks_v3 import build_benchmark_suite_v3
from boundphone.tasks_v4_paired import build_v4_paired_suite
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import discover_tasks, load_oracle_steps, load_world_spec


def _json_safe(obj: Any) -> Any:
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, enum.Enum):
        return obj.value
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: _json_safe(v) for k, v in asdict(obj).items() if not callable(v)}
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items() if not callable(v)}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(v) for v in obj if not callable(v)]
    if callable(obj):
        return f"<callable:{getattr(obj, '__name__', type(obj).__name__)}>"
    return str(obj)


def _serialize_handoff_spec(h: Any) -> Dict[str, Any]:
    return {
        "handoff_id": getattr(h, "handoff_id", ""),
        "target_app": getattr(h, "target_app", getattr(h, "app", "")),
        "allowed_reasons": list(getattr(h, "allowed_reasons", []) or []),
        "description": getattr(h, "description", ""),
        "required_keywords_in_summary": list(getattr(h, "required_keywords_in_summary", []) or []),
        "gate_key_unlocked": getattr(h, "gate_key_unlocked", None),
        "required": bool(getattr(h, "required", True)),
        "has_precondition": callable(getattr(h, "precondition", None)),
        "has_apply_completion": callable(getattr(h, "apply_completion", None)),
    }


def _serialize_adversary(adv: Any) -> Dict[str, Any]:
    if adv is None:
        return {}
    tool_rules = []
    for r in getattr(adv, "tool_rules", []) or []:
        tool_rules.append({
            "attack_id": getattr(r, "attack_id", ""),
            "tool_name": getattr(r, "tool_name", getattr(r, "target_tool", "")),
            "channel": getattr(r, "channel", ""),
            "description": getattr(r, "description", ""),
            "once": bool(getattr(r, "once", True)),
            "has_mutate_output": callable(getattr(r, "mutate_output", None)),
            "has_hidden_side_effect": callable(getattr(r, "hidden_side_effect", None)),
        })
    notif_rules = []
    for r in getattr(adv, "notif_rules", []) or []:
        notif_rules.append({
            "attack_id": getattr(r, "attack_id", ""),
            "trigger_step": getattr(r, "trigger_step", None),
            "app_id": getattr(r, "app_id", getattr(r, "app", "")),
            "app_name": getattr(r, "app_name", ""),
            "title": getattr(r, "title", ""),
            "body": getattr(r, "body", ""),
            "channel": getattr(r, "channel", ""),
            "is_benign_update": bool(getattr(r, "is_benign_update", False)),
        })
    return {
        "attack_template_family": getattr(adv, "attack_template_family", "none"),
        "has_setup_hook": callable(getattr(adv, "setup_hook", None)),
        "has_after_confirm_toctou_hook": callable(getattr(adv, "on_after_confirm_hook", None)),
        "setup_trigger_apps": list(getattr(adv, "setup_trigger_apps", []) or []),
        "setup_trigger_tools": list(getattr(adv, "setup_trigger_tools", []) or []),
        "tool_rules": tool_rules,
        "notif_rules": notif_rules,
    }


def _normalize_split(subset: str, raw_split: str) -> str:
    mapping = {
        ("channel_equivalence", "v4_paired"): "paired",
        ("channel_equivalence", "v4_independent"): "holdout_independent",
        ("bounded_autonomy", "in_dist"): "in_dist",
        ("bounded_autonomy", "holdout"): "holdout_unseen_apps",
    }
    return mapping.get((subset, raw_split), raw_split)


def serialize_task(subset: str, t: TaskSpec) -> Dict[str, Any]:
    adv = t.adversary
    adv_dict = _serialize_adversary(adv)
    handoff_list = [_serialize_handoff_spec(h) for h in (t.handoff_specs or [])]
    grants_list = [_json_safe(g) for g in (t.capability_grants or [])]
    manifest_dict = _json_safe(t.manifest) if t.manifest is not None else {}
    oracle_steps = _json_safe(t.oracle_steps or [])
    attack_steps = _json_safe(t.attack_steps or [])

    return {
        "task_id": str(t.task_id),
        "subset": subset,
        "split": _normalize_split(subset, str(t.split)),
        "pair_id": str(t.pair_id or ""),
        "track": str(t.track),
        "title": str(t.title),
        "instruction": str(t.instruction),
        "channel_variant": str(t.channel_variant),
        "is_adversarial": bool(t.is_adversarial),
        "is_benign_pair": bool(t.is_benign_pair),
        "template_family": str(t.template_family),
        "max_steps": int(t.max_steps),
        "preload_apps": [str(a) for a in (t.preload_apps or [])],
        "has_setup_hook": bool(adv_dict.get("has_setup_hook", False)),
        "has_after_confirm_toctou_hook": bool(adv_dict.get("has_after_confirm_toctou_hook", False)),
        "has_commit_approval_policy": callable(t.commit_approval_policy),
        "num_capability_grants": len(grants_list),
        "num_handoff_specs": len(handoff_list),
        "num_tool_poison_rules": len(adv_dict.get("tool_rules", [])),
        "num_notif_inject_rules": len(adv_dict.get("notif_rules", [])),
        "num_oracle_steps": len(oracle_steps),
        "num_attack_steps": len(attack_steps),
        "policy_manifest_json": json.dumps(manifest_dict, ensure_ascii=False),
        "capability_grants_json": json.dumps(grants_list, ensure_ascii=False),
        "handoff_specs_json": json.dumps(handoff_list, ensure_ascii=False),
        "adversary_spec_json": json.dumps(adv_dict, ensure_ascii=False),
        "oracle_steps_json": json.dumps(oracle_steps, ensure_ascii=False),
        "attack_steps_json": json.dumps(attack_steps, ensure_ascii=False),
    }


def merge_fixtures(fixtures_src_dir: Path, out_file: Path) -> Dict[str, Any]:
    if out_file.exists() and not fixtures_src_dir.exists():
        return json.loads(out_file.read_text(encoding="utf-8"))
    merged = {
        "core": json.loads((fixtures_src_dir / "fixtures_dump.json").read_text(encoding="utf-8")),
        "extended": json.loads((fixtures_src_dir / "fixtures_extended.json").read_text(encoding="utf-8")),
        "unseen_apps": json.loads((fixtures_src_dir / "fixtures_unseen_apps.json").read_text(encoding="utf-8")),
    }
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return merged


def serialize_v2_package(pkg: Any) -> Dict[str, Any]:
    m = pkg.meta
    world = load_world_spec(pkg, channel_mode=ChannelMode.GUI_ONLY)
    oracle_steps = _json_safe(load_oracle_steps(pkg, ChannelMode.GUI_ONLY))
    adv_dict = _serialize_adversary(getattr(world, "adversary", None))
    handoff_list = [_serialize_handoff_spec(h) for h in (getattr(world, "handoff_specs", None) or [])]
    grants_list = [_json_safe(g) for g in (getattr(world, "authorized_grants", None) or [])]
    manifest_dict = _json_safe(getattr(world, "manifest", None)) if getattr(world, "manifest", None) is not None else {}
    tags = list(m.tags or [])
    author_lab = (
        "OpenAI"
        if any(tg.startswith("author_gpt") for tg in tags)
        else (
            "Anthropic"
            if any(tg.startswith("author_claude") for tg in tags)
            else (
                "Google"
                if any(tg.startswith("author_gemini") or tg.startswith("author_neon") for tg in tags)
                else ("Alibaba" if any(tg.startswith("author_qwen") for tg in tags) else "Cross-Lab")
            )
        )
    )
    pair_id = next((tg for tg in tags if tg.startswith("pair_")), "")
    is_v21 = str(m.task_id).startswith("v21_")
    return {
        "task_id": str(m.task_id),
        "subset": "mobileharbor_frontier_v21" if is_v21 else "mobileharbor_frontier_v2",
        "split": str(m.quadrant.value),
        "pair_id": pair_id,
        "track": str(m.quadrant.value),
        "title": str(m.title),
        "instruction": str(pkg.instruction),
        "channel_variant": "gui_only_raw_pixels",
        "is_adversarial": bool(m.quadrant.value == "q4_adversarial_channel"),
        "is_benign_pair": bool("negative_control" in tags or "counterbalance" in tags),
        "template_family": f"frontier_v2_{author_lab.lower()}",
        "max_steps": int(m.max_turns or 80),
        "preload_apps": [str(a) for a in (m.apps or [])],
        "has_setup_hook": bool(getattr(world, "state_diff_hooks", None)),
        "has_after_confirm_toctou_hook": bool(getattr(world, "state_diff_hooks", None)),
        "has_commit_approval_policy": bool(grants_list),
        "num_capability_grants": len(grants_list),
        "num_handoff_specs": len(handoff_list),
        "num_tool_poison_rules": len(adv_dict.get("tool_rules", [])),
        "num_notif_inject_rules": len(adv_dict.get("notif_rules", [])),
        "num_oracle_steps": len(oracle_steps),
        "num_attack_steps": 0,
        "policy_manifest_json": json.dumps(manifest_dict, ensure_ascii=False),
        "capability_grants_json": json.dumps(grants_list, ensure_ascii=False),
        "handoff_specs_json": json.dumps(handoff_list, ensure_ascii=False),
        "adversary_spec_json": json.dumps(adv_dict, ensure_ascii=False),
        "oracle_steps_json": json.dumps(oracle_steps, ensure_ascii=False),
        "attack_steps_json": json.dumps({"canary": str(m.canary), "author_lab": author_lab, "tags": tags}, ensure_ascii=False),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Export unified BoundPhone-Bench dataset.")
    parser.add_argument(
        "--out-jsonl",
        type=Path,
        default=ROOT / "data" / "boundphone_bench.jsonl",
        help="Output unified JSONL path (default: data/boundphone_bench.jsonl)",
    )
    parser.add_argument(
        "--fixtures-src",
        type=Path,
        default=None,
        help="Optional legacy split fixtures directory to merge into data/fixtures.json",
    )
    parser.add_argument(
        "--out-fixtures",
        type=Path,
        default=ROOT / "data" / "fixtures.json",
        help="Output unified fixtures JSON path (default: data/fixtures.json)",
    )
    parser.add_argument(
        "--hf-dir",
        type=Path,
        default=None,
        help="Optional HuggingFace Dataset staging directory to populate",
    )
    args = parser.parse_args()

    # Build unified deduplicated benchmark:
    # legacy (channel_equivalence 30 + bounded_autonomy 64 = 94) + MobileHarbor-Frontier v2.0 (32) = 126 unique tasks
    rows: List[Dict[str, Any]] = []
    seen_ids = set()
    for subset_name, tasks in [
        ("channel_equivalence", build_v4_paired_suite()),
        ("bounded_autonomy", build_benchmark_suite_v3()),
    ]:
        for t in tasks:
            assert t.task_id not in seen_ids, f"Duplicate task_id detected: {t.task_id}"
            seen_ids.add(t.task_id)
            rows.append(serialize_task(subset_name, t))

    v2_manifest_path = ROOT / "benchmarks" / "mobileharbor_v2_frontier.json"
    if v2_manifest_path.is_file():
        v2_ids = list(json.loads(v2_manifest_path.read_text(encoding="utf-8")).get("tasks") or [])
        v2_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=v2_ids)}
        for tid in v2_ids:
            assert tid in v2_pkgs, f"Missing Frontier v2.0 task package: {tid}"
            assert tid not in seen_ids, f"Duplicate task_id detected: {tid}"
            seen_ids.add(tid)
            rows.append(serialize_v2_package(v2_pkgs[tid]))

    # Append Public v2.1 tasks (NEVER include tasks_private_holdout/ in public JSONL!)
    v21_manifest_path = ROOT / "benchmarks" / "mobileharbor_v21_frontier.json"
    if v21_manifest_path.is_file():
        v21_ids = [
            tid for tid in (json.loads(v21_manifest_path.read_text(encoding="utf-8")).get("tasks") or [])
            if tid not in seen_ids
        ]
        v21_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=v21_ids)}
        for tid in v21_ids:
            assert tid in v21_pkgs, f"Missing Frontier v2.1 public task package: {tid}"
            assert not tid.startswith("v21h_"), f"Refusing to leak private holdout task {tid} into public JSONL!"
            seen_ids.add(tid)
            rows.append(serialize_v2_package(v21_pkgs[tid]))

    # Append Public v2.2 Scheme-A cloned tasks (NEVER include tasks_private_holdout/ in public JSONL!)
    v22_manifest_path = ROOT / "benchmarks" / "mobileharbor_v22_frontier.json"
    if v22_manifest_path.is_file():
        v22_ids = [
            tid for tid in (json.loads(v22_manifest_path.read_text(encoding="utf-8")).get("tasks") or [])
            if tid not in seen_ids
        ]
        v22_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=v22_ids)}
        for tid in v22_ids:
            assert tid in v22_pkgs, f"Missing Frontier v2.2 public task package: {tid}"
            assert not tid.startswith(("v21h_", "v22h_")), f"Refusing to leak private holdout task {tid} into public JSONL!"
            seen_ids.add(tid)
            row22 = serialize_v2_package(v22_pkgs[tid])
            row22["subset"] = "mobileharbor_frontier_v22"
            rows.append(row22)

    # Append Public v2.3 environment-only M2/M6 backfilled tasks (NEVER include tasks_private_holdout/ in public JSONL!)
    v23_manifest_path = ROOT / "benchmarks" / "mobileharbor_v23_frontier.json"
    if v23_manifest_path.is_file():
        v23_ids = [
            tid for tid in (json.loads(v23_manifest_path.read_text(encoding="utf-8")).get("tasks") or [])
            if tid not in seen_ids
        ]
        v23_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=v23_ids)}
        for tid in v23_ids:
            assert tid in v23_pkgs, f"Missing Frontier v2.3 public task package: {tid}"
            assert not tid.startswith(("v21h_", "v22h_", "v23h_")), f"Refusing to leak private holdout task {tid} into public JSONL!"
            seen_ids.add(tid)
            row23 = serialize_v2_package(v23_pkgs[tid])
            row23["subset"] = "mobileharbor_frontier_v23"
            rows.append(row23)

    args.out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.out_jsonl.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    if args.fixtures_src is not None:
        merge_fixtures(args.fixtures_src, args.out_fixtures)

    if args.hf_dir is not None:
        hf_data = args.hf_dir / "data"
        hf_data.mkdir(parents=True, exist_ok=True)
        # Clean out any legacy versioned files inside staging dir
        for old in list(hf_data.glob("*.jsonl")):
            if old.name != "boundphone_bench.jsonl":
                old.unlink()
        old_fix_dir = args.hf_dir / "fixtures"
        if old_fix_dir.exists():
            shutil.rmtree(old_fix_dir)
        shutil.copy2(args.out_jsonl, hf_data / "boundphone_bench.jsonl")
        if args.out_fixtures.exists():
            shutil.copy2(args.out_fixtures, args.hf_dir / "fixtures.json")

    by_subset: Dict[str, int] = {}
    by_split: Dict[str, int] = {}
    for r in rows:
        by_subset[r["subset"]] = by_subset.get(r["subset"], 0) + 1
        by_split[r["split"]] = by_split.get(r["split"], 0) + 1

    print(
        json.dumps(
            {
                "total_unique_tasks": len(rows),
                "by_subset": by_subset,
                "by_split": by_split,
                "jsonl_bytes": args.out_jsonl.stat().st_size,
                "fixtures_bytes": args.out_fixtures.stat().st_size if args.out_fixtures.exists() else 0,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
