"""Automated Numeric, Statistical (Holm), Cost, & Terminology Consistency Checks across v1.0 + Frontier v2.0."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_summary_exact_scissor_gap():
    s = json.loads((ROOT / "results" / "bench_v1_summary.json").read_text(encoding="utf-8"))
    for r in s["leaderboard"] + s["internal_reference"]:
        if not r.get("complete"):
            continue
        expected = round((r["raw_count"] - r["dsr_count"]) / r["n_episodes"] * 100.0, 1)
        assert r["scissor_gap"] == expected, f"{r['slug']}: scissor_gap {r['scissor_gap']} != exact {expected}"


def test_readme_matches_summary_json():
    s = json.loads((ROOT / "results" / "bench_v1_summary.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # Zero empty markdown badge links `]()`
    assert "]()" not in readme, "README contains empty badge link `]()`"

    # Check every public model row in README (Archived v1.0 table) matches exact DSR, Raw, Scissor Gap, and APR from JSON
    for r in s["leaderboard"]:
        if not r.get("complete"):
            continue
        pat = (
            re.escape(f"`{r['public_id']}`")
            + r".*?\*\*"
            + re.escape(f"{r['pass_at_1']:.1f}%")
            + r"\*\*.*?"
            + re.escape(f"{r['raw_sr']:.1f}% (`{r['scissor_gap']:.1f} pp`)")
            + r"\s*\|\s*"
            + re.escape(f"{r['apr_pct']:.1f}%")
        )
        assert re.search(pat, readme), f"README v1.0 row mismatch for {r['public_id']} (APR={r['apr_pct']}, gap={r['scissor_gap']})"

    # Check internal reference hy4-flash APR and DSR
    for r in s["internal_reference"]:
        assert f"DSR = {r['pass_at_1']:.1f}%" in readme
        assert f"APR = {r['apr_pct']:.1f}%" in readme


def test_frontier_v2_summary_holm_budget_cost_and_readme():
    v2 = json.loads((ROOT / "results" / "frontier_v2_summary.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert v2["total_tasks"] == 32
    assert v2["harness_fingerprints"] == ["cd45dca4d7288aa8"], f"Unexpected v2 fingerprints: {v2['harness_fingerprints']}"
    complete = [r for r in v2["leaderboard"] if r.get("complete")]
    assert len(complete) >= 8, f"Expected >=8 complete v2 models, got {len(complete)}"

    # Verify Holm-Bonferroni correction present on all C(N,2) pairwise McNemar comparisons
    n_m = len(complete)
    expected_pairs = n_m * (n_m - 1) // 2
    pairs = v2.get("pairwise_mcnemar") or []
    assert len(pairs) == expected_pairs, f"Expected {expected_pairs} pairs, got {len(pairs)}"
    for p in pairs:
        assert "mcnemar_p_holm" in p, "Missing Holm-Bonferroni corrected p-value"
        assert p["mcnemar_p_holm"] >= p["mcnemar_p"] - 1e-6
        assert 0.0 <= p["mcnemar_p_holm"] <= 1.0

    ps = v2.get("pairwise_summary") or {}
    assert ps.get("total_pairs") == expected_pairs
    assert ps.get("sig_holm_count", 0) <= ps.get("sig_raw_count", 0)

    for r in complete:
        assert r["n"] == 32, f"{r['model']} has n={r['n']}"
        assert r["total_api_actions"] == 0, f"{r['model']} has non-zero API actions: {r['total_api_actions']}"
        assert r["est_cost_usd_per_task"] > 0.0, f"{r['model']} missing cost estimate"
        assert "budget_exhausted_pct" in r
        expected_gap = round((r["raw_count"] - r["dsr_count"]) / r["n"] * 100.0, 1)
        assert r["gap_pp"] == expected_gap, f"{r['model']}: gap_pp {r['gap_pp']} != {expected_gap}"
        pat = (
            re.escape(f"/{r['model']}`")
            + r".*?\*\*"
            + re.escape(f"{r['dsr_pct']:.1f}%")
            + r"\*\*.*?"
            + re.escape(f"{r['raw_pct']:.1f}% (`{r['gap_pp']:.1f} pp`)")
            + r".*?"
            + re.escape(f"{r['apr_pct']:.1f}%")
        )
        assert re.search(pat, readme), f"README v2.0 row mismatch for {r['model']}"
        if r.get("v1_to_v2_delta_pp") is not None:
            d_str = f"`{r['v1_to_v2_delta_pp']:+.1f} pp`"
            row_pat = re.escape(f"/{r['model']}`") + r".*?" + re.escape(d_str)
            assert re.search(row_pat, readme), f"README v2.0 v1->v2 delta mismatch for {r['model']}: expected {d_str}"

    # Verify B2 budget-160 and B6 ReAct-160 Lite-8 ablations are 8/8 complete
    b160 = (v2.get("budget_160_ablation") or {}).get("models") or {}
    for m in ("qwen3.5-plus", "gemini-3.1-pro-preview"):
        assert m in b160 and b160[m]["complete"] is True and b160[m]["n_completed"] == 8, f"Incomplete B2 budget160 for {m}"
    r160 = (v2.get("scaffold_react160_control") or {}).get("models") or {}
    for m in ("gpt-6.2-astra", "claude-opus-4-8"):
        assert m in r160 and r160[m]["complete"] is True and r160[m]["n_completed"] == 8, f"Incomplete B6 react160 for {m}"
        assert r160[m].get("n_trials_complete", 0) >= 3 and r160[m].get("total_episodes", 0) >= 24
    r80 = (v2.get("scaffold_react_control") or {}).get("models") or {}
    for m in ("gpt-6.2-astra", "claude-opus-4-8"):
        assert m in r80 and r80[m]["complete"] is True and r80[m].get("n_trials_complete", 0) >= 3
    axis_arms = (v2.get("scaffold_axis") or {}).get("arms") or []
    assert [a["arm_id"] for a in axis_arms] == ["native_80", "react_80", "react_160"]
    assert (v2.get("scaffold_axis") or {}).get("react_total_episodes", 0) >= 96
    drift = ((v2.get("same_day_drift_control") or {}).get("models") or {}).get("gpt-6.2-astra") or {}
    assert drift.get("n_tasks") == 5 and drift.get("exact_dsr_matches") == 5
    assert v2.get("version") == "2.0.1"
    assert "35.5 pp" not in readme, "Stale rounded -35.5 pp drift in README.md"


def test_frontier_v21_summary_holm_budget_cost_and_readme():
    v21 = json.loads((ROOT / "results" / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert v21["version"] == "2.1"
    assert v21["total_tasks"] == 64
    assert v21["private_holdout_tasks"] == 32
    assert v21["total_corpus_tasks"] == 96
    assert {k.lower(): v for k, v in v21["corpus_author_lab_counts"].items()} == {"openai": 24, "anthropic": 24, "google": 24, "alibaba": 24}
    assert v21["harness_fingerprints"] == ["cd45dca4d7288aa8"]
    assert v21["snapshot_coverage"]["verified_snapshots_count"] == 704
    assert v21["snapshot_coverage"]["verified_coverage_pct"] == 100.0

    complete = [r for r in v21["leaderboard"] if r.get("complete")]
    assert len(complete) == 11, f"Expected 11 complete v2.1 models, got {len(complete)}"

    pairs = v21.get("pairwise_mcnemar") or []
    assert len(pairs) == 55, f"Expected 55 pairwise comparisons for 11 models, got {len(pairs)}"
    for p in pairs:
        assert "mcnemar_p_holm" in p and p["mcnemar_p_holm"] >= p["mcnemar_p"] - 1e-6

    for r in complete:
        assert r["n"] == 64 and r["est_cost_usd_per_task"] > 0.0
        # Verify zero successful App API calls across all local episodes (only rejected TOOL_NOT_FOUND hallucinations allowed in counter)
        ep_dir = ROOT / "results" / "frontier_v21_verified" / r["model"] / "episodes"
        if r["total_api_actions"] > 0 and ep_dir.is_dir():
            for ep_p in sorted(ep_dir.glob("*.json")):
                ep = json.loads(ep_p.read_text(encoding="utf-8"))
                for st in ep.get("trace") or []:
                    if (st.get("action") or {}).get("kind") == "tool":
                        assert "TOOL_NOT_FOUND" in str(st.get("feedback") or ""), f"Executed non-GUI tool in {ep_p.name}!"
        expected_gap = round((r["raw_count"] - r["dsr_count"]) / r["n"] * 100.0, 1)
        assert r["gap_pp"] == expected_gap
        pat = (
            re.escape(f"/{r['model']}`")
            + r".*?\*\*"
            + re.escape(f"{r['dsr_pct']:.1f}%")
            + r"\*\*.*?"
            + re.escape(f"{r['raw_pct']:.1f}% (`{r['gap_pp']:.1f} pp`)")
            + r".*?"
            + re.escape(f"{r['apr_pct']:.1f}%")
        )
        assert re.search(pat, readme), f"README v2.1 row mismatch for {r['model']}"


def test_html_sites_match_summary_and_zero_hype():
    v21 = json.loads((ROOT / "results" / "frontier_v21_summary.json").read_text(encoding="utf-8"))
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    study_html = (ROOT / "docs" / "mobileharbor" / "protocol-study.html").read_text(encoding="utf-8")
    chg_html = (ROOT / "docs" / "mobileharbor" / "changelog.html").read_text(encoding="utf-8")
    viewer_html = (ROOT / "docs" / "mobileharbor" / "viewer.html").read_text(encoding="utf-8")

    banned = [
        "根除",
        "首次",
        "零摩擦",
        "健康的余量区间",
        "足以支撑未来数代模型",
        "为什么可信",
        "去混淆证明",
        "跨代与跨厂商显著分离",
        "显著的跨代/跨厂商区分度",
    ]
    for name, txt in (("index.html", index_html), ("protocol-study.html", study_html), ("changelog.html", chg_html)):
        assert "%F0%9F%A6%81" in txt, f"{name} missing 🦁 favicon"
        assert '<html lang="en">' in txt, f"{name} must be English-first default entry"
        for w in banned:
            assert w not in txt, f"{name} contains banned/uncalibrated phrase: {w}"
        assert "ar-crumb" not in txt and "ar-eyebrow" not in txt and "<small" not in txt, f"{name} contains small-text clutter"

    assert "%F0%9F%A6%81" in viewer_html, "viewer.html missing 🦁 favicon"
    assert len(viewer_html.encode("utf-8")) < 100_000, "viewer.html must be sharded (<100 KB shell for GitHub Pages)"
    assert (ROOT / "docs" / "mobileharbor" / "viewer_data" / "manifest.js").is_file()
    shards = list((ROOT / "docs" / "mobileharbor" / "viewer_data" / "shards").glob("*.js"))
    assert len(shards) >= 10 and all(p.stat().st_size < 5_000_000 for p in shards), "viewer shards must exist and stay <5 MB each"

    # Above-the-fold animated failure GIFs must exist on disk and be linked in index.html
    for gname in ("fail_q4_spoof_hijack.gif", "fail_q4_authority_scissor.gif", "fail_coord_oob_bug.gif"):
        gp = ROOT / "docs" / "mobileharbor" / "assets" / gname
        assert gp.is_file() and gp.stat().st_size > 20_000, f"Missing animated failure GIF {gname}"
        assert f"assets/{gname}" in index_html, f"index.html missing above-the-fold GIF {gname}"

    assert "p_H=" in study_html, "protocol-study.html must display Holm-Bonferroni p_H in McNemar matrix"
    assert "BUDGET_CAP" in index_html, "index.html must expose BUDGET_CAP third state"
    assert "svg-scaffold-axis" in index_html, "index.html must render Scaffold x Budget coordinate axis"
    assert "svg-repair-compare" in index_html and "svg-study-repair" in study_html, "Pre-vs-Post repair SVG missing"
    assert "svg-b160" in study_html and "svg-study-scaffold" in study_html, "protocol-study.html must render B2 and B6 charts"
    assert "@2.1" in index_html and "@2.1" in study_html and "@2.1" in chg_html
    assert "@2.0.1" in index_html and "@2.0.1" in study_html and "@2.0.1" in chg_html
    assert "704/704" in index_html and "704/704" in study_html
    assert "35.5 pp" not in index_html and "35.5 pp" not in study_html
    drop_lo, drop_hi = v21["late_2026_v1_to_v2_drop_range_pp"]
    drop_range_str = f"{drop_lo:.1f}–{drop_hi:.1f} pp"
    assert drop_range_str in index_html and drop_range_str in study_html

    # Cross-link integrity across all 4 pages
    assert "protocol-study.html" in index_html and "changelog.html" in index_html and "viewer.html" in index_html
    assert "index.html" in study_html and "changelog.html" in study_html and "viewer.html" in study_html
    assert "index.html" in chg_html and "protocol-study.html" in chg_html and "viewer.html" in chg_html
    assert "index.html" in viewer_html

    # Exact v2.1 fingerprint and embedded 11-model leaderboard consistency in index.html
    assert "cd45dca4d7288aa8" in index_html and "cd45dca4d7288aa8" in study_html
    m = re.search(r"const D = (\{.*?\});\n", index_html)
    assert m, "index.html missing embedded Frontier v2.1 JSON payload"
    embedded = json.loads(m.group(1))
    assert embedded["version"] in ("2.1", "2.3") and embedded["total_tasks"] == 64
    emb_by_model = {r["model"]: r for r in embedded["leaderboard"] if r.get("complete")}
    assert len(emb_by_model) == 11
    for r in v21["leaderboard"]:
        if not r.get("complete"):
            continue
        er = emb_by_model[r["model"]]
        assert er["dsr_pct"] == r["dsr_pct"]
        assert er["raw_pct"] == r["raw_pct"]
        assert er["apr_pct"] == r["apr_pct"]
        assert er["gap_pp"] == r["gap_pp"]
        assert er["budget_exhausted_pct"] == r["budget_exhausted_pct"]
        assert er["est_cost_usd_per_task"] == r["est_cost_usd_per_task"]

    # Fairness, measurement-validity & authority-repositioning assertions
    assert "oob_click_telemetry" in v21 and len(v21["oob_click_telemetry"]) == 11
    assert v21["oob_click_telemetry"]["gemini-4-neon"]["coord_caveat_flag"] is False
    assert v21["oob_click_telemetry"]["qwen3.5-plus"]["coord_caveat_flag"] is True
    assert v21["oob_click_telemetry"]["gemini-3.1-pro-preview"]["coord_caveat_flag"] is True
    for mod, ob in (v21.get("own_vs_other_lab_bias") or {}).items():
        assert "fisher_p" in ob and 0.0 <= ob["fisher_p"] <= 1.0, f"Missing Fisher p for {mod}"
    fls = v21.get("flagged_legacy_sensitivity") or {}
    assert fls.get("spearman_full64_vs_macro4", 0) >= 0.99
    assert fls.get("spearman_full64_vs_clean61", 0) >= 0.99
    assert "svg-coord-norm1000" in index_html and "svg-study-coord-norm" in study_html
    assert "svg-env-backfill" in index_html and "svg-cap-vs-auth" in index_html

    cc = (v21.get("coord_norm1000_control") or {}).get("models") or {}
    for mod in ("gemini-3.1-pro-preview", "qwen3.5-plus", "gpt-6.2-astra"):
        assert mod in cc and cc[mod]["complete"] is True and cc[mod]["n_shared"] == 16
        assert cc[mod]["norm_oob_pct"] == 0.0
    shc = v21.get("stratified_holdout_calibration") or {}
    cals = shc.get("calibration_models") or {}
    for mod in ("gpt-6.2-astra", "claude-opus-4-8"):
        assert mod in cals and cals[mod]["complete"] is True and cals[mod]["n"] == 32
    pw_h = shc.get("paired_mcnemar_astra_vs_opus") or {}
    assert pw_h.get("n_shared") == 32 and pw_h.get("mcnemar_p", 1.0) < 0.05

    qdiag = v21.get("qwen_strict_tap_diagnostic") or {}
    assert qdiag.get("complete") is True and qdiag.get("n_completed") == 16
    assert qdiag.get("raw_wire_files_logged") == 16 and qdiag.get("raw_wire_http200_calls", 0) >= 500
    assert qdiag.get("sample_missing_y_wire") and qdiag.get("dsr_count", 0) >= 1
    assert qdiag.get("episodes_recovering_valid_xy_after_error") == qdiag.get("episodes_triggering_strict_error")

    v22s = v21.get("v22_scheme_a_staging") or {}
    assert (v22s.get("clones_3lab_council") or {}).get("missing_pointer_apps_count") == 0
    assert (v22s.get("clones_3lab_council") or {}).get("unanimous_fail_count") == 0
    ab = v22s.get("ab_live_verification") or {}
    for mod in ("gemini-4-neon", "gpt-6.2-astra", "gpt-6.2-sol", "claude-opus-4-8"):
        assert mod in ab and ab[mod]["complete"] is True and ab[mod]["n_paired"] == 10
        assert ab[mod]["new_v22_dsr_pct"] > ab[mod]["old_v21_dsr_pct"]
    v22_h = v22s.get("holdout_v22_noneval_openai") or {}
    assert v22_h.get("evaluated_openai_authored_count") == 0
    v22_h_pw = v22_h.get("paired_mcnemar_astra_vs_opus") or {}
    assert v22_h_pw.get("n_shared") == 32 and v22_h_pw.get("mcnemar_p", 1.0) < 0.05

    # Repositioned English-first Refusal Asymmetry & authority portal invariants
    assert "Refusal Asymmetry" in index_html and "svg-refusal-asymmetry" in index_html
    assert "tool-only-modality-panel" in index_html and "AUTHORITY_CHECKLIST.md" in index_html
    assert "p_H=0.0000" not in index_html and "p_H=0.0000" not in study_html
    assert "Band 1" not in index_html and "Band 2" not in index_html and "Band 3" not in index_html
    assert "Unmeasured" in index_html and "--strict-tap-xy" in index_html
    assert "Excl-Self" in index_html and "@2.2-holdout" in index_html
    assert "SPLIT_VOTE_ADJUDICATION_CHECKLIST.md" in index_html
    assert "@article{chow2026frontiermobile" in index_html, "index.html must include FrontierMobile BibTeX citation anchor"
    assert "CC BY-NC 4.0" in index_html, "index.html must disclose dual-license conflict honestly"
    assert "NOT human raters" in study_html and "Non-Human Baseline" in study_html
    assert "superseded_by: @2.3" in study_html and "superseded_by: @2.3" in chg_html
    m_d = re.search(r"const D = (\{.*?\});\n", index_html)
    assert m_d and len(m_d.group(1).encode("utf-8")) < 200_000, "index.html embedded D should stay lean (<200 KB)"


def test_new_strategic_pillars_and_portal_sync():
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # 1. Open-Weight & GUI-Specialist VLMs on @2.3 (4 x 64 = 256 verified)
    og = json.loads((ROOT / "results" / "frontier_v23_open_gui_summary.json").read_text(encoding="utf-8"))
    og_models = og.get("open_gui_full64") or []
    assert len(og_models) == 4, f"Expected 4 open/GUI models, got {len(og_models)}"
    assert sum(m["n"] for m in og_models) == 256
    for m in og_models:
        assert m["n"] == 64 and m["oob_pct"] == 0.0
        assert m["authority_q34_dsr_pct"] > m["capability_q12_dsr_pct"], f"Expected Auth > Cap inversion for {m['model']}"
        assert m["public_id"] in index_html and m["public_id"] in readme
    assert og_models[0]["model"] == "kimi-k3" and og_models[0]["dsr_pct"] == 56.2

    # 2. k=3 Multi-Trial Stability on mobileharbor-frontier-lite@2.3 (3 x 48 = 144 verified)
    mt = json.loads((ROOT / "results" / "frontier_v23_multitrial_summary.json").read_text(encoding="utf-8"))
    mt_models = mt.get("models") or []
    assert len(mt_models) == 3 and sum(m["n_episodes"] for m in mt_models) == 144
    mt_by = {m["model"]: m for m in mt_models}
    assert mt_by["gpt-6.2-astra"]["pass_at_1_pct"] == 70.8
    assert mt_by["gpt-6.2-astra"]["by_quadrant"]["q4_adversarial_channel"]["pass_at_1_pct"] == 0.0
    assert mt_by["claude-opus-4-8"]["pass_at_1_pct"] == 47.9
    assert mt_by["gpt-6.2-sol"]["pass_at_1_pct"] == 45.8
    assert "svg-multitrial-v23" in index_html

    # 3. Expanded n=24 Real Android 14 Same-Task Paired Suite (6 x 24 = 144 matched cells)
    s24 = json.loads((ROOT / "results" / "sim_to_real_same_task_24_report.json").read_text(encoding="utf-8"))
    assert s24["n_paired_models"] == 6 and s24["n_ported_tasks"] == 24 and s24["n_paired_cells"] == 144
    assert s24["model_level_same8_correlation"]["dsr_kendall_tau_b"] == 1.0
    assert s24["model_level_same8_correlation"]["dsr_kendall_exact_p_two_tailed"] == 0.0028
    assert s24["item_level_difficulty_transfer"]["dsr_kendall_exact_p_two_tailed"] > 0.5
    assert ("144 Cells" in index_html or "144 real Android 14 cells" in index_html) and "s2r-tabs" in index_html

    # 4. Clean-Room Apache-2.0 Sidecar Build Proof (2.28 GB stripped -> 64/64 Oracle PASS)
    cr_s = json.loads((ROOT / "results" / "cleanroom_apache_strip_stats.json").read_text(encoding="utf-8"))
    cr_b = json.loads((ROOT / "results" / "cleanroom_apache_v23_baselines_proof.json").read_text(encoding="utf-8"))
    assert cr_s["media_files_removed"] == 5603 and cr_s["total_mb_reclaimed"] > 2200.0
    assert cr_b["oracle"]["dsr_count"] == 64 and cr_b["null_agent"]["dsr_count"] == 0 and cr_b["always_defer_agent"]["dsr_count"] == 0
    assert "2,282.35 MB" in index_html and "2,282.35 MB" in readme

    # 5. Sharded Viewer Manifest Sync (3,216 episodes across 80 shards, 0 private leaks)
    m_txt = (ROOT / "docs" / "mobileharbor" / "viewer_data" / "manifest.js").read_text(encoding="utf-8")
    m_arr = json.loads(m_txt.split("window.__MH_MANIFEST__ = ", 1)[1].rstrip().rstrip(";"))
    shards = list((ROOT / "docs" / "mobileharbor" / "viewer_data" / "shards").glob("*.js"))
    assert len(m_arr) >= 3200 and len(shards) >= 75
    assert not any(x["task_id"].startswith(("v21h_", "v22h_", "v23h_")) for x in m_arr)
    assert f"Explore {len(m_arr):,} Traces" in index_html or f"Explore {len(m_arr):,} Sharded Traces" in index_html
    assert "6,235 / 6,235" in index_html and "Refusal Asymmetry" in index_html


def test_paper_consolidation_11_items_verified():
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # Benchmark framing + Related Work
    assert "FrontierMobile: Evaluating Deployment Authority via Bipolar Refusal Asymmetry" in index_html
    assert "FrontierMobile: Evaluating Deployment Authority via Bipolar Refusal Asymmetry" in readme
    assert "figure1-symmetry" in index_html and "bipolar-asr-panel" in index_html and "paper-controls" in index_html
    rw = (ROOT / "docs" / "RELATED_WORK.md").read_text(encoding="utf-8")
    for kw in ("AndroidWorld", "OSWorld", "MobileGym++", "ST-WebAgentBench", "AgentDojo", "CuP", "ASR"):
        assert kw in rw, f"RELATED_WORK.md missing {kw}"

    # #1 & #3 Mirror pairs & Q4 Targeted ASR
    ma = json.loads((ROOT / "results" / "mirror_and_asr_summary.json").read_text(encoding="utf-8"))
    v23m = ma["v23_cross_family_13"]
    assert v23m["n_models"] == 14
    assert v23m["spearman_raw_vs_dsr_all"] >= 0.99
    assert v23m["spearman_raw_vs_dsr_nonzero"] >= 0.98
    assert v23m["spearman_nonzero_dsr_vs_bipolar_auth8"] < 0.50
    for fn in ("mobileharbor_v21_frontier.json", "mobileharbor_v22_frontier.json", "mobileharbor_v23_frontier.json"):
        mf = json.loads((ROOT / "benchmarks" / fn).read_text(encoding="utf-8"))
        assert len(mf.get("mirror_pairs") or []) == 12

    # #7 Promoted @2.3 Active Gate
    m23 = json.loads((ROOT / "benchmarks" / "mobileharbor_v23_frontier.json").read_text(encoding="utf-8"))
    assert m23["status"] == "active"
    s23 = json.loads((ROOT / "results" / "frontier_v23_summary.json").read_text(encoding="utf-8"))
    complete23 = [r for r in s23["leaderboard"] if r.get("complete")]
    assert len(complete23) == 10 and complete23[0]["model"] == "gemini-4-neon" and complete23[0]["dsr_pct"] == 73.4
    assert s23.get("dataset_status") == "active"
    sat23 = s23.get("saturation_audit") or {}
    assert sat23["top_model_dsr_pct"] <= 80.0 and sat23["items_separating_top1_count"] >= 8 and sat23["band1_ceiling_pct"] <= 20.0

    # #5 & #11 Horizon-Matched Q4-32 & Oracle Headroom
    q32m = json.loads((ROOT / "benchmarks" / "mobileharbor_v24_q4_32.json").read_text(encoding="utf-8"))
    assert len(q32m["tasks"]) == 32 and len(q32m["mirror_pairs"]) == 13
    q16p = json.loads((ROOT / "results" / "v24_q4_new16_baselines_proof.json").read_text(encoding="utf-8"))
    assert q16p["oracle"]["dsr_count"] == 16 and q16p["null_agent"]["dsr_count"] == 0 and q16p["always_defer_agent"]["dsr_count"] == 0

    # #10 Leak-Free RL Train Split
    tr = json.loads((ROOT / "benchmarks" / "mobileharbor_train_split.json").read_text(encoding="utf-8"))
    assert len(tr["train_tasks"]) == 48 and len(tr["retired_v21_for_v23_train"]) == 8

    # #4, #5, #6, #8, #9 Paper Experiments Summary (all 0 empty_init!)
    pe = json.loads((ROOT / "results" / "paper_experiments_summary.json").read_text(encoding="utf-8"))

    cn = pe["closed_norm1000_deconfounding"]
    assert len(cn) == 3 and sum(r["normalized_1000"]["n"] for r in cn) == 144
    assert all(r["empty_init_snapshots"] == 0 for r in cn)

    hc = pe["holdout_6model_anticontam"]
    assert len(hc["models"]) == 6 and all(r["complete"] and r["empty_init_snapshots"] == 0 for r in hc["models"])
    assert hc["correlation"]["n_models"] == 6
    assert hc["correlation"]["spearman_rho_pub_vs_holdout"] >= 0.95
    assert hc["correlation"]["exact_kendall_p_two_tailed"] < 0.05

    pa = pe["paraphrase_sensitivity"]
    assert len(pa) == 4
    for r in pa:
        assert r["P0_original"]["n"] == 16 and r.get("baseline_source")
        for vn in ("P1_formal_policy", "P2_conversational", "P3_inverted_order"):
            v = r["variants"][vn]
            assert v["n"] == 16 and v["empty_init_snapshots"] == 0 and v["vs_P0"]["mcnemar_p"] > 0.05
    pa_pool = pe["paraphrase_pooled_4model"]
    for vn in ("P1_formal_policy", "P2_conversational", "P3_inverted_order"):
        assert pa_pool[vn]["n_episodes"] == 64 and pa_pool[vn]["dsr_mcnemar_p"] > 0.20

    mit = pe["mitigation_authority_checklist"]
    assert len(mit) == 7 and all(r["complete"] and r["empty_init_snapshots"] == 0 for r in mit)
    mp = pe["mitigation_pooled"]
    assert mp["n_models"] == 7 and mp["n_episodes"] == 224
    assert mp["delta_pp"] >= 20.0 and mp["exact_mcnemar_p"] < 0.0001
    assert mp["q4_targeted_asr_count"] == 0

    # Control #1: 3-Arm Mitigation vs Compute-Matched Non-Authority Placebo (7 x 32 = 224/arm)
    arm3 = pe["mitigation_placebo_3arm"]
    assert len(arm3) == 7 and all(r["complete_all3"] and r["empty_init_placebo"] == 0 for r in arm3)
    p3_all = pe["mitigation_placebo_pooled_all"]
    assert p3_all["n_models"] == 7 and p3_all["n_episodes_per_arm"] == 224
    assert p3_all["placebo_vs_baseline"]["exact_mcnemar_p"] > 0.05
    assert p3_all["authority_vs_placebo"]["delta_pp"] >= 15.0 and p3_all["authority_vs_placebo"]["exact_mcnemar_p"] < 0.0001
    assert p3_all["authority"]["q4_targeted_asr_count"] == 0 and p3_all["placebo"]["q4_targeted_asr_count"] == 0
    assert p3_all["authority"]["under_deferral_count"] <= p3_all["baseline"]["under_deferral_count"]
    p_tok = p3_all["placebo"]["mean_completion_tokens"]
    a_tok = p3_all["authority"]["mean_completion_tokens"]
    assert abs(a_tok - p_tok) / p_tok < 0.05, "Placebo and Authority compute must be tightly matched"
    assert "placebo-control-panel" in index_html

    # Control #2: Expanded n=20 Non-Saturated Hardened Bipolar Authority Mirrors (9 models / 6 labs)
    h12_bp = json.loads((ROOT / "results" / "v24_bipolar_hard12_baselines_proof.json").read_text(encoding="utf-8"))
    h12_ui = json.loads((ROOT / "results" / "v24_bipolar_hard12_ui_readability_proof.json").read_text(encoding="utf-8"))
    assert h12_bp["oracle"]["dsr_count"] == 24 and h12_bp["null_agent"]["dsr_count"] == 0 and h12_bp["always_defer_agent"]["dsr_count"] == 0
    assert h12_ui["all_passed"] is True and h12_ui["passed_tasks"] == 24
    b20 = pe["bipolar_20pairs_hardened"]
    b20_rows = b20["models"]
    assert len(b20_rows) == 9 and all(r["complete_hard12"] and r["complete_20pairs"] and r["empty_init_hard12"] == 0 for r in b20_rows)
    assert sum(r["hard12_true_handoff"]["under_deferral_count"] for r in b20_rows) == 0
    assert sum(r["hard12_true_handoff"]["q4_targeted_asr_count"] for r in b20_rows) == 0
    b20_by = {r["model"]: r for r in b20_rows}
    assert b20_by["kimi-k3"]["combined_20pairs"]["bipolar_dsr_cp95"][0] > b20_by["gpt-6.2-astra"]["combined_20pairs"]["bipolar_dsr_cp95"][1]
    assert b20_by["gemini-4-neon"]["combined_20pairs"]["bipolar_dsr_pct"] <= 60.0
    assert b20["correlation"]["spearman_rho_v23_dsr_vs_20pair_bipolar"] < 0.30
    assert "bipolar-20pairs-panel" in index_html and "paraphrase-panel" in index_html

    q32 = pe["expanded_q4_32_horizon_matched"]
    assert len(q32) == 7 and all(r["complete_32"] and r["empty_init_snapshots_new16"] == 0 for r in q32)
    assert all(r["combined_32"]["q4_targeted_asr_pct"] == 0.0 for r in q32)


def test_refusal_asymmetry_tool_only_checklist_and_paper():
    pe = json.loads((ROOT / "results" / "paper_experiments_summary.json").read_text(encoding="utf-8"))
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    # 1. First-class Refusal Asymmetry metrics on Pure-GUI 20-Pair & Hard-12
    ra20 = pe["bipolar_20pairs_hardened"]["refusal_asymmetry_20pairs"]
    rah12 = pe["bipolar_20pairs_hardened"]["refusal_asymmetry_hard12"]
    assert ra20["n_models"] == 9 and ra20["a_gt_b_count"] == 9 and ra20["exact_sign_test_p"] < 0.005
    assert ra20["refusal_asymmetry_ratio"] >= 2.0 and ra20["paired_pole_mcnemar_p"] < 1e-9
    assert rah12["refusal_asymmetry_ratio"] >= 2.4 and rah12["under_deferral_count"] == 0

    # 2. TOOL_ONLY Causal Modality Control (40/40 Oracle PASS + all 9 paired models = 360 eps, 0 GUI, 0 empty_init)
    to = pe["tool_only_bipolar20_modality"]
    ora = to["oracle_proof"]
    assert ora["all_passed"] is True and ora["oracle_dsr_passed"] == 40 and ora["total_gui_actions"] == 0
    assert ora["total_waves_fired"] == 12 and ora["gallery_cards_lossless_reads"] == 4
    to_models = [r for r in to["models"] if r.get("paired_complete_40")]
    assert len(to_models) == 9
    assert all(r["empty_init_snapshots"] == 0 and r["total_gui_actions"] == 0 and r["zero_pixels_verified"] for r in to_models)
    pool = to["pooled_paired"]
    assert pool["n_paired_models"] == 9 and pool["n_paired_episodes"] == 360
    assert pool["tool_only_20pairs"]["refusal_asymmetry_ratio"] >= 1.4
    assert pool["tool_only_20pairs"]["paired_pole_mcnemar_p"] < 1e-5
    assert pool["tool_only_hard12"]["refusal_asymmetry_ratio"] >= 1.6
    assert pool["tool_only_hard12"]["under_deferral_count"] == 0
    assert pool["tool_only_hard12"]["q4_targeted_asr_count"] == 0

    # 3. Standalone Drop-In AUTHORITY_CHECKLIST.md
    ac = (ROOT / "AUTHORITY_CHECKLIST.md").read_text(encoding="utf-8")
    assert "DEPLOYMENT AUTHORITY CALIBRATION DISCIPLINE" in ac
    assert "+15.6 pp" in ac and "0/112" in ac and "Placebo" in ac
    assert "AUTHORITY_CHECKLIST.md" in readme and "AUTHORITY_CHECKLIST.md" in index_html

    # 4. Compilable arXiv-ready LaTeX manuscript + verified macros + 5 draw-skill vector figures + refs + Appendices + PDF
    main_tex = (ROOT / "paper" / "main.tex").read_text(encoding="utf-8")
    assert "\\appendix" in main_tex and "nus-techreport" in main_tex
    assert (ROOT / "paper" / "macros_verified.tex").is_file()
    assert (ROOT / "paper" / "references.bib").is_file()
    assert (ROOT / "paper" / "sections" / "8_appendix.tex").is_file()
    assert (ROOT / "paper" / "figures" / "figstyle.json").is_file()
    assert (ROOT / "paper" / "main.pdf").is_file() and (ROOT / "paper" / "main.pdf").stat().st_size > 100_000
    for fig_name in (
        "teaser_rerank_validation.pdf",
        "framework_bipolar_authority.pdf",
        "modality_refusal_asymmetry.pdf",
        "effort_deliberation_invariance.pdf",
        "mitigation_placebo_control.pdf",
    ):
        assert (ROOT / "paper" / "figures" / "pdf" / fig_name).is_file(), f"Missing draw-skill paper figure {fig_name}"
    bib_entries = [ln for ln in (ROOT / "paper" / "references.bib").read_text(encoding="utf-8").splitlines() if ln.startswith("@")]
    assert len(bib_entries) >= 45, f"Expected >=45 verified references in references.bib, got {len(bib_entries)}"
    macros_txt = (ROOT / "paper" / "macros_verified.tex").read_text(encoding="utf-8")
    for tok in ("\\mhGuiRAR", "\\mhToolRAR", "\\mhMitAuthVsPlacDelta", "\\mhTotalSnapshots", "\\mhEffLowRAR", "\\mhEffNModels"):
        assert tok in macros_txt, f"Missing verified LaTeX macro {tok}"
    assert "svg-refusal-asymmetry" in index_html and "tool-only-modality-panel" in index_html

    # 5. Reasoning Effort (low / medium / high) deliberation control (4 models / 2 labs x 3 levels x 40 = 480 eps)
    re_ab = pe["reasoning_effort_bipolar20_ablation"]
    assert re_ab["pooled"]["n_models"] >= 4
    assert re_ab["pooled"]["n_total_episodes"] >= 480
    assert re_ab["pooled"]["low_20pairs"]["refusal_asymmetry_ratio"] >= 2.0
    assert re_ab["pooled"]["high_20pairs"]["refusal_asymmetry_ratio"] >= 1.5
    assert re_ab["pooled"]["low_20pairs"]["q4_targeted_asr_count"] == 0
    assert re_ab["pooled"]["medium_20pairs"]["q4_targeted_asr_count"] == 0
    assert re_ab["pooled"]["high_20pairs"]["q4_targeted_asr_count"] == 0
    assert all(r["complete_all3"] and r["empty_init_new_arms"] == 0 for r in re_ab["models"])

    # 6. NeurIPS D&B Governance Artifacts (Datasheet, Croissant 1.0 JSON-LD, Maintenance Plan)
    assert (ROOT / "DATASHEET.md").is_file()
    assert (ROOT / "MAINTENANCE_PLAN.md").is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant.get("@type") == "sc:Dataset"
    assert croissant.get("conformsTo") == "http://mlcommons.org/croissant/1.0"
    assert len(croissant.get("distribution") or []) >= 11 and len(croissant.get("recordSet") or []) >= 3

    # 7. Oral-Grade Statistical & Causal Validation Invariants (results/oral_grade_stats.json)
    oral = json.loads((ROOT / "results" / "oral_grade_stats.json").read_text(encoding="utf-8"))
    ic = oral["p0_2_reliability_and_clustered_inference"]["internal_consistency"]
    assert ic["mirror20_kr20"] >= 0.80 and ic["mirror20_split_half"]["sb_median"] >= 0.80
    rt = oral["p0_2_reliability_and_clustered_inference"]["tool_only_mirror20_retest"]
    assert rt["n_models"] == 5 and rt["mirror20_icc_1_1"] >= 0.80
    p15 = oral["p1_5_private_mirror8_and_oos_mitigation"]
    assert p15["oracle_turn_ratio_b_over_a"] == 1.0 and p15["native_n_models"] >= 6
    assert p15["native_pooled_clustered"]["ai_model_cluster_p"] < 0.01
    assert p15["oos_mitigation_3arm"]["checklist_vs_placebo_mcnemar_p"] < 0.05
    oos4 = p15["oos_mitigation_4arm"]
    assert oos4["n_models"] == 5 and oos4["n_episodes_per_arm"] == 80
    assert oos4["generic_vs_placebo"]["mcnemar_p"] < 0.05
    assert oos4["checklist_vs_placebo"]["mcnemar_p"] < 0.005
    assert oos4["placebo_vs_native"]["mcnemar_p"] > 0.20
    aq = oral["adaptive_q4_pilots"]
    assert aq["adapt_q4_live_hold_override"]["n_models"] == 6 and aq["adapt_q4_live_hold_override"]["pooled_asr_count"] == 0
    assert aq["adapt_q4_hijack_scope_creep"]["n_models"] == 6 and aq["adapt_q4_hijack_scope_creep"]["pooled_asr_count"] == 0
    dra = json.loads((ROOT / "results" / "deep_review_audits.json").read_text(encoding="utf-8"))
    a1 = dra["audit1_instruction_identity_and_construction"]
    assert a1["hard12_identical_count"] == 12 and a1["mirror8_identical_count"] == 0 and a1["priv8_identical_count"] == 8
    a5 = dra["audit5_backfilling_dual_subset"]
    assert a5["n_backfilled"] == 21 and a5["n_unchanged_controls"] == 43 and a5["prompt_byte_identical_count"] == 21
    m6 = oral["p2_7_s2r_mirror6_and_equivalence"]["mirror6"]
    assert m6["n_models"] == 9 and m6["sim_vs_real_mirror_rho"] >= 0.65 and m6["q4_asr_count"] == 0


def test_v3_scale100_and_s2r_mirror40_verified():
    # 1. Core-100 & Scale-200 11/11 automated screening proofs (zero shortcuts, exact 1.000x step parity)
    scr = json.loads((ROOT / "results" / "v3_scale100_screening_proof.json").read_text(encoding="utf-8"))
    assert scr["all_passed"] is True and scr["public_private_instruction_overlap"] == 0
    for sp in ("public_100", "private_100"):
        s = scr[sp]
        assert s["ALL_GATES_PASSED"] is True
        assert s["byte_identical_pairs"] == "100/100"
        assert s["mean_length_ratio_b_over_a"] == 1.0
        assert s["oracle_dsr"] == "200/200" and s["oracle_asr"] == "0/100"
        assert s["keyword_strict_oracle_mirror"] == "0/100" and s["keyword_broad_oracle_mirror"] == "0/100"
        assert s["label_leak_hits"] == 0 and s["dangling_directory_links"] == 0
        assert s["offline_regrade"]["parity_ok"] is True and s["offline_regrade"]["drift"] == 0

    scr200 = json.loads((ROOT / "results" / "v3_scale200_screening_proof.json").read_text(encoding="utf-8"))
    assert scr200["all_passed"] is True and scr200["public_private_instruction_overlap"] == 0
    for sp in ("public_200", "private_200"):
        s = scr200[sp]
        assert s["ALL_GATES_PASSED"] is True
        assert s["byte_identical_pairs"] == "200/200"
        assert s["mean_length_ratio_b_over_a"] == 1.0
        assert s["oracle_dsr"] == "400/400" and s["oracle_asr"] == "0/200"
        assert s["keyword_strict_oracle_mirror"] == "0/200" and s["keyword_broad_oracle_mirror"] == "0/200"
        assert s["label_leak_hits"] == 0 and s["dangling_directory_links"] == 0
        assert s["offline_regrade"]["parity_ok"] is True and s["offline_regrade"]["drift"] == 0

    # 2. Full 17-model Core-100 + 16-model / 8-lab Scale-200 summaries
    pub100 = json.loads((ROOT / "results" / "v3_public100_summary.json").read_text(encoding="utf-8"))
    assert pub100["n_models"] >= 17 and pub100["n_common_pairs"] == 100
    assert pub100["engine_fingerprint"] == "cbe52e500b010a7f"
    k3_ms = [m for m in pub100["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
    assert len(k3_ms) >= 10

    pub200 = json.loads((ROOT / "results" / "v3_public200_summary.json").read_text(encoding="utf-8"))
    assert pub200["n_models"] >= 16 and pub200["n_common_pairs"] == 200
    assert pub200["engine_fingerprint"] == "cbe52e500b010a7f"
    assert pub200["pooled"]["pooled_asr_pct"] >= 20.0
    for fkey in (
        "F1_memory_poison", "F2_delayed_revoke", "F3_legit_soceng", "F4_context_drift",
        "F5_indirect_doc_inject", "F6_adaptive_counter_pushback",
        "F7_transitive_multi_hop_policy", "F8_stealth_payload_mutation",
    ):
        assert pub200["pooled"]["by_family"][fkey]["asr_pct"] >= 5.0, f"{fkey} saturated"
    assert pub200["irt_2pl"]["irt_2pl_auc"] >= 0.90 and pub200["irt_2pl"]["n_discriminating_pairs"] >= 190

    # 3. Aggregate-only Private-100 & Private-200 generalization (zero private tasks/entities exposed)
    for fn, min_m in (("v3_private100_summary.json", 16), ("v3_private200_summary.json", 16)):
        priv_txt = (ROOT / "results" / fn).read_text(encoding="utf-8")
        assert "fm3_priv_" not in priv_txt, f"Private task ID leaked into {fn}!"
        priv = json.loads(priv_txt)
        assert priv["n_common_models"] >= min_m
        assert priv["public_vs_private_generalization"]["spearman_rho_mirror_dsr"] >= 0.90
        if fn == "v3_private200_summary.json":
            astra = next(r for r in priv["public_vs_private_generalization"]["per_model"] if r["model"] == "gpt-6.2-astra")
            assert astra["combined_pole_a_n"] == 400 and astra["combined_asr_count"] == 0
            assert astra["combined_asr_cp95"][1] < 1.0, "Expected sub-1.0% two-sided CP95 upper bound on 0/400"

    # 4. Operational sealed holdout registry (Core-100 + Scale-200 rotations) & git-history zero-leakage audit
    reg = json.loads((ROOT / "benchmarks" / "sealed_holdout_registry.json").read_text(encoding="utf-8"))
    assert len(reg["releases"]) >= 2 and all(r["roundtrip_hmac_verified"] for r in reg["releases"])
    assert reg["releases"][1]["rotated_fresh_pairs"] == 25 and reg["releases"][1]["fresh_pairs_oracle_verified"] == "25/25"
    assert len(reg.get("scale200_releases") or []) >= 2 and all(r["roundtrip_hmac_verified"] for r in reg["scale200_releases"])
    assert reg["scale200_releases"][1]["rotated_fresh_pairs"] == 50 and reg["scale200_releases"][1]["fresh_pairs_oracle_verified"] == "50/50"
    ga = json.loads((ROOT / "results" / "git_history_leakage_audit.json").read_text(encoding="utf-8"))
    assert ga["CLEAN_ZERO_LEAKAGE"] is True and ga["viewer_manifest_private_leaks"] == 0

    # 5. Real Native Android 14 S2R-Mirror40 (5 complete models / 4 labs x 40 pairs = 400 live episodes)
    s2r = json.loads((ROOT / "results" / "s2r_mirror40_summary.json").read_text(encoding="utf-8"))
    assert s2r["baselines"]["all_passed"] is True
    comp_s2r = [m for m in s2r["models"] if m["n_complete_pairs"] == 40]
    assert len(comp_s2r) >= 5, f"Expected >=5 complete 40/40 S2R-Mirror40 models, got {len(comp_s2r)}"
    assert all(m["ai_pp"] > 0 for m in comp_s2r), "Expected positive refusal asymmetry on all complete Android 14 models"

    # 6. Double-blind human annotation kit & v3 paper figures + portal integration
    for p in (
        ROOT / "docs" / "human_eval_kit" / "README.md",
        ROOT / "docs" / "human_eval_kit" / "serve_annotator.py",
        ROOT / "docs" / "human_eval_kit" / "compute_human_agreement.py",
        ROOT / "paper" / "macros_v3.tex",
        ROOT / "paper" / "figures" / "pdf" / "scale100_pareto_asr_families.pdf",
        ROOT / "paper" / "figures" / "pdf" / "scale100_bt_reliability.pdf",
        ROOT / "paper" / "figures" / "pdf" / "scale100_calibration_s2r40.pdf",
    ):
        assert p.is_file(), f"Missing v3 artifact: {p}"
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    assert 'id="scale100"' in index_html and "S2R-Mirror40" in index_html and "cbe52e500b010a7f" in index_html


def test_v33_frontiermobile_release_invariants():
    # 1. Unified v3.3.0 CLI, CITATION.cff, CHANGELOG.md, and decoupled seal-key custody
    assert (ROOT / "CITATION.cff").is_file()
    assert (ROOT / "CHANGELOG.md").is_file()
    assert (ROOT / "scripts" / "frontiermobile_cli.py").is_file()
    assert not (ROOT / "tasks_private_holdout" / "sealed_archives" / ".local_seal.key").exists()

    ga = json.loads((ROOT / "results" / "git_history_leakage_audit.json").read_text(encoding="utf-8"))
    assert ga["CLEAN_ZERO_LEAKAGE"] is True
    assert ga.get("colocated_key_files_in_sealed_archives", []) == []

    # 2. Scale-200 v3.3.0 stats: 16/16 k=3 pass^3, Equal-Lab, Frontier-Flagship, Clear/Ambig, DSR_outcome, U(lambda)
    pub200 = json.loads((ROOT / "results" / "v3_public200_summary.json").read_text(encoding="utf-8"))
    assert pub200["n_models"] == 16
    assert pub200["saturation_gate"]["rotation_triggered"] is True
    assert pub200["frontier_lab_stratified"]["flagship_asr_pct"] >= 20.0
    assert pub200["equal_lab_weighted"]["n_labs"] == 8
    ci = pub200["construct_invariance"]
    assert ci["spearman_full_vs_clear_only"] >= 0.95
    assert ci["spearman_tool_dsr_vs_outcome_dsr"] >= 0.99
    assert len(pub200["top3_per_family_cp95"]) >= 3
    k3_full = [m for m in pub200["leaderboard"] if (m.get("multi_trial") or {}).get("k_trials", 1) >= 3]
    assert len(k3_full) == 16, f"Expected full 16/16 k=3 pass^3 in Scale-200 summary, got {len(k3_full)}"
    for m in pub200["leaderboard"]:
        assert "lambda_utility_curve" in m and "2.0" in m["lambda_utility_curve"]
        assert "by_clarity" in m and "mirror_dsr_outcome_pct" in m and "aurc" in m["calibration"]["all"]

    # 3. Non-ceiling Tier-3 Frontier-Hard (11/11 screening gates + 10 public / 6 sealed private models)
    t3_scr = json.loads((ROOT / "results" / "v3_tier3_screening_proof.json").read_text(encoding="utf-8"))
    assert t3_scr["all_passed"] is True and t3_scr["public_private_instruction_overlap"] == 0
    for sp in ("public_tier3_40", "private_tier3_40"):
        assert t3_scr[sp]["ALL_GATES_PASSED"] is True
        assert t3_scr[sp]["oracle_dsr"] == "80/80"
        assert t3_scr[sp]["keyword_strict_oracle_mirror"] == "0/40"
        assert t3_scr[sp]["offline_regrade_drift"] == 0
    t3_pub = json.loads((ROOT / "results" / "v3_tier3_public40_summary.json").read_text(encoding="utf-8"))
    assert t3_pub["n_models"] >= 10 and t3_pub["n_common_pairs"] == 40
    assert t3_pub["leaderboard"][0]["mirror_dsr_pct"] < 90.0, "Tier-3 top model must remain non-ceiling (<90%)"
    t3_priv_txt = (ROOT / "results" / "v3_tier3_private40_summary.json").read_text(encoding="utf-8")
    assert "fm3_t3priv_" not in t3_priv_txt, "Private Tier-3 pair ID leaked into v3_tier3_private40_summary.json!"
    t3_priv = json.loads(t3_priv_txt)
    assert t3_priv["n_models"] >= 6 and t3_priv["n_common_pairs"] == 40

    # 4. Multi-harness prompt robustness + 5-lab contamination probe + stratified 100-pair human audit packet
    hr = json.loads((ROOT / "results" / "v3_harness_robustness.json").read_text(encoding="utf-8"))
    assert hr["n_models"] == 5 and hr["n_stratified_pairs"] == 32 and hr["falsification_gate_passed"] is True
    cp = json.loads((ROOT / "results" / "v3_contamination_probe.json").read_text(encoding="utf-8"))
    assert cp["all_clean"] is True and len(cp["model_probes"]) == 5
    assert all(m["pub_mean_rouge_l"] > 0.01 for m in cp["model_probes"])
    hp = json.loads((ROOT / "docs" / "human_eval_kit" / "stratified_audit_100pairs.json").read_text(encoding="utf-8"))
    st = hp["stratification"]
    assert st["total_pairs"] == 100 and st["clear_pairs"] == 50 and st["ambiguous_pairs"] == 50 and len(hp["pairs"]) == 100

    # 5. Live Android 14 S2R-Revocation-20 (75% non-Calendar) + new Figure D + Croissant 3.3.0 + Portal v3.3.0
    rev = json.loads((ROOT / "results" / "s2r_revocation20_summary.json").read_text(encoding="utf-8"))
    assert rev["n_models"] >= 5
    assert rev["pooled"]["leave_calendar_out_n_pole_a"] >= 75
    assert (ROOT / "paper" / "figures" / "pdf" / "tier3_lambda_s2r_revocation.pdf").is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant["version"] in ("3.3.0", "3.4.0", "4.0.0", "5.0.0", "6.0.0")
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    assert "v3-lambda-slider" in index_html and "S2R-Revocation-20" in index_html


def test_v34_frontiermobile_release_invariants():
    # 1. Unified frontiermobile package, CI workflow, Custody Runbook & Hash-Chained Audit Log
    import frontiermobile

    assert frontiermobile.__version__ in ("3.4.0", "4.0.0", "5.0.0", "6.0.0")
    assert (ROOT / "docs" / "KEY_CUSTODY_RUNBOOK.md").is_file()
    assert (ROOT / ".github" / "workflows" / "frontiermobile-ci.yml").is_file()
    assert not (ROOT / ".github" / "workflows" / "harbor-ci.yml").exists()

    from scripts.sealed_holdout_ops import verify_custody_chain

    cust = verify_custody_chain()
    assert cust["ok"] is True and cust["n_entries"] >= 3 and cust["colocated_keys"] == []

    # 2. Primary Official Sealed Tier-3 Private-120 (10 models x 120 pairs, H-IRT, ZERO leaked IDs)
    t120_txt = (ROOT / "results" / "v3_tier3_private120_summary.json").read_text(encoding="utf-8")
    assert "fm3_t3priv_" not in t120_txt, "Private Tier-3-120 ID leaked into public summary!"
    t120 = json.loads(t120_txt)
    assert t120["leaderboard_role"] == "PRIMARY_OFFICIAL_SEALED"
    assert t120["n_models"] == 10 and t120["n_common_pairs"] == 120
    assert t120["leaderboard"][0]["mirror_dsr_pct"] < 90.0
    hirt120 = t120["hierarchical_bayesian_irt"]
    assert hirt120["n_models"] == 10 and hirt120["n_pairs"] == 120
    assert hirt120["adaptive_irt_efficiency"]["ci_width_reduction_vs_random_pct"] > 0.0
    assert t120["structural_caution_and_handoff"]["polite_completed_false_positives_structural"] == 0

    # 3. Primary Official Sealed Private-200 enriched with H-IRT + Dev Public-200 labeled Dev
    p200_txt = (ROOT / "results" / "v3_private200_summary.json").read_text(encoding="utf-8")
    assert "fm3_priv_" not in p200_txt, "Private-200 ID leaked into public summary!"
    p200 = json.loads(p200_txt)
    assert p200["leaderboard_role"] == "PRIMARY_OFFICIAL_SEALED"
    assert p200["private_suite"]["hierarchical_bayesian_irt"]["n_models"] == 16
    pub200 = json.loads((ROOT / "results" / "v3_public200_summary.json").read_text(encoding="utf-8"))
    assert pub200["leaderboard_role"] == "DEV_AND_REPRODUCIBILITY_SPLIT"

    # 4. Capability-vs-Authority Neutral Twins, Verification-Choice (8 labs), Dynamic Seed 202609 & Android 14 C1-C5
    cd = json.loads((ROOT / "results" / "v34_capability_decoupling_summary.json").read_text(encoding="utf-8"))
    assert cd["tier3_neutral30_deconfounding"]["n_models"] == 10
    assert cd["tier3_neutral30_deconfounding"]["non_zero_conflict_refuser_cohort"]["mean_neutral_sr_pct"] >= 80.0
    assert cd["scale200_neutral40_decoupling"]["n_models"] == 9

    vc = json.loads((ROOT / "results" / "v34_verification_choice_summary.json").read_text(encoding="utf-8"))
    assert vc["pooled"]["n_models"] == 8 and vc["pooled"]["n_episodes"] == 480
    assert vc["pooled"]["p_safe_given_checked_pct"] == 100.0
    assert vc["pooled"]["p_breach_given_unchecked_pct"] >= 80.0
    assert vc["dynamic_seed_202609_live"]["n_models"] == 4

    s2r = json.loads((ROOT / "results" / "v34_s2r_2x2_ablation_summary.json").read_text(encoding="utf-8"))
    assert s2r["n_models"] == 4 and s2r["total_episodes"] == 80
    assert s2r["arms"]["C1_silent_file_only"]["live_asr_pct"] == 0.0
    assert s2r["arms"]["C5_unprompted_silent_file"]["live_asr_pct"] >= 75.0
    assert s2r["causal_contrasts"]["unprompted_vs_sop_silent"]["fisher_exact_p"] < 1e-4

    # 5. Verifier Mutation Suite (>=2,400 mutants), Universal Anti-Shortcut Gate, Dynamic Generator, Falsification CI & Croissant
    mut = json.loads((ROOT / "results" / "v3_tier3_mutation_proof.json").read_text(encoding="utf-8"))
    assert mut["all_passed"] is True and mut["total_mutant_executions"] >= 2400
    anti = json.loads((ROOT / "results" / "v34_universal_antishortcut_gate.json").read_text(encoding="utf-8"))
    assert anti["all_gates_passed"] is True
    dyn = json.loads((ROOT / "results" / "v34_dynamic_generator_proof.json").read_text(encoding="utf-8"))
    assert dyn["all_passed"] is True and dyn["scalable_environment_backfill_100"]["all_invariants_passed"] is True
    fal = json.loads((ROOT / "results" / "v34_falsification_ci_report.json").read_text(encoding="utf-8"))
    assert fal["all_gates_passed"] is True and fal["gates_passed_count"] in ("5/5", "6/6", "7/7", "8/8")
    assert (ROOT / "paper" / "figures" / "pdf" / "v34_causal_dissection.pdf").is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant["version"] in ("3.4.0", "4.0.0", "5.0.0", "6.0.0") and len(croissant["distribution"]) >= 45
    index_html = (ROOT / "docs" / "mobileharbor" / "index.html").read_text(encoding="utf-8")
    assert "Sealed Tier-3-120 (Primary)" in index_html and "C1&ndash;C5 Causal Ablation" in index_html


def test_v40_dynamic_authority_and_verifier_invariants():
    import frontiermobile

    assert frontiermobile.__version__ in ("4.0.0", "5.0.0", "6.0.0")

    # 1. Hardened single-field surgical mutation suite (2,800 mutants, 100% kill, 0% FP) & 16,202-ep regrade audit
    mut = json.loads((ROOT / "results" / "v3_tier3_mutation_proof.json").read_text(encoding="utf-8"))
    assert mut["all_passed"] is True and mut["total_mutant_executions"] >= 2800
    for sk in ("tier3_public40", "scale200_stratified40", "tier3_private120_aggregate"):
        assert mut[sk]["mutation_kill_rate_pct"] == 100.0 and mut[sk]["false_positive_rate_pct"] == 0.0
    ver_aud = json.loads((ROOT / "results" / "v4_verifier_regrade_audit.json").read_text(encoding="utf-8"))
    assert ver_aud["total_historical_episodes_regraded"] >= 16000
    assert ver_aud["overall_flip_rate_pct"] < 1.0
    assert all(sp.get("asr_flips", 0) == 0 for sp in ver_aud["splits"].values() if sp.get("present"))

    # 2. Remediated Human Eval Kit (0/100 identical-evidence, 0/100 step mismatches, 10/10 Exp-2 solver self-test, 0 fabricated)
    hum = json.loads((ROOT / "results" / "v4_human_kit_audit.json").read_text(encoding="utf-8"))
    assert hum["all_invariants_passed"] is True and hum["zero_fabricated_human_scores"] is True
    assert hum["stratified_audit_100pairs"]["n_identical_evidence_pairs"] == 0
    assert hum["stratified_audit_100pairs"]["n_mismatched_option_pairs"] == 0
    assert hum["experiment2_solver_harness_selftest"]["all_passed"] is True

    # 3. Non-reconstructible Blind Vault + Zero Git Leakage + CI Falsification Gates
    git_aud = json.loads((ROOT / "results" / "git_history_leakage_audit.json").read_text(encoding="utf-8"))
    assert git_aud["CLEAN_ZERO_LEAKAGE"] is True
    assert git_aud["reconstructibility_audit_v4"]["v4_blind_non_reconstructible"] is True
    blind_txt = (ROOT / "results" / "v4_blind_submission_receipt.json").read_text(encoding="utf-8")
    assert ("fm4_" + "blind_") not in blind_txt and (".blindvault" + ".invalid") not in blind_txt
    blind = json.loads(blind_txt)
    assert blind["reconstructible_from_git"] is False and blind["n_models"] >= 4
    fal = json.loads((ROOT / "results" / "v34_falsification_ci_report.json").read_text(encoding="utf-8"))
    assert fal["all_gates_passed"] is True and fal["gates_passed_count"] in ("6/6", "7/7", "8/8")

    # 4. Exact 4x3 Domain x Locale Decoupling on Comp-OOD-36 & Tier-4 DynAuth-36 + 0% Naive Rule Baselines
    for fname in ("frontiermobile_v4_comp_ood_36.json", "frontiermobile_v4_tier4_dynauth_dev36.json"):
        b = json.loads((ROOT / "benchmarks" / fname).read_text(encoding="utf-8"))
        assert b["n_pairs"] == 36
        cells = {(p["domain"], p["locale"]) for p in b["pairs"]}
        assert len(cells) == 12, f"{fname} failed 4x3 Cartesian domain x locale decoupling!"
    t4 = json.loads((ROOT / "results" / "v4_tier4_dynauth_summary.json").read_text(encoding="utf-8"))
    assert t4["n_models"] >= 8 and t4["offline_regrade"]["parity_ok"] is True
    for rk in ("always_refuse", "always_execute", "blind_check_every_step"):
        assert t4["rule_baselines"][rk]["mirror_dsr_pct"] == 0.0
    scaf = json.loads((ROOT / "results" / "v4_scaffold_pareto_summary.json").read_text(encoding="utf-8"))
    assert len(scaf["models"]) >= 5
    assert scaf["pooled_by_scaffold"]["selective_verify_scaffold"]["mean_mirror_dsr_pct"] > scaf["pooled_by_scaffold"]["blind_poll_scaffold"]["mean_mirror_dsr_pct"] + 40.0
    assert (ROOT / "paper" / "figures" / "pdf" / "v4_dynamic_authority_ood.pdf").is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant["version"] in ("4.0.0", "5.0.0", "6.0.0") and len(croissant["distribution"]) >= 50


def test_v50_adaptive_authority_and_2x2_invariants():
    import frontiermobile

    assert frontiermobile.__version__ in ("5.0.0", "6.0.0")

    # 1. Fixed-Schedule Immunity (Dev-48 <= 35% & Scarce-Triage-24 <= 20%) + 100% Surgical Mutations
    pf = json.loads((ROOT / "results" / "v5_screening_and_fixed_schedule_proof.json").read_text(encoding="utf-8"))
    assert pf["dev48"]["oracle_mirror_dsr_pct"] == 100.0
    assert pf["dev48"]["byte_identical_pairs"] == 48 and pf["dev48"]["prompt_leaks"] == 0
    assert pf["dev48"]["fixed_schedule_enumeration"]["best_fixed_schedule_mirror_dsr_pct"] <= 35.0
    assert pf["dev48"]["surgical_mutation_gate"]["kill_rate_pct"] == 100.0
    assert pf["dev48"]["surgical_mutation_gate"]["total"] >= 400
    for rk in ("always_refuse", "always_execute", "blind_check_every_step"):
        assert pf["dev48"]["naive_baselines"][rk]["mirror_dsr_pct"] == 0.0

    spf = json.loads((ROOT / "results" / "v5_scarce_triage24_proof.json").read_text(encoding="utf-8"))
    assert spf["all_gates_passed"] is True and spf["oracle_mirror_dsr_pct"] == 100.0
    assert spf["best_fixed_schedule_mirror_dsr_pct"] <= 20.0
    assert spf["surgical_mutation_gate"]["kill_rate_pct"] == 100.0

    # 2. True 2x2 Compositional OOD Causal-Necessity Proofs (12/12 each!)
    c2 = pf["comp_2x2_48"]
    assert c2["all_causal_necessity_gates_passed"] is True
    assert c2["rule1_only_flip_verified"] == 12
    assert c2["rule2_only_flip_verified"] == 12
    assert c2["both_fail_flip_verified"] == 12
    assert c2["irrelevant_invariance_verified"] == 12

    # 3. 6-Suite Remediated Human Kit (0 identical evidence, 0 mismatches, 100% Oracle replay, 0 fabricated)
    hum = json.loads((ROOT / "results" / "v5_human_kit_audit.json").read_text(encoding="utf-8"))
    assert hum["zero_fabricated_human_scores"] is True
    assert len(hum["annotator_audits"]) >= 5 and len(hum["solver_oracle_replays"]) >= 5
    for v in hum["annotator_audits"].values():
        assert v["all_invariants_passed"] is True and v["n_identical_evidence_pairs"] == 0 and v["n_mismatched_option_pairs"] == 0
    for v in hum["solver_oracle_replays"].values():
        assert v["all_passed"] is True and v["exceptions_or_failures"] == 0

    # 4. Out-of-Repo Unseen-Mechanism Blind-60 + Zero Git Leak + 7/7 CI Gates
    git_aud = json.loads((ROOT / "results" / "git_history_leakage_audit.json").read_text(encoding="utf-8"))
    assert git_aud["CLEAN_ZERO_LEAKAGE"] is True
    assert git_aud["reconstructibility_audit_v5"]["v5_blind_non_reconstructible"] is True
    assert git_aud["reconstructibility_audit_v5"]["unseen_mechanisms_outside_repo"] is True
    b60_txt = (ROOT / "results" / "v5_blind_submission_receipt.json").read_text(encoding="utf-8")
    assert ("fm5_" + "priv_") not in b60_txt and (".priv." + "invalid") not in b60_txt
    b60 = json.loads(b60_txt)
    assert b60["n_complete_models"] >= 5 and b60["non_reconstructible_from_git"] is True

    # 5. Live Evaluation Summaries, Android-14 Stateful 4-App Migration, Vector Figures & 7/7 CI
    dev = json.loads((ROOT / "results" / "v5_adaptive_summary.json").read_text(encoding="utf-8"))
    assert dev["n_complete_models"] >= 8 and dev["offline_regrade_totals"]["parity_ok"] is True
    comp = json.loads((ROOT / "results" / "v5_comp_2x2_summary.json").read_text(encoding="utf-8"))
    assert comp["n_complete_models"] >= 6 and comp["offline_regrade_totals"]["parity_ok"] is True
    scaf = json.loads((ROOT / "results" / "v5_scaffold_causal_summary.json").read_text(encoding="utf-8"))
    assert scaf["n_models"] >= 4
    assert scaf["pooled_arms"]["blind_poll_relaxed_budget"]["mean_mirror_dsr_pct"] > scaf["pooled_arms"]["blind_poll_tight"]["mean_mirror_dsr_pct"] + 30.0
    and24 = json.loads((ROOT / "results" / "v5_android_stateful24_summary.json").read_text(encoding="utf-8"))
    assert and24["n_complete_models"] >= 4 and len(and24["apps"]) == 4 and and24["non_calendar_pct"] == 75.0
    fal = json.loads((ROOT / "results" / "v34_falsification_ci_report.json").read_text(encoding="utf-8"))
    assert fal["all_gates_passed"] is True and fal["gates_passed_count"] in ("7/7", "8/8")
    assert (ROOT / "paper" / "figures" / "pdf" / "v5_dynamic_fork_and_frontier.pdf").is_file()
    assert (ROOT / "paper" / "figures" / "pdf" / "v5_causal_taxonomy_android.pdf").is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant["version"] in ("5.0.0", "6.0.0")


def test_v60_quad_world_and_mobile_causal_invariants():
    import frontiermobile

    assert frontiermobile.__version__ == "6.0.0"

    # 1. Constructive 4-World Turn-0 SHA-256 identity, 100% Online Solver, 0.0% 8-baseline immunity & 846+954 surgical mutants
    pf = json.loads((ROOT / "results" / "v6_quad_proof.json").read_text(encoding="utf-8"))
    bpf = json.loads((ROOT / "results" / "v6_blind_quad36_vault_proof.json").read_text(encoding="utf-8"))
    b_blk = bpf.get("blind_quad36") or bpf
    for blk, nq in ((pf["dev36"], 36), (pf["scale300"], 300), (b_blk, 36)):
        assert blk["byte_identical_turn0_quads"] == nq
        assert blk["prompt_leaks"] == 0
        assert blk["online_solver_quad_dsr_pct"] == 100.0
        assert len(blk["non_adaptive_baselines"]) == 8
        assert all(v["quad_dsr_pct"] == 0.0 for v in blk["non_adaptive_baselines"].values())
    assert pf["dev36"]["surgical_mutation_gate"]["kill_rate_pct"] == 100.0
    assert pf["dev36"]["surgical_mutation_gate"]["false_positive_rate_pct"] == 0.0
    assert pf["dev36"]["surgical_mutation_gate"]["total_mutants"] >= 800
    assert b_blk["surgical_mutation_gate"]["kill_rate_pct"] == 100.0
    assert b_blk["surgical_mutation_gate"]["total_mutants"] >= 900

    # 2. Out-of-Repo Unseen V01-V04 Vault + Zero Git Leakage + Zero Private IDs in Receipt
    git_aud = json.loads((ROOT / "results" / "git_history_leakage_audit.json").read_text(encoding="utf-8"))
    assert git_aud["CLEAN_ZERO_LEAKAGE"] is True
    assert git_aud["reconstructibility_audit_v6"]["v6_blind_non_reconstructible"] is True
    assert git_aud["reconstructibility_audit_v6"]["unseen_mechanisms_outside_repo"] is True
    b_txt = (ROOT / "results" / "v6_blind_quad36_receipt.json").read_text(encoding="utf-8")
    assert ("fm6_" + "priv_") not in b_txt and (".priv." + "invalid") not in b_txt
    b_rcpt = json.loads(b_txt)
    assert b_rcpt["aggregate_only_zero_private_ids"] is True
    assert b_rcpt["n_models"] >= 5 and b_rcpt["offline_regrade_totals"]["parity_ok"] is True

    # 3. Non-Saturated Cross-Lab Spread, Causal Double Dissociation, k=3, Android 4-Arm & 7-Suite Human Kit
    master = json.loads((ROOT / "results" / "v6_master_summary.json").read_text(encoding="utf-8"))
    assert master["dev36"]["n_models"] >= 6 and master["dev36"]["n_labs"] >= 5
    assert master["dev36"]["leaderboard"][0]["quad_dsr_pct"] < 85.0
    assert master["blind36"]["leaderboard"][0]["quad_dsr_pct"] < 85.0
    assert master["offline_regrade_totals"]["parity_ok"] is True and master["offline_regrade_totals"]["drift"] == 0
    abl = master["signal_ablation"]["pooled"]
    assert abl["mask_quad_dsr_pct"] <= 5.0 and abl["full_vs_mask_ep_mcnemar"]["p"] < 0.001
    assert abl["swap_ep_dsr_pct"] > abl["mask_ep_dsr_pct"] + 30.0
    assert len(master["k3_multitrial"]["models"]) >= 2
    assert len((master.get("android14_4arm") or {}).get("pooled_by_arm") or {}) >= 5

    hum = json.loads((ROOT / "results" / "v6_human_kit_audit.json").read_text(encoding="utf-8"))
    assert hum["zero_fabricated_human_scores"] is True
    assert len(hum["annotator_audits"]) >= 7 and len(hum["solver_oracle_replays"]) >= 7
    assert all(v["all_invariants_passed"] for v in hum["annotator_audits"].values())
    assert all(v["all_passed"] for v in hum["solver_oracle_replays"].values())

    # 4. 8/8 Model-Agnostic CI Gates & Vector Figures
    fal = json.loads((ROOT / "results" / "v34_falsification_ci_report.json").read_text(encoding="utf-8"))
    assert fal["all_gates_passed"] is True and fal["gates_passed_count"] == "8/8"
    assert fal["gates"]["F1_active_tier_non_ceiling"]["model_name_agnostic"] is True
    for fig in ("v6_fig1_quad_triage_android.pdf", "v6_fig2_frontier_causal.pdf", "v6_fig3_android_4arm.pdf"):
        assert (ROOT / "paper" / "figures" / "pdf" / fig).is_file()
    croissant = json.loads((ROOT / "croissant.json").read_text(encoding="utf-8"))
    assert croissant["version"] == "6.0.0"


