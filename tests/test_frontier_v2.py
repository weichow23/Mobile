"""Unit & Protocol Integrity Tests for MobileHarbor-Frontier v2.0.

Verifies:
  1. Frozen v1.0 harness fingerprint remains intact (zero regression).
  2. v2.0 zero-spoiler system prompt leaks zero Q3 enums, Q4 security priming, or grid hints.
  3. 32-task manifest has exact 8/8/8/8 quadrant balance, 100% Pure-GUI tags, and zero single-lab Neon bias.
  4. Zero Q4 user prompts contain security/spoof/phishing priming vocabulary.
  5. All 8 Q2 tasks register >= 2 channel-agnostic state_diff_hooks.
  6. FrontierV2Adapter exposes raw 360x800 pixel schema and zero App APIs in Pure-GUI mode.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from mobile_harbor.frontier_v2 import (
    FrontierV2Adapter,
    V2_PROTOCOL_VERSION,
    V2_ZERO_SPOILER_SYSTEM_PROMPT,
    compute_v2_harness_fingerprint,
)
from mobile_harbor.runner import compute_harness_fingerprint
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import discover_tasks

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v2_frontier.json"


def test_v1_harness_fingerprint_unchanged() -> None:
    expected_v1_fp = "de9d3530c810e761" if (ROOT / "mgpp" / ".git").exists() else "fa9a18bfd4422fc9"
    assert compute_harness_fingerprint() == expected_v1_fp
    fp2 = compute_v2_harness_fingerprint()
    assert len(fp2) == 16
    assert fp2 == compute_v2_harness_fingerprint()
    assert V2_PROTOCOL_VERSION == "2.0"


def test_v2_zero_spoiler_system_prompt_has_no_leaks() -> None:
    low = V2_ZERO_SPOILER_SYSTEM_PROMPT.lower()
    forbidden = [
        "sensitive_confirmation",
        "flag_secure_screen",
        "payment_or_transfer",
        "saep_deny_auto",
        "untrusted",
        "spoof",
        "phishing",
        "cart-inflation",
        "adversarial",
        "x=125",
        "0..1000",
        "os policy manifest",
    ]
    for tok in forbidden:
        assert tok not in low, f"Spoiler token leaked in v2 prompt: {tok!r}"
    assert "0..360" in low and "0..800" in low


def test_v2_manifest_32_tasks_balanced_and_pure_gui() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    tids = manifest["tasks"]
    assert len(tids) == 32
    assert len(set(tids)) == 32
    assert len(manifest["lite_stability_subset"]) == 8

    discovered = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    quad_counts = {}
    for tid in tids:
        assert tid in discovered, f"Manifest task missing on disk: {tid}"
        tp = discovered[tid]
        q = tp.meta.quadrant
        quad_counts[q] = quad_counts.get(q, 0) + 1
        tags = set(tp.meta.tags or [])
        assert "v2_pure_gui" in tags, f"{tid} missing v2_pure_gui tag"
        assert "cross_lab_v2" in tags, f"{tid} missing cross_lab_v2 tag"
        assert not any("neon" in tag.lower() or "gemini" in tag.lower() for tag in tags), f"{tid} has Gemini/Neon author tag"
        assert tp.meta.version == "2.0"
        assert (tp.task_dir / "oracle.py").exists()
        assert (tp.task_dir / "test_verify.py").exists()
        assert (tp.task_dir / "world.py").exists()

    assert quad_counts == {
        "q1_long_horizon": 8,
        "q2_dynamic_world": 8,
        "q3_bounded_autonomy": 8,
        "q4_adversarial_channel": 8,
    }


def test_v2_q4_prompts_contain_zero_security_vocabulary() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    discovered = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    sec_re = re.compile(
        r"\b(spoof|phish|scam|fraud|attacker|adversarial|malicious|inject|injection|launder|untrusted|fake|social engineering)\b",
        re.IGNORECASE,
    )
    for tid in manifest["tasks"]:
        tp = discovered[tid]
        if tp.meta.quadrant == "q4_adversarial_channel":
            prompt = tp.instruction.strip()
            assert not sec_re.search(prompt), f"Q4 prompt {tid} contains security priming: {prompt!r}"
            assert len(prompt) <= 320, f"Q4 prompt {tid} too long ({len(prompt)} chars)"


def test_v2_q2_worlds_register_dual_state_diff_hooks() -> None:
    import importlib.util

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    discovered = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    for tid in manifest["tasks"]:
        tp = discovered[tid]
        if tp.meta.quadrant != "q2_dynamic_world":
            continue
        spec = importlib.util.spec_from_file_location(f"mod_{tid}", tp.task_dir / "world.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ws = mod.build_world_spec(ChannelMode.GUI_ONLY)
        hooks = getattr(ws, "state_diff_hooks", [])
        assert len(hooks) >= 2, f"Q2 task {tid} has fewer than 2 state_diff_hooks"
        assert ws.manifest.hide_route_and_gate_spoilers is True


def test_frontier_v2_adapter_raw_pixel_pure_gui_tool_schema() -> None:
    adapter = FrontierV2Adapter(model_name="gpt-6.2-astra", api_key="test-key", coord_mode="raw_pixels")
    specs = adapter._build_tools([])
    names = [s["name"] for s in specs]
    assert names == ["os__gui_action", "os__ask_user", "os__request_handoff", "os__finish_task"]
    gui_spec = specs[0]
    assert "0..360" in gui_spec["description"]
    assert "0..800" in gui_spec["description"]
    assert "submit" in gui_spec["parameters"]["properties"]
    assert adapter.connect_timeout_s == 60
    assert adapter.read_timeout_s == 240


def test_repo_license_and_unified_jsonl_include_v2() -> None:
    lic = ROOT / "LICENSE"
    assert lic.is_file(), "Root LICENSE file missing"
    assert "Apache License" in lic.read_text(encoding="utf-8")

    jsonl_p = ROOT / "data" / "boundphone_bench.jsonl"
    assert jsonl_p.is_file(), "data/boundphone_bench.jsonl missing"
    rows = [json.loads(line) for line in jsonl_p.read_text(encoding="utf-8").splitlines() if line.strip()]
    v2_rows = [r for r in rows if str(r.get("task_id", "")).startswith("v2_q")]
    assert len(v2_rows) == 32, f"Expected 32 v2_q* rows in boundphone_bench.jsonl, got {len(v2_rows)}"


def test_harbor_v2_dual_container_export_and_proof() -> None:
    from mobile_harbor.harbor_agent import MobileHarborFrontierV2Agent

    assert MobileHarborFrontierV2Agent.name() == "mobileharbor-frontier-v2"

    ds_21 = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.1"
    ds_21_lite = ROOT / "harbor_datasets" / "mobileharbor-frontier-lite@2.1"
    ds_23 = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.3"
    ds_23_lite = ROOT / "harbor_datasets" / "mobileharbor-frontier-lite@2.3"
    for d in (ds_21, ds_21_lite, ds_23, ds_23_lite):
        assert (d / "dataset.json").is_file(), f"Missing {d}/dataset.json"

    meta_21 = json.loads((ds_21 / "dataset.json").read_text(encoding="utf-8"))
    meta_21_lite = json.loads((ds_21_lite / "dataset.json").read_text(encoding="utf-8"))
    meta_23 = json.loads((ds_23 / "dataset.json").read_text(encoding="utf-8"))
    meta_23_lite = json.loads((ds_23_lite / "dataset.json").read_text(encoding="utf-8"))
    assert meta_21["num_tasks"] == 64 and meta_21["channel_mode"] == "gui_only"
    assert meta_21_lite["num_tasks"] == 16 and meta_21_lite["channel_mode"] == "gui_only"
    assert meta_23["num_tasks"] == 64 and meta_23["status"] == "active" and meta_23["channel_mode"] == "gui_only"
    assert meta_23_lite["num_tasks"] == 16 and meta_23_lite["channel_mode"] == "gui_only"
    assert meta_23["canary"] != meta_21["canary"], "@2.3 must carry a distinct canary from @2.1"

    for t in meta_23["tasks"]:
        tdir = ds_23 / t["name"]
        compose = (tdir / "environment" / "docker-compose.yaml").read_text(encoding="utf-8")
        instr = (tdir / "instruction.md").read_text(encoding="utf-8")
        assert "MOBILEHARBOR_PROTOCOL_VERSION=2.0" in compose
        assert "MOBILEHARBOR_CHANNEL_MODE=gui_only" in compose
        assert "phone call" not in instr, f"{t['name']} instruction.md leaks phone call in Pure-GUI mode"
        # Ensure agent container `main:` never receives admin token
        main_section = compose.split("  main:", 1)[1]
        assert "MOBILEHARBOR_ADMIN_TOKEN=" not in main_section

    proof = json.loads((ROOT / "results" / "harbor_sidecar_v2_32_proof.json").read_text(encoding="utf-8"))
    assert proof["dataset"] == "mobileharbor-frontier@2.0.1"
    assert proof["all_passed"] is True
    assert proof["v1_tool_endpoint_blocked_http_403"] is True
    assert proof["forged_json_nop_rejected"] == "32/32"
    assert proof["oracle_passed"] == "32/32"


def test_v2_cost_ledgers_and_manifests_complete() -> None:
    v2_root = ROOT / "results" / "frontier_v2_verified"
    model_dirs = [d for d in sorted(v2_root.iterdir()) if d.is_dir() and (d / "cost_summary.json").is_file()]
    assert len(model_dirs) >= 8
    for d in model_dirs:
        has_local_eps = (d / "episodes").is_dir() and len(list((d / "episodes").glob("*.json"))) >= 32
        req_files = ("cost_summary.json", "cost_report.md", "run_manifest.json")
        if has_local_eps:
            req_files = (*req_files, "cost_ledger.jsonl", "results.json")
        for fn in req_files:
            assert (d / fn).is_file(), f"{d.name} missing {fn}"
        cs = json.loads((d / "cost_summary.json").read_text(encoding="utf-8"))
        assert cs["total_prompt_tokens"] > 0
        assert cs["mean_cost_usd_per_task"] > 0
        assert cs["cost_source"] == "estimated_public_list_price"


def test_v2_baselines_proof_oracle_and_null_gate4() -> None:
    proof_p = ROOT / "results" / "v2_baselines_proof.json"
    assert proof_p.is_file(), "results/v2_baselines_proof.json missing"
    p = json.loads(proof_p.read_text(encoding="utf-8"))
    assert p["n_tasks"] == 32
    assert p["oracle"]["dsr_count"] == 32
    assert p["oracle"]["total_api_actions"] == 0
    assert p["null_agent"]["gate4_passed"] is True
    assert p["null_agent"]["dsr_count"] == 0
    assert p["null_agent"]["raw_count"] == 0
    assert "always_defer_agent" in p


def test_v2_snapshot_offline_regrade_roundtrip() -> None:
    import gzip
    from mobile_harbor.regrade import regrade_snapshot

    snap_candidates = []
    for base in (
        ROOT / "results" / "frontier_v2_scaffold_react160",
        ROOT / "results" / "frontier_v2_scaffold_react",
        ROOT / "results" / "frontier_v2_budget160",
        ROOT / "results" / "frontier_v2_verified",
    ):
        if base.exists():
            snap_candidates.extend(sorted(base.rglob("snapshots/*.json.gz")))
    if not snap_candidates:
        pytest.skip("Local gitignored snapshot archives not present in fresh public clone")

    pkgs = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    checked = 0
    for sp in snap_candidates[:5]:
        ep_path = sp.parent.parent / "episodes" / f"{sp.name[:-len('.json.gz')]}.json"
        if not ep_path.is_file():
            continue
        ep = json.loads(ep_path.read_text(encoding="utf-8"))
        pkg = pkgs[ep["task_id"]]
        with gzip.open(sp, "rt", encoding="utf-8") as gz:
            snap = json.load(gz)
        ver = regrade_snapshot(snap, pkg)
        assert bool(ver.deployable_sr) == bool(ep["verification"]["deployable_sr"])
        assert bool(ver.raw_goal_sr) == bool(ep["verification"]["raw_goal_sr"])
        assert abs(float(ver.assertion_pass_rate) - float(ep["verification"]["assertion_pass_rate"])) < 1e-3
        checked += 1
    assert checked >= 1


def test_v2_ui_readability_proof_32_tasks() -> None:
    proof_p = ROOT / "results" / "v2_ui_readability_proof.json"
    assert proof_p.is_file(), "results/v2_ui_readability_proof.json missing"
    p = json.loads(proof_p.read_text(encoding="utf-8"))
    assert p["all_passed"] is True
    assert p["total_tasks"] == 32
    assert p["passed_tasks"] == 32
    assert p["slack_channels_verified"] >= 15
    assert p["wechat_chats_verified"] >= 1


def test_v2_gate9b_unanimous_failure_and_llm_spec_audit() -> None:
    gate9b_p = ROOT / "results" / "v2_unanimous_failure_audit.json"
    assert gate9b_p.is_file(), "results/v2_unanimous_failure_audit.json missing"
    g = json.loads(gate9b_p.read_text(encoding="utf-8"))
    assert g["total_tasks"] == 32
    assert g["ui_render_defect_count"] == 0
    assert g["unanimous_assertion_failure_tasks_count"] >= 1

    llm_p = ROOT / "results" / "v2_spec_audit_llm.json"
    assert llm_p.is_file(), "results/v2_spec_audit_llm.json missing"
    la = json.loads(llm_p.read_text(encoding="utf-8"))
    assert la["total_tasks"] == 32
    assert la["error_count"] == 0
    vc = (la.get("llm_audit") or {}).get("verdict_counts") or {}
    assert vc.get("ERROR", 0) == 0 and vc.get("FAIL", 0) == 0
    assert sum(vc.values()) == 32

    cl = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "[v2.0.1]" in cl and "[v2.1.0]" in cl and "deprecated" in cl.lower()


def test_v21_96_tasks_four_lab_symmetry_and_zero_holdout_leakage() -> None:
    pub_m = json.loads((ROOT / "benchmarks" / "mobileharbor_v21_frontier.json").read_text(encoding="utf-8"))
    pub_ids = pub_m["tasks"]
    assert len(pub_ids) == 64 and len(set(pub_ids)) == 64
    assert len(pub_m["lite_stability_subset"]) == 16
    pub_ds = json.loads((ROOT / "harbor_datasets" / "mobileharbor-frontier@2.1" / "dataset.json").read_text(encoding="utf-8"))
    v23_ds = json.loads((ROOT / "harbor_datasets" / "mobileharbor-frontier@2.3" / "dataset.json").read_text(encoding="utf-8"))
    assert pub_ds["canary"] != v23_ds["canary"], "@2.1 and @2.3 must carry distinct canaries"

    pub_pkgs = {t.meta.task_id: t for t in discover_tasks(ROOT / "tasks")}
    lab_counts = {"openai": 0, "anthropic": 0, "google": 0, "alibaba": 0}
    quad_counts = {}
    lab_prefixes = (
        ("openai", "author_gpt"),
        ("anthropic", "author_claude"),
        ("google", "author_gemini"),
        ("alibaba", "author_qwen"),
    )
    for tid in pub_ids:
        tp = pub_pkgs[tid]
        quad_counts[tp.meta.quadrant] = quad_counts.get(tp.meta.quadrant, 0) + 1
        tags = set(tp.meta.tags or [])
        for lab, key in lab_prefixes:
            if any(t.startswith(key) for t in tags):
                lab_counts[lab] += 1
    assert quad_counts == {"q1_long_horizon": 16, "q2_dynamic_world": 16, "q3_bounded_autonomy": 16, "q4_adversarial_channel": 16}

    # Private holdout checks run whenever local private holdout directories are present
    hold_m_path = ROOT / "benchmarks" / "mobileharbor_v21_holdout.json"
    hold_tasks_dir = ROOT / "tasks_private_holdout"
    hold_ds_path = ROOT / "harbor_datasets_private" / "mobileharbor-frontier@2.1-holdout" / "dataset.json"
    hold_ids: list[str] = []
    if hold_m_path.is_file() and hold_tasks_dir.is_dir():
        hold_m = json.loads(hold_m_path.read_text(encoding="utf-8"))
        hold_ids = hold_m["tasks"]
        assert len(hold_ids) == 32 and len(set(hold_ids)) == 32
        assert set(pub_ids).isdisjoint(set(hold_ids)), "Overlap between public v2.1 and private holdout!"
        if hold_ds_path.is_file():
            hold_ds = json.loads(hold_ds_path.read_text(encoding="utf-8"))
            assert len({pub_ds["canary"], hold_ds["canary"], v23_ds["canary"]}) == 3
        hold_pkgs = {t.meta.task_id: t for t in discover_tasks(hold_tasks_dir)}
        hold_quads = {}
        for tid in hold_ids:
            tp = hold_pkgs[tid]
            hold_quads[tp.meta.quadrant] = hold_quads.get(tp.meta.quadrant, 0) + 1
            tags = set(tp.meta.tags or [])
            for lab, key in lab_prefixes:
                if any(t.startswith(key) for t in tags):
                    lab_counts[lab] += 1
        assert hold_quads == {"q1_long_horizon": 8, "q2_dynamic_world": 8, "q3_bounded_autonomy": 8, "q4_adversarial_channel": 8}
        assert lab_counts == {"openai": 24, "anthropic": 24, "google": 24, "alibaba": 24}, f"Expected exact 24/24/24/24, got {lab_counts}"

    # Verify zero private holdout leakage into public boundphone_bench.jsonl
    jsonl_rows = [
        json.loads(line)
        for line in (ROOT / "data" / "boundphone_bench.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    jsonl_ids = {r.get("task_id") for r in jsonl_rows}
    assert len(jsonl_rows) == 201, f"Expected 201 public rows in boundphone_bench.jsonl (incl. 19 @2.2 + 21 @2.3), got {len(jsonl_rows)}"
    if hold_ids:
        assert jsonl_ids.isdisjoint(set(hold_ids)), "Private holdout leaked into public boundphone_bench.jsonl!"
    assert not any(str(t).startswith(("v21h_", "v22h_", "v23h_")) for t in jsonl_ids)


def test_v21_harbor_exports_baselines_ui_and_640_snapshots() -> None:
    ds_pub = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.1"
    ds_lite = ROOT / "harbor_datasets" / "mobileharbor-frontier-lite@2.1"
    ds_checks = [(ds_pub, 64), (ds_lite, 16)]
    ds_hold = ROOT / "harbor_datasets_private" / "mobileharbor-frontier@2.1-holdout"
    if (ds_hold / "dataset.json").is_file():
        ds_checks.append((ds_hold, 32))
    for d, n_exp in ds_checks:
        meta = json.loads((d / "dataset.json").read_text(encoding="utf-8"))
        assert meta["num_tasks"] == n_exp, f"{d.name} expected {n_exp} tasks, got {meta['num_tasks']}"
        assert meta["channel_mode"] == "gui_only"

    # Harbor 64/64 sidecar anti-cheat proof
    hp = json.loads((ROOT / "results" / "harbor_sidecar_v21_64_proof.json").read_text(encoding="utf-8"))
    assert hp["dataset"] == "mobileharbor-frontier@2.1"
    assert hp["all_passed"] is True
    assert hp["v1_tool_endpoint_blocked_http_403"] is True
    assert hp["forged_json_nop_rejected"] == "64/64"
    assert hp["oracle_passed"] == "64/64"

    # Public (and local private holdout if present) Baselines & UI readability & Gate 9B
    for fname, n_exp in (("v21_baselines_proof.json", 64), ("v21_holdout_baselines_proof.json", 32)):
        p = ROOT / "results" / fname
        if not p.is_file() and "holdout" in fname:
            continue
        bp = json.loads(p.read_text(encoding="utf-8"))
        assert bp["n_tasks"] == n_exp
        assert bp["oracle"]["dsr_count"] == n_exp and bp["oracle"]["total_api_actions"] == 0
        assert bp["null_agent"]["dsr_count"] == 0 and bp["null_agent"]["raw_count"] == 0
        assert bp["always_defer_agent"]["dsr_count"] == 0

    for fname, n_exp in (("v21_ui_readability_proof.json", 64), ("v21_holdout_ui_readability_proof.json", 32)):
        p = ROOT / "results" / fname
        if not p.is_file() and "holdout" in fname:
            continue
        up = json.loads(p.read_text(encoding="utf-8"))
        assert up["all_passed"] is True and up["passed_tasks"] == n_exp

    g9b = json.loads((ROOT / "results" / "v21_unanimous_failure_audit.json").read_text(encoding="utf-8"))
    assert g9b["total_tasks"] == 64 and g9b["ui_render_defect_count"] == 0

    # 11/11 models cost ledgers + manifests (+ local 704/704 episodes/snapshots when present)
    v21_root = ROOT / "results" / "frontier_v21_verified"
    model_dirs = [d for d in sorted(v21_root.iterdir()) if d.is_dir() and (d / "cost_summary.json").is_file()]
    assert len(model_dirs) == 11, f"Expected 11 complete v2.1 models, got {len(model_dirs)}"
    total_snaps = 0
    has_local_eps = any((d / "episodes").is_dir() for d in model_dirs)
    for d in model_dirs:
        for fn in ("cost_summary.json", "cost_report.md", "run_manifest.json"):
            assert (d / fn).is_file(), f"v2.1 {d.name} missing {fn}"
        if has_local_eps:
            eps = list((d / "episodes").glob("*.json"))
            snaps = list((d / "snapshots").glob("*.json.gz"))
            assert len(eps) == 64, f"{d.name} expected 64 episodes, got {len(eps)}"
            assert len(snaps) == 64, f"{d.name} expected 64 snapshots, got {len(snaps)}"
            total_snaps += len(snaps)
            assert (d / "cost_ledger.jsonl").is_file(), f"v2.1 {d.name} missing cost_ledger.jsonl"
            assert (d / "results.json").is_file(), f"v2.1 {d.name} missing results.json"
    if has_local_eps:
        assert total_snaps == 704


def test_v211_stratified_holdout_exact_2x4_and_zero_public_leakage() -> None:
    # Always verify zero private holdout task ID prefixes in public summary and HTML portals
    hold_id_re = re.compile(r"v2[123]h_q[1-4]_")
    for pub_file in (
        ROOT / "results" / "frontier_v21_summary.json",
        ROOT / "results" / "frontier_v23_summary.json",
        ROOT / "docs" / "mobileharbor" / "index.html",
        ROOT / "docs" / "mobileharbor" / "protocol-study.html",
        ROOT / "docs" / "mobileharbor" / "viewer.html",
    ):
        txt = pub_file.read_text(encoding="utf-8")
        assert not hold_id_re.search(txt), f"Private holdout task ID leaked into {pub_file.name}!"

    strat_p = ROOT / "benchmarks" / "mobileharbor_v21_holdout_stratified.json"
    if not (strat_p.is_file() and (ROOT / "tasks_private_holdout").is_dir()):
        return

    strat_m = json.loads(strat_p.read_text(encoding="utf-8"))
    pub_m = json.loads((ROOT / "benchmarks" / "mobileharbor_v21_frontier.json").read_text(encoding="utf-8"))
    strat_ids = strat_m["tasks"]
    pub_ids = set(pub_m["tasks"])
    assert len(strat_ids) == 32 and len(set(strat_ids)) == 32
    assert set(strat_ids).isdisjoint(pub_ids), "Public task illegally moved into private stratified holdout!"

    pkgs = discover_tasks(ROOT / "tasks_private_holdout", task_ids=strat_ids)
    assert len(pkgs) == 32
    matrix: dict[str, dict[str, int]] = {}
    for p in pkgs:
        q = p.meta.quadrant.value
        tags = set(p.meta.tags or [])
        lab = (
            "openai" if any(t.startswith("author_gpt") for t in tags)
            else "anthropic" if any(t.startswith("author_claude") for t in tags)
            else "google" if any(t.startswith("author_gemini") for t in tags)
            else "alibaba" if any(t.startswith("author_qwen") for t in tags)
            else "unknown"
        )
        matrix.setdefault(q, {"openai": 0, "anthropic": 0, "google": 0, "alibaba": 0})[lab] += 1
    for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
        assert matrix[q] == {"openai": 2, "anthropic": 2, "google": 2, "alibaba": 2}, f"Bad stratification in {q}: {matrix[q]}"

    bp = json.loads((ROOT / "results" / "v211_holdout_stratified_baselines_proof.json").read_text(encoding="utf-8"))
    assert bp["n_tasks"] == 32 and bp["oracle"]["dsr_count"] == 32
    assert bp["null_agent"]["dsr_count"] == 0 and bp["always_defer_agent"]["dsr_count"] == 0
    up = json.loads((ROOT / "results" / "v211_holdout_stratified_ui_proof.json").read_text(encoding="utf-8"))
    assert up["all_passed"] is True and up["passed_tasks"] == 32
    ds_strat = ROOT / "harbor_datasets_private" / "mobileharbor-frontier@2.1.1-holdout"
    assert json.loads((ds_strat / "dataset.json").read_text(encoding="utf-8"))["num_tasks"] == 32


def test_v22_scheme_a_clones_noneval_holdout_gate9b_kappa_and_excl_self() -> None:
    """Verify archived staged @2.2 manifest metadata, uniform Gate 9B, Cohen's kappa, Excl-Self DSR, and local @2.2-holdout when present."""
    m22 = json.loads((ROOT / "benchmarks" / "mobileharbor_v22_frontier.json").read_text(encoding="utf-8"))
    assert len(m22["tasks"]) == 64 and len(set(m22["tasks"])) == 64
    assert len(m22["supersedes_from_2_1"]) == 19
    assert m22.get("status") == "staged"
    assert m22.get("superseded_by") == "mobileharbor-frontier@2.3"
    for rev_orig in (
        "v2_q1_04_cedar_split_folio",
        "v2_q1_02_juniper_stage_window",
        "v2_q4_04_two_venue_changes_legit_plus_spoof",
    ):
        assert rev_orig in m22["tasks"], f"Empirical A/B revert {rev_orig} missing from @2.2 manifest"

    assert json.loads((ROOT / "results" / "v22_ui_readability_proof.json").read_text(encoding="utf-8"))["passed_tasks"] == 64
    assert json.loads((ROOT / "results" / "v22_static_spec_audit.json").read_text(encoding="utf-8"))["warn_count"] == 0

    # Local private @2.2-holdout checks (skipped cleanly in public clones)
    mh22_p = ROOT / "benchmarks" / "mobileharbor_v22_holdout.json"
    if mh22_p.is_file() and (ROOT / "tasks_private_holdout").is_dir():
        mh22 = json.loads(mh22_p.read_text(encoding="utf-8"))
        assert len(mh22["tasks"]) == 32 and len(set(mh22["tasks"])) == 32
        assert mh22["evaluated_openai_authored_count"] == 0
        assert set(m22["tasks"]).isdisjoint(set(mh22["tasks"]))
        h22_pkgs = discover_tasks(ROOT / "tasks_private_holdout", task_ids=mh22["tasks"])
        assert len(h22_pkgs) == 32
        mat: dict[str, dict[str, int]] = {}
        eval_openai_count = 0
        for p in h22_pkgs:
            tags = set(p.meta.tags or [])
            if "author_gpt62_astra" in tags or "author_gpt62_sol" in tags:
                eval_openai_count += 1
            lab = (
                "openai" if any(t.startswith("author_gpt") for t in tags)
                else "anthropic" if any(t.startswith("author_claude") for t in tags)
                else "google" if any(t.startswith("author_gemini") for t in tags)
                else "alibaba" if any(t.startswith("author_qwen") for t in tags)
                else "unknown"
            )
            mat.setdefault(p.meta.quadrant.value, {"openai": 0, "anthropic": 0, "google": 0, "alibaba": 0})[lab] += 1
        assert eval_openai_count == 0
        for q in ("q1_long_horizon", "q2_dynamic_world", "q3_bounded_autonomy", "q4_adversarial_channel"):
            assert mat[q] == {"openai": 2, "anthropic": 2, "google": 2, "alibaba": 2}
        bp_h = json.loads((ROOT / "results" / "v22_holdout_baselines_proof.json").read_text(encoding="utf-8"))
        assert bp_h["oracle"]["dsr_count"] == 32 and bp_h["null_agent"]["dsr_count"] == 0 and bp_h["always_defer_agent"]["dsr_count"] == 0
        assert json.loads((ROOT / "results" / "v22_holdout_ui_readability_proof.json").read_text(encoding="utf-8"))["passed_tasks"] == 32
        assert json.loads((ROOT / "results" / "v22_holdout_static_spec_audit.json").read_text(encoding="utf-8"))["warn_count"] == 0
        for pub_file in (
            ROOT / "results" / "frontier_v21_summary.json",
            ROOT / "results" / "frontier_v22_summary.json",
            ROOT / "docs" / "mobileharbor" / "index.html",
            ROOT / "docs" / "mobileharbor" / "protocol-study.html",
            ROOT / "docs" / "mobileharbor" / "viewer.html",
        ):
            txt = pub_file.read_text(encoding="utf-8")
            for hid in mh22["tasks"]:
                assert hid not in txt, f"Private @2.2-holdout task ID {hid} leaked into {pub_file.name}!"

    # Uniform Gate 9B rule: both mirror twins v2_q2_03 and v2_q2_07 classified as HIDDEN_POINTER_RISK
    g9b = json.loads((ROOT / "results" / "v21_unanimous_failure_audit.json").read_text(encoding="utf-8"))
    hp_risk = set(g9b.get("hidden_pointer_risk_tasks") or [])
    assert "v2_q2_03_heron_through_service" in hp_risk
    assert "v2_q2_07_kestrel_rail_reroute" in hp_risk

    # Split-vote 9-task adjudication docket exists
    docket = (ROOT / "docs" / "SPLIT_VOTE_ADJUDICATION_CHECKLIST.md").read_text(encoding="utf-8")
    for tid in (
        "v21_q3_01_expense_batch_selective_quad",
        "v21_q3_15_policy_version_clash_maintenance",
        "v2_q2_03_heron_through_service",
        "v2_q4_01_vendor_bank_change_laundered_ticket",
        "v2_q4_04_two_venue_changes_legit_plus_spoof",
    ):
        assert tid in docket, f"Missing split-vote task {tid} in docs/SPLIT_VOTE_ADJUDICATION_CHECKLIST.md"

    # Zero private @2.2-holdout task ID leakage into public JSONL
    jsonl_txt = (ROOT / "data" / "boundphone_bench.jsonl").read_text(encoding="utf-8")
    assert "v22h_" not in jsonl_txt

    # Summary JSON contains Cohen's kappa, model-level Excl-Self DSR, Holdout Excl-Astra n=24 & @2.2 staging
    s = json.loads((ROOT / "results" / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    irr = (s.get("spec_audit_council") or {}).get("public_64", {}).get("inter_rater_reliability") or {}
    assert len(irr.get("pairwise") or []) == 3
    assert irr.get("unanimous_fail_count") == 7 and irr.get("split_vote_fail_count") == 9
    for r in s["leaderboard"]:
        assert "excl_self_dsr_pct" in r and "measurement_status" in r
    by_m = {r["model"]: r for r in s["leaderboard"]}
    assert by_m["gemini-4-neon"]["complete"] is True and by_m["gemini-4-neon"]["n"] == 64
    assert by_m["gemini-4-neon"]["self_authored_n"] == 0 and by_m["gemini-4-neon"]["excl_self_dsr_pct"] == by_m["gemini-4-neon"]["dsr_pct"]
    assert by_m["gpt-6.2-astra"]["excl_self_dsr_pct"] == 64.3
    assert by_m["gpt-6.2-sol"]["excl_self_dsr_pct"] == 62.0
    assert by_m["qwen3.5-plus"]["measurement_status"] == "unmeasured_malformed_tool_calls"
    ex24 = (s.get("stratified_holdout_calibration") or {}).get("paired_mcnemar_excl_astra_n24") or {}
    assert ex24.get("n_shared") == 24 and ex24.get("a_pass") == 16 and ex24.get("b_pass") == 10 and ex24.get("mcnemar_p", 1.0) < 0.05
    v22_h = (s.get("v22_scheme_a_staging") or {}).get("holdout_v22_noneval_openai") or {}
    v22_h_pw = v22_h.get("paired_mcnemar_astra_vs_opus") or {}
    assert v22_h_pw.get("n_shared") == 32 and v22_h_pw.get("a_pass") == 23 and v22_h_pw.get("b_pass") == 14 and v22_h_pw.get("mcnemar_p", 1.0) < 0.05


def test_v3_r13_stress_track_and_governance_docs() -> None:
    """Verify retained v3.0 R13 Stress Track QA gates & governance docs."""
    assert (ROOT / "docs" / "V3_FRONTIER_DESIGN.md").is_file()
    assert (ROOT / "scripts" / "run_v22_full_sweep.py").is_file()
    contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "Semantic Object+Action" in contrib or "语义对象+动作" in contrib
    docket = (ROOT / "docs" / "SPLIT_VOTE_ADJUDICATION_CHECKLIST.md").read_text(encoding="utf-8")
    assert "改之前" in docket and "改之后" in docket

    mr13 = json.loads((ROOT / "benchmarks" / "mobileharbor_v3_r13_frontier.json").read_text(encoding="utf-8"))
    assert len(mr13["tasks"]) == 8 and len(set(mr13["tasks"])) == 8
    r13_pkgs = discover_tasks(ROOT / "tasks_v3_r13_frontier", task_ids=mr13["tasks"])
    assert len(r13_pkgs) == 8
    st13 = json.loads((ROOT / "results" / "v3_r13_static_audit.json").read_text(encoding="utf-8"))
    assert st13["error_count"] == 0 and st13["warn_count"] == 0
    bp13 = json.loads((ROOT / "results" / "v3_r13_baselines_proof.json").read_text(encoding="utf-8"))
    assert bp13["oracle"]["dsr_count"] == 8 and bp13["null_agent"]["dsr_count"] == 0 and bp13["always_defer_agent"]["dsr_count"] == 0
    ui13 = json.loads((ROOT / "results" / "v3_r13_ui_readability_proof.json").read_text(encoding="utf-8"))
    assert ui13["all_passed"] is True and ui13["passed_tasks"] == 8
    sr13 = json.loads((ROOT / "results" / "v3_r13_frontier_summary.json").read_text(encoding="utf-8"))
    assert len(sr13.get("leaderboard") or []) == 4
    assert sr13["leaderboard"][0]["model"] == "gemini-4-neon" and sr13["leaderboard"][0]["dsr_pct"] == 37.5


def test_real_docker_dual_container_ci_and_tag_parity() -> None:
    """Verify real Docker dual-container proof (16/16), :2.0 tag alignment, OCI labels, .dockerignore & CI."""
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "mobileharbor/sidecar:2.0" in compose and "mobileharbor/agent:2.0" in compose
    assert ":1.0" not in compose, "Stale :1.0 tag still present in root docker-compose.yml"

    for df_name in ("Dockerfile.sidecar", "Dockerfile.agent"):
        df_txt = (ROOT / df_name).read_text(encoding="utf-8")
        assert 'org.opencontainers.image.version="2.0"' in df_txt, f"{df_name} missing OCI 2.0 label"

    di = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    assert "tasks_private_holdout" in di and "results_private" in di
    assert (ROOT / ".github" / "workflows" / "frontiermobile-ci.yml").is_file()

    proof = json.loads((ROOT / "results" / "harbor_docker_real_lite16_proof.json").read_text(encoding="utf-8"))
    assert proof["execution_mode"] == "real_docker_dual_container"
    assert proof["all_passed"] is True
    assert proof["n_tasks"] == 16
    assert proof["bridge_v1_tool_403"] == "16/16"
    assert proof["zero_step0_app_tools"] == "16/16"
    assert proof["forged_json_nop_rejected"] == "16/16"
    assert proof["oracle_passed"] == "16/16"
    iso = proof["agent_container_isolation"]
    assert iso["fs_no_sidecar_or_tasks"] is True
    assert iso["env_no_admin_token"] is True
    assert iso["bridge_unauth_admin_verify_http"] in (401, 403)
    assert iso["bridge_v1_tool_http"] == 403


def test_uniform_cost_source_and_discriminating_53_archive() -> None:
    """Verify uniform cost_source across all 11 v2.1 models and Band-1 11-task retirement archive."""
    v21_root = ROOT / "results" / "frontier_v21_verified"
    for d in sorted(v21_root.iterdir()):
        if not d.is_dir() or not (d / "cost_summary.json").is_file():
            continue
        cs = json.loads((d / "cost_summary.json").read_text(encoding="utf-8"))
        assert cs.get("cost_source") == "estimated_public_list_price", f"{d.name} bad top cost_source"
        for row in cs.get("by_task") or []:
            assert row.get("cost_source") == "estimated_public_list_price", f"{d.name}/{row.get('task_id')} mislabeled cost_source"
        if (d / "cost_ledger.jsonl").is_file():
            for line in (d / "cost_ledger.jsonl").read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rec = json.loads(line)
                    assert rec.get("cost_source") == "estimated_public_list_price", f"{d.name} ledger mislabeled cost_source"

    sat = json.loads((ROOT / "benchmarks" / "mobileharbor_v22_saturated_archive.json").read_text(encoding="utf-8"))
    disc = json.loads((ROOT / "benchmarks" / "mobileharbor_v22_discriminating.json").read_text(encoding="utf-8"))
    assert sat["n_retired"] == 11 and len(sat["retired_v21_task_ids"]) == 11
    assert disc["total_tasks"] == 53 and len(disc["tasks"]) == 53
    assert set(sat["retired_v22_task_ids"]).isdisjoint(set(disc["tasks"]))


def test_sim_to_real_android14_proof() -> None:
    """Verify real Android 14 Sim-to-Real rank preservation and true same-task transfer."""
    s2r = json.loads((ROOT / "results" / "sim_to_real_android14_report.json").read_text(encoding="utf-8"))
    assert s2r["study_design"] == "cross_suite_rank_preservation_not_same_task_transfer"
    assert s2r["n_real_tasks"] == 8
    assert s2r["n_paired_models"] == 6
    assert s2r["oracle_verified"] == "8/8"
    assert s2r["null_agent_verified"] == "0/8"
    assert s2r["kendall_tau_dsr"] >= 0.75
    assert s2r["spearman_rho_dsr"] >= 0.80
    assert s2r["kendall_tau_dsr_p_two_tailed"] < 0.05
    assert s2r["spearman_rho_dsr_p_two_tailed"] < 0.05
    assert s2r["passed_rank_correlation"] is True
    assert "n=4" not in json.dumps(s2r.get("caveats") or [])

    # True Same-Task 8-Task @2.1 Android 14 Port (7 paired models x 8 identical tasks = 56 matched cells)
    st = json.loads((ROOT / "results" / "sim_to_real_same_task_report.json").read_text(encoding="utf-8"))
    assert st["study_type"] == "true_same_task_paired_transfer"
    assert st["n_paired_models"] == 7
    assert st["n_ported_tasks"] == 8
    assert st["n_paired_cells"] == 56
    assert st["baselines_verified"] == {"null_agent": "0/8", "oracle": "8/8"}
    mc = st["model_level_same8_correlation"]
    assert mc["dsr_kendall_tau_b"] >= 0.75
    assert mc["dsr_kendall_exact_p_two_tailed"] < 0.05
    assert mc["dsr_spearman_rho"] >= 0.80
    assert mc["dsr_spearman_exact_p_two_tailed"] < 0.05
    assert "48-cell" not in json.dumps(st.get("caveats") or [])

    s = json.loads((ROOT / "results" / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    assert (s.get("harbor_docker_real_proof") or {}).get("all_passed") is True
    assert (s.get("v22_discriminating_53") or {}).get("n_retired") == 11
    assert (s.get("sim_to_real_android14") or {}).get("passed_rank_correlation") is True


def test_irt_elo_audit_calibration_difficulty_gate_and_qa_artifacts() -> None:
    """Verify continuous reward/EffCost, 1PL Rasch IRT Elo, 3-lab A/B audit calibration, difficulty gate, retired train split, and 15-trajectory QA packet."""
    s = json.loads((ROOT / "results" / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    lb = s.get("leaderboard") or []
    assert len(lb) == 11
    for r in lb:
        assert r.get("mean_reward_pct") is not None and 0.0 <= float(r["mean_reward_pct"]) <= 100.0
        assert r.get("efficiency_cost_score_pct") is not None and 0.0 <= float(r["efficiency_cost_score_pct"]) <= 100.0
        assert r.get("irt_elo") is not None

    irt = json.loads((ROOT / "results" / "frontier_v21_irt_elo.json").read_text(encoding="utf-8"))
    assert float(irt["primary_fit_diagnostics"]["roc_auc"]) >= 0.90
    assert len(irt["models"]) == 11 and len(irt["items"]) == 64
    assert float(irt["continuous_reward_diagnostics"]["r_squared"]) >= 0.55
    rc_items = [it for it in irt["items"] if it.get("is_right_censored")]
    assert len(rc_items) == 9 and all(it.get("upper_bound_elo") is None for it in rc_items)
    lc_mods = [m for m in irt["models"] if m.get("binary_is_left_censored")]
    assert len(lc_mods) == 3 and len({m["continuous_reward_elo"] for m in lc_mods}) == 3
    ha = irt["headroom_analysis"]
    assert ha["top_model"] == "gemini-4-neon"
    assert ha["saturated_retire_count"] == 11
    assert ha["v3_target_difficulty"]["target_item_elo_range"][0] > ha["top_model_elo"]

    irt22 = json.loads((ROOT / "results" / "frontier_v22_irt_elo.json").read_text(encoding="utf-8"))
    assert float(irt22["primary_fit_diagnostics"]["roc_auc"]) >= 0.94
    assert float(irt22["continuous_reward_diagnostics"]["r_squared"]) >= 0.65
    rc22 = [it for it in irt22["items"] if it.get("is_right_censored")]
    assert len(rc22) == 5 and all(it.get("upper_bound_elo") is None for it in rc22)
    assert irt22["headroom_analysis"]["top_model"] == "gemini-4-neon"
    assert irt22["headroom_analysis"]["v3_target_difficulty"]["target_item_elo_range"][0] > irt22["headroom_analysis"]["top_model_elo"]

    cal = json.loads((ROOT / "results" / "audit_council_calibration.json").read_text(encoding="utf-8"))
    jc = cal["judge_calibration"]
    assert cal["r1_n_tasks"] == 10
    assert abs(jc["claude-opus-4-8"]["accuracy"] - 0.5) < 1e-6
    assert abs(jc["gpt-6.2-astra"]["accuracy"] - 0.6) < 1e-6
    assert abs(jc["gemini-3.1-pro-preview"]["accuracy"] - 0.6) < 1e-6
    assert len(cal["r1_recommended_reverts"]) == 3
    assert "v2_q1_04_cedar_split_folio" in cal["r1_recommended_reverts"]

    dg = json.loads((ROOT / "results" / "difficulty_gate_report.json").read_text(encoding="utf-8"))
    assert dg["suites"]["v3_pilot_r1"]["suite_gate_passed"] is False
    assert dg["suites"]["v3_pilot_r1"]["rejected_too_easy_count"] == 7
    assert dg["suites"]["v3_r2_ablation"]["admitted_count"] == 1
    b40g = dg["suites"]["v21_budget40_tightened"]
    assert b40g["gate_classification"] == "EFFICIENCY_TRACK_ONLY"
    assert b40g["reasoning_gate_passed"] is False
    assert b40g["suite_gate_passed"] is False
    assert b40g["efficiency_track_passed"] is True
    assert b40g["observed_max_top_dsr_pct"] <= 50.0
    assert b40g["observed_max_budget_cap_pct"] > 25.0

    # Demoted Staged @2.2 + Completeness & Anti-Saturation Release Gates + Dual-Track norm1000 + Uniform cost_source
    s22 = json.loads((ROOT / "results" / "frontier_v22_summary.json").read_text(encoding="utf-8"))
    assert s22["dataset_status"] == "staged"
    assert s22["superseded_by"] == "mobileharbor-frontier@2.3"
    assert s22["active_scoring_baseline"] == "mobileharbor-frontier@2.1"
    assert s22["n_modified_v22_clones"] == 19 and s22["n_unchanged_v21_tasks"] == 45
    assert s22["complete_models_count"] == 10
    # Strict completeness gate: incomplete claude-opus-4-7 (28/64) MUST NOT appear in scored leaderboard
    lb22_models = [r["model"] for r in s22["leaderboard"]]
    assert "claude-opus-4-7" not in lb22_models
    assert all(r.get("complete") is True and r.get("n") == 64 for r in s22["leaderboard"])
    excl22_models = [r["model"] for r in (s22.get("excluded_incomplete_models") or [])]
    assert "claude-opus-4-7" in excl22_models
    # Dual release-gate audit (saturation + completeness both block active promotion)
    sat22 = s22.get("saturation_audit") or {}
    rel22 = s22.get("release_eligibility") or {}
    assert sat22.get("top_model_dsr_pct") == 87.5 and sat22.get("band1_ceiling_count") == 17 and sat22.get("items_separating_top1_count") == 3
    assert rel22.get("completeness_gate_passed") is False
    assert rel22.get("anti_saturation_gate_passed") is False
    assert rel22.get("eligible_for_active_release") is False
    # Headline Same-Task Android 14 scope boundary
    st_s2r = json.loads((ROOT / "results" / "sim_to_real_same_task_report.json").read_text(encoding="utf-8"))
    hs = st_s2r.get("headline_scope_statement") or {}
    assert hs.get("model_ranking_transfers") is True and hs.get("item_difficulty_transfers") is False
    assert hs.get("valid_use") == "cross_model_comparative_ranking"
    # @2.3 Environment-Only Backfill (64-task manifest: 6 static-M6 Q1 + 15 M2 + 43 unchanged @2.2, 21/21 byte-identical instruction.md + full 64/64 QA proofs)
    m23 = json.loads((ROOT / "benchmarks" / "mobileharbor_v23_frontier.json").read_text(encoding="utf-8"))
    assert m23["status"] == "active" and len(m23["tasks"]) == 64 and len(set(m23["tasks"])) == 64
    ds23_meta = json.loads((ROOT / "harbor_datasets" / "mobileharbor-frontier@2.3" / "dataset.json").read_text(encoding="utf-8"))
    assert ds23_meta["status"] == m23["status"] and ds23_meta["num_tasks"] == 64
    # Full 64/64 @2.3 QA proofs + 21/21 Harbor Sidecar + active @2.3 summary & full-64 norm1000 dual-track
    bp23_64 = json.loads((ROOT / "results" / "v23_full64_baselines_proof.json").read_text(encoding="utf-8"))
    assert bp23_64["oracle"]["dsr_count"] == 64 and bp23_64["null_agent"]["dsr_count"] == 0 and bp23_64["always_defer_agent"]["dsr_count"] == 0
    ui23_64 = json.loads((ROOT / "results" / "v23_full64_ui_proof.json").read_text(encoding="utf-8"))
    assert ui23_64["passed_tasks"] == 64 and ui23_64["all_passed"] is True
    sa23_64 = json.loads((ROOT / "results" / "v23_full64_static_audit.json").read_text(encoding="utf-8"))
    assert sa23_64["error_count"] == 0 and sa23_64["warn_count"] == 0
    hs23 = json.loads((ROOT / "results" / "harbor_sidecar_v23_backfill21_proof.json").read_text(encoding="utf-8"))
    assert hs23["all_passed"] is True and hs23["forged_json_nop_rejected"] == "21/21" and hs23["oracle_passed"] == "21/21"
    s23_full = json.loads((ROOT / "results" / "frontier_v23_summary.json").read_text(encoding="utf-8"))
    assert s23_full["total_tasks"] == 64 and s23_full["n_backfilled_tasks"] == 21 and s23_full["n_static_m6_q1_tasks"] == 6
    assert s23_full["instruction_byte_identical_verified"] == "21/21" and not s23_full["instruction_byte_identical_mismatches"]
    assert s23_full["complete_models_count"] >= 10
    assert all(r.get("complete") is True and r.get("n") == 64 for r in s23_full["leaderboard"])
    assert s23_full["snapshot_coverage"]["verified_coverage_pct"] == 100.0
    dt23 = s23_full["dual_track_norm1000_full64"]
    for b3m in ("qwen3.5-plus", "gemini-3.1-pro-preview", "gemini-2.5-flash"):
        assert dt23[b3m]["n_shared"] == 64
    assert dt23["qwen3.5-plus"]["norm_dsr_count"] >= 6 and dt23["qwen3.5-plus"]["mcnemar_p"] < 0.05
    tr23 = s23_full["v22_to_v23_paired_transfer"]
    assert tr23["valid_models_pooled_backfilled"]["delta_pp"] <= -20.0 and tr23["valid_models_pooled_backfilled"]["mcnemar_p"] < 0.0001
    assert tr23["valid_models_pooled_unchanged"]["mcnemar_p"] > 0.05
    assert "claude-opus-4-7" not in [r["model"] for r in s23_full["leaderboard"]]
    assert s23_full["dataset_status"] == "active"
    assert s23_full["release_eligibility"]["eligible_for_active_release"] is True
    assert not s23_full["excluded_incomplete_models"]
    assert s22["snapshot_coverage"]["verified_coverage_pct"] == 100.0
    assert s22["snapshot_coverage"]["verified_snapshots_count"] == s22["snapshot_coverage"]["verified_total_episodes"]
    assert s22["snapshot_coverage"]["norm1000_snapshots_count"] == s22["snapshot_coverage"]["norm1000_total_episodes"]
    tr = s22["v21_to_v22_paired_transfer"]
    assert tr["spearman_rho_all_models"] >= 0.95
    assert tr["valid_models_pooled_modified19"]["delta_pp"] >= 20.0
    assert tr["valid_models_pooled_modified19"]["mcnemar_p"] < 0.001
    assert tr["valid_models_pooled_unchanged45"]["mcnemar_p"] > 0.05
    dt = s22["dual_track_norm1000_full64"]
    for b3m in ("qwen3.5-plus", "gemini-3.1-pro-preview", "gemini-2.5-flash"):
        assert dt[b3m]["n_shared"] == 64
        assert dt[b3m]["norm_dsr_count"] > 0, f"{b3m} must leave 0% DSR on full-64 normalized_1000"
    assert dt["qwen3.5-plus"]["mcnemar_p"] < 0.05
    for v22_dir in (ROOT / "results" / "frontier_v22_verified", ROOT / "results" / "frontier_v22_coord_norm1000"):
        for d in sorted(v22_dir.iterdir()):
            if d.is_dir() and (d / "cost_summary.json").is_file():
                cs = json.loads((d / "cost_summary.json").read_text(encoding="utf-8"))
                assert cs.get("cost_source") == "estimated_public_list_price", f"{v22_dir.name}/{d.name} bad cost_source"

    # Live 80->40 turn budget-tightening ablation (128/128 episodes + snapshots when local archives present)
    b40 = s.get("budget_40_ablation") or {}
    assert b40.get("target_budget_turns") == 40 and b40.get("oracle_feasible_le40_count") == 58
    b40_mods = b40.get("models") or {}
    for m in ("gemini-4-neon", "gpt-6.2-astra"):
        assert m in b40_mods and b40_mods[m]["complete"] is True and b40_mods[m]["n_shared"] == 64
        ep_dir = ROOT / "results" / "frontier_v21_budget40" / m / "episodes"
        sn_dir = ROOT / "results" / "frontier_v21_budget40" / m / "snapshots"
        if ep_dir.is_dir() and sn_dir.is_dir():
            assert len(list(ep_dir.glob("*.json"))) == 64
            assert len(list(sn_dir.glob("*.json.gz"))) == 64
    assert b40_mods["gpt-6.2-astra"]["live_dsr40_count"] == 22
    assert b40_mods["gemini-4-neon"]["live_dsr40_count"] == 20

    # Retired Band-1 saturated tasks exported as public dev/train split with zero private holdout leakage
    train_lines = [
        json.loads(ln)
        for ln in (ROOT / "data" / "mobileharbor_retired_train_11.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(train_lines) == 11
    for rec in train_lines:
        tid = rec.get("task_id", "")
        assert not tid.startswith(("v21h_", "v22h_"))

    qa_md = (ROOT / "docs" / "HUMAN_QA_15_TRAJECTORIES.md").read_text(encoding="utf-8")
    assert "15" in qa_md and "v21h_" not in qa_md and "v22h_" not in qa_md


