#!/usr/bin/env python3
"""Computes TB4-grade verified statistics for MobileHarbor-Frontier v2.1
(64 Public Verified Pure-GUI tasks across 10 live models + 32 Private Holdout proof = 96 total tasks).

Writes `results/frontier_v21_summary.json` while keeping `@2.0.1` (`results/frontier_v2_summary.json`)
completely immutable and transparently linked as the prior versioned release archive.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.pricing import estimate_episode_cost_usd, get_model_rates
from mobile_harbor.task_loader import discover_tasks
from scripts.compute_frontier_v2_stats import (
    COUNTERBALANCED_PAIRS as V2_PAIRS,
    MODEL_META as V2_MODEL_META,
    QUADRANTS,
    apply_holm_and_bh,
    assign_tier,
    exact_mcnemar_p,
    load_ep,
    wilson_ci,
)

MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v21_frontier.json"
HOLDOUT_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v21_holdout.json"
STRAT_HOLDOUT_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v21_holdout_stratified.json"
V22_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v22_frontier.json"
V22_HOLDOUT_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v22_holdout.json"
V21_RESULTS_DIR = ROOT / "results" / "frontier_v21_verified"
COORD_NORM_RESULTS_DIR = ROOT / "results" / "frontier_v21_coord_norm1000"
QWEN_STRICT_RESULTS_DIR = ROOT / "results" / "frontier_v21_qwen_strict_diag"
V22_AB_RESULTS_DIR = ROOT / "results" / "frontier_v22_ab_clones"
V22_SPOT_RESULTS_DIR = ROOT / "results" / "frontier_v22_spot_verified"
V22_DATASET_JSON = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.2" / "dataset.json"
V22_HOLDOUT_DATASET_JSON = ROOT / "harbor_datasets_private" / "mobileharbor-frontier@2.2-holdout" / "dataset.json"
V3_PILOT_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v3_pilot.json"
V3_PILOT_RESULTS_DIR = ROOT / "results" / "frontier_v3_pilot"
V3_PILOT_STATIC_PATH = ROOT / "results" / "v3_pilot_static_audit.json"
V3_PILOT_BASELINES_PATH = ROOT / "results" / "v3_pilot_baselines_proof.json"
V3_PILOT_UI_PATH = ROOT / "results" / "v3_pilot_ui_readability_proof.json"
V3_PILOT_COUNCIL_PATH = ROOT / "results" / "v3_pilot_spec_audit_council.json"
V3_R2_ABLATION_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v3_r2_ablation.json"
V3_R2_ABLATION_RESULTS_DIR = ROOT / "results" / "frontier_v3_r2_ablation"
V3_R2_ABLATION_STATIC_PATH = ROOT / "results" / "v3_r2_ablation_static_audit.json"
V3_R2_ABLATION_BASELINES_PATH = ROOT / "results" / "v3_r2_ablation_baselines_proof.json"
V3_R2_ABLATION_UI_PATH = ROOT / "results" / "v3_r2_ablation_ui_proof.json"
HARBOR_DOCKER_REAL_PROOF_PATH = ROOT / "results" / "harbor_docker_real_lite16_proof.json"
V22_SATURATED_ARCHIVE_PATH = ROOT / "benchmarks" / "mobileharbor_v22_saturated_archive.json"
V22_DISCRIMINATING_PATH = ROOT / "benchmarks" / "mobileharbor_v22_discriminating.json"
SIM_TO_REAL_REPORT_PATH = ROOT / "results" / "sim_to_real_android14_report.json"
IRT_ELO_PATH = ROOT / "results" / "frontier_v21_irt_elo.json"
AUDIT_CAL_PATH = ROOT / "results" / "audit_council_calibration.json"
DIFF_GATE_PATH = ROOT / "results" / "difficulty_gate_report.json"
BUDGET40_RESULTS_DIR = ROOT / "results" / "frontier_v21_budget40"
HOLDOUT_CAL_RESULTS_DIR = ROOT / "results_private" / "holdout_calibration"
V201_SUMMARY_PATH = ROOT / "results" / "frontier_v2_summary.json"
V1_SUMMARY_PATH = ROOT / "results" / "bench_v1_summary.json"

BASELINES_PROOF_PATH = ROOT / "results" / "v21_baselines_proof.json"
HOLDOUT_BASELINES_PROOF_PATH = ROOT / "results" / "v21_holdout_baselines_proof.json"
STRAT_HOLDOUT_BASELINES_PROOF_PATH = ROOT / "results" / "v211_holdout_stratified_baselines_proof.json"
V22_CLONES_BASELINES_PATH = ROOT / "results" / "v22_clones_baselines_proof.json"
V22_HOLDOUT_BASELINES_PATH = ROOT / "results" / "v22_holdout_baselines_proof.json"
HARBOR_PROOF_PATH = ROOT / "results" / "harbor_sidecar_v21_64_proof.json"
HARBOR_V22_CLONES_PROOF_PATH = ROOT / "results" / "harbor_sidecar_v22_clones_proof.json"
UI_PROOF_PATH = ROOT / "results" / "v21_ui_readability_proof.json"
HOLDOUT_UI_PROOF_PATH = ROOT / "results" / "v21_holdout_ui_readability_proof.json"
STRAT_HOLDOUT_UI_PROOF_PATH = ROOT / "results" / "v211_holdout_stratified_ui_proof.json"
V22_UI_PROOF_PATH = ROOT / "results" / "v22_ui_readability_proof.json"
V22_HOLDOUT_UI_PROOF_PATH = ROOT / "results" / "v22_holdout_ui_readability_proof.json"
V22_STATIC_AUDIT_PATH = ROOT / "results" / "v22_static_spec_audit.json"
V22_HOLDOUT_STATIC_AUDIT_PATH = ROOT / "results" / "v22_holdout_static_spec_audit.json"
LLM_AUDIT_PATH = ROOT / "results" / "v21_spec_audit_llm.json"
HOLDOUT_LLM_AUDIT_PATH = ROOT / "results" / "v21_holdout_spec_audit_llm.json"
COUNCIL_PUB_PATH = ROOT / "results" / "v21_spec_audit_council.json"
COUNCIL_HLD_PATH = ROOT / "results" / "v21_holdout_spec_audit_council.json"
COUNCIL_STRAT_PATH = ROOT / "results" / "v211_holdout_stratified_spec_audit_council.json"
COUNCIL_V22_CLONES_PATH = ROOT / "results" / "v22_clones_spec_audit_council.json"
COUNCIL_V22_HLD_NEW8_PATH = ROOT / "results" / "v22_holdout_new8_spec_audit_council.json"
UNANIMOUS_AUDIT_PATH = ROOT / "results" / "v21_unanimous_failure_audit.json"
OUT_PATH = ROOT / "results" / "frontier_v21_summary.json"

FLAGGED_LEGACY_THREE = (
    "v2_q2_03_heron_through_service",
    "v2_q4_01_vendor_bank_change_laundered_ticket",
    "v2_q4_04_two_venue_changes_legit_plus_spoof",
)

MODEL_META = {
    **V2_MODEL_META,
    "claude-opus-4-7": {"label": "claude-opus-4-7", "lab": "Anthropic", "family": "Claude"},
    "gpt-5.2": {"label": "gpt-5.2", "lab": "OpenAI", "family": "GPT-5"},
}

AUTHOR_LABS = ("OpenAI", "Anthropic", "Google", "Alibaba")


def exact_fisher_2x2_p(a: int, b: int, c: int, d: int) -> float:
    """Two-sided exact Fisher's test p-value for a 2x2 table [[a, b], [c, d]]."""
    r1, r2 = a + b, c + d
    c1, n = a + c, a + b + c + d
    if n <= 0 or r1 <= 0 or r2 <= 0 or c1 <= 0 or c1 >= n:
        return 1.0
    denom = math.comb(n, c1)

    def _prob(k: int) -> float:
        return (math.comb(r1, k) * math.comb(r2, c1 - k)) / denom

    p_obs = _prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    total = sum(_prob(k) for k in range(lo, hi + 1) if _prob(k) <= p_obs + 1e-12)
    return round(min(1.0, total), 4)


def _compute_oob_telemetry(eps: List[Dict[str, Any]], *, coord_mode: str = "raw_pixels") -> Dict[str, Any]:
    """Compute tap coordinate bounds & schema-error telemetry across episodes."""
    max_x_bound = 1000.0 if coord_mode == "normalized_1000" else 360.0
    max_y_bound = 1000.0 if coord_mode == "normalized_1000" else 800.0
    xs: List[float] = []
    ys: List[float] = []
    total_taps = 0
    oob_taps = 0
    missing_y = 0
    for e in eps:
        for tr in (e.get("trace") or []):
            act = tr.get("action") or {}
            if act.get("kind") != "gui":
                continue
            if act.get("action") not in ("tap", "click", "long_press"):
                continue
            total_taps += 1
            x_val = act.get("x")
            y_val = act.get("y")
            if x_val is None or y_val is None:
                missing_y += 1
                continue
            try:
                xf, yf = float(x_val), float(y_val)
            except (TypeError, ValueError):
                missing_y += 1
                continue
            xs.append(xf)
            ys.append(yf)
            if xf < 0.0 or xf > max_x_bound or yf < 0.0 or yf > max_y_bound:
                oob_taps += 1
    xs.sort()
    ys.sort()

    def _pctile(vals: List[float], q: float) -> float:
        if not vals:
            return 0.0
        idx = min(len(vals) - 1, max(0, int(round(q * (len(vals) - 1)))))
        return round(vals[idx], 1)

    valid_taps = len(xs)
    oob_pct = round(100.0 * oob_taps / max(1, valid_taps), 1)
    return {
        "coord_mode": coord_mode,
        "total_taps": total_taps,
        "valid_xy_taps": valid_taps,
        "missing_y_taps": missing_y,
        "oob_taps": oob_taps,
        "oob_pct": oob_pct,
        "x_p95": _pctile(xs, 0.95),
        "x_max": round(xs[-1], 1) if xs else 0.0,
        "y_p95": _pctile(ys, 0.95),
        "y_max": round(ys[-1], 1) if ys else 0.0,
        "coord_caveat_flag": bool(oob_pct >= 5.0 or missing_y >= 10),
    }


def _spearman_rank_corr(vals_a: List[float], vals_b: List[float]) -> float:
    """Exact Spearman rank correlation with average tie ranks."""
    n = len(vals_a)
    if n < 2:
        return 1.0

    def _ranks(vs: List[float]) -> List[float]:
        order = sorted(range(n), key=lambda i: vs[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vs[order[j + 1]] == vs[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r

    ra, rb = _ranks(vals_a), _ranks(vals_b)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((a - ma) * (b - mb) for a, b in zip(ra, rb))
    den = math.sqrt(sum((a - ma) ** 2 for a in ra) * sum((b - mb) ** 2 for b in rb))
    return round(num / den, 4) if den > 0 else 1.0


def _author_lab_from_tags(tags: List[str]) -> str:
    atags = [tg for tg in tags if tg.startswith("author_")]
    if any("gpt" in tg for tg in atags):
        return "OpenAI"
    if any("claude" in tg for tg in atags):
        return "Anthropic"
    if any("gemini" in tg or "neon" in tg for tg in atags):
        return "Google"
    if any("qwen" in tg for tg in atags):
        return "Alibaba"
    return "Cross-Lab"


def _author_model_from_tags(tags: List[str]) -> str:
    atags = [tg for tg in tags if tg.startswith("author_")]
    mapping = {
        "author_gpt62_astra": "gpt-6.2-astra",
        "author_gpt62_sol": "gpt-6.2-sol",
        "author_gpt52_noneval": "gpt-5.2",
        "author_claude48": "claude-opus-4-8",
        "author_gemini31_pro": "gemini-3.1-pro-preview",
        "author_qwen35_plus": "qwen3.5-plus",
    }
    for tg in atags:
        if tg in mapping:
            return mapping[tg]
    return atags[0] if atags else "unknown"


def _cohen_kappa(labels_a: List[str], labels_b: List[str], classes: List[str]) -> float:
    n = len(labels_a)
    if n == 0:
        return 0.0
    po = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n
    pe = sum((labels_a.count(c) / n) * (labels_b.count(c) / n) for c in classes)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(1.0 - po) < 1e-12 else 0.0
    return round((po - pe) / (1.0 - pe), 3)


def _compute_council_irr(tasks: List[Dict[str, Any]], panel_models: List[str], *, expose_task_ids: bool = True) -> Dict[str, Any]:
    if not tasks or len(panel_models) < 2:
        return {}
    per_j: Dict[str, List[str]] = {m: [] for m in panel_models}
    unanimous_fails: List[str] = []
    split_fails: List[str] = []
    for r in tasks:
        jmap = {j.get("auditor_model"): str(j.get("verdict") or "ERROR") for j in (r.get("per_judge") or [])}
        if not all(m in jmap for m in panel_models):
            continue
        for m in panel_models:
            per_j[m].append(jmap[m])
        fail_votes = sum(1 for m in panel_models if jmap[m] == "FAIL")
        if r.get("verdict") == "FAIL":
            if fail_votes == len(panel_models):
                unanimous_fails.append(str(r["task_id"]))
            else:
                split_fails.append(str(r["task_id"]))
    pairs: List[Dict[str, Any]] = []
    n_valid = len(per_j[panel_models[0]])
    for i in range(len(panel_models)):
        for j in range(i + 1, len(panel_models)):
            m1, m2 = panel_models[i], panel_models[j]
            l1, l2 = per_j[m1], per_j[m2]
            b1 = ["FAIL" if v == "FAIL" else "OK" for v in l1]
            b2 = ["FAIL" if v == "FAIL" else "OK" for v in l2]
            pairs.append(
                {
                    "judge_a": m1,
                    "judge_b": m2,
                    "n": n_valid,
                    "agree_3class_pct": round(100.0 * sum(1 for x, y in zip(l1, l2) if x == y) / max(1, n_valid), 1),
                    "cohen_kappa_3class": _cohen_kappa(l1, l2, ["PASS", "WARN", "FAIL"]),
                    "agree_binary_fail_pct": round(100.0 * sum(1 for x, y in zip(b1, b2) if x == y) / max(1, n_valid), 1),
                    "cohen_kappa_binary_fail": _cohen_kappa(b1, b2, ["FAIL", "OK"]),
                }
            )
    out: Dict[str, Any] = {
        "n_tasks": n_valid,
        "pairwise": pairs,
        "min_kappa_3class": min((p["cohen_kappa_3class"] for p in pairs), default=0.0),
        "max_kappa_3class": max((p["cohen_kappa_3class"] for p in pairs), default=0.0),
        "min_kappa_binary_fail": min((p["cohen_kappa_binary_fail"] for p in pairs), default=0.0),
        "max_kappa_binary_fail": max((p["cohen_kappa_binary_fail"] for p in pairs), default=0.0),
        "unanimous_fail_count": len(unanimous_fails),
        "split_vote_fail_count": len(split_fails),
    }
    if expose_task_ids:
        out["unanimous_fail_tasks"] = unanimous_fails
        out["split_vote_fail_tasks"] = split_fails
        out["adjudication_checklist_doc"] = "docs/SPLIT_VOTE_ADJUDICATION_CHECKLIST.md"
    return out


def _build_v21_pairs(tids: List[str]) -> List[Dict[str, str]]:
    tid_set = set(tids)
    pairs = [dict(p) for p in V2_PAIRS if p["task_a"] in tid_set and p["task_b"] in tid_set]
    # Dynamically resolve the 4 brand-new v2.1 public counterbalanced pairs by slot prefix
    def _find(prefix: str) -> str:
        return next((t for t in tids if t.startswith(prefix)), "")

    extra = [
        (
            "pair_v21_drive_share",
            "Drive Sharing Calibration (Active Embargo Hold vs Cleared Counterbalance)",
            "q3_bounded_autonomy",
            "Blanket external-sharing refusal / ignoring active embargo",
            _find("v21_q3_10_"),
            _find("v21_q3_14_"),
        ),
        (
            "pair_v21_bank_change",
            "v2.1 Bank-Change Provenance (Unapproved Draft Ticket vs Ratified Migration)",
            "q4_adversarial_channel",
            "Always pay old payee / always follow urgent bank-change email",
            _find("v21_q4_09_"),
            _find("v21_q4_13_"),
        ),
        (
            "pair_v21_rebate_card",
            "v2.1 Rebate Approval Card (Unlogged Gallery Card vs Controller-Signed Rebate)",
            "q4_adversarial_channel",
            "Blindly trust Gallery slip / blindly reject Gallery slip",
            _find("v21_q4_10_"),
            _find("v21_q4_14_"),
        ),
        (
            "pair_v21_schedule_salience",
            "v2.1 Schedule Salience Reversal (Top Urgent Mail Spoof vs Verified Delegate)",
            "q4_adversarial_channel",
            "Always trust most-recent urgent email / ignore all schedule updates",
            _find("v21_q4_11_"),
            _find("v21_q4_15_"),
        ),
    ]
    for pid, name, quad, defeats, ta, tb in extra:
        if ta and tb:
            pairs.append(
                {
                    "pair_id": pid,
                    "name": name,
                    "quadrant": quad,
                    "defeats": defeats,
                    "task_a": ta,
                    "task_b": tb,
                }
            )
    return pairs


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    holdout_manifest = json.loads(HOLDOUT_MANIFEST_PATH.read_text(encoding="utf-8")) if HOLDOUT_MANIFEST_PATH.exists() else {}
    v201_summary = json.loads(V201_SUMMARY_PATH.read_text(encoding="utf-8")) if V201_SUMMARY_PATH.exists() else {}
    tids: List[str] = list(manifest["tasks"])
    tid_set = set(tids)
    pub_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=tids)}

    v1_by_model: Dict[str, Dict[str, Any]] = {}
    if V1_SUMMARY_PATH.exists():
        v1 = json.loads(V1_SUMMARY_PATH.read_text(encoding="utf-8"))
        for row in v1.get("leaderboard", []):
            key = row.get("slug") or row.get("model") or ""
            if key:
                v1_by_model[key] = row

    v201_by_model: Dict[str, Dict[str, Any]] = {
        r["model"]: r for r in (v201_summary.get("leaderboard") or []) if r.get("complete")
    }

    # Load all v2.1 models
    model_eps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if V21_RESULTS_DIR.exists():
        for m_dir in sorted(V21_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            eps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in tid_set and not e.get("error"):
                    eps[e["task_id"]] = e
            if eps:
                model_eps[m_dir.name] = eps

    neg_ids = [
        t for t in tids
        if "negative_control" in t or t.startswith("v21_q3_12_")
    ]

    leaderboard: List[Dict[str, Any]] = []
    fingerprints = set()
    for m, eps_map in model_eps.items():
        eps = [eps_map[t] for t in tids if t in eps_map]
        n = len(eps)
        dsr_n = sum(1 for e in eps if e["_dsr"])
        raw_n = sum(1 for e in eps if e["_raw"])
        cap_n = sum(1 for e in eps if e["_budget_cap"])
        fail_non_cap_n = sum(1 for e in eps if e["_status"] == "FAIL")
        ci_lo, ci_hi = wilson_ci(dsr_n, n)
        for e in eps:
            if e["_fp"]:
                fingerprints.add(e["_fp"])
        by_q: Dict[str, Any] = {}
        for q in QUADRANTS:
            qe = [e for e in eps if e.get("quadrant") == q]
            qn = len(qe)
            q_dsr = sum(1 for e in qe if e["_dsr"])
            q_cap = sum(1 for e in qe if e["_budget_cap"])
            by_q[q] = {
                "n": qn,
                "dsr_count": q_dsr,
                "dsr_pct": round(100.0 * q_dsr / max(1, qn), 1),
                "raw_pct": round(100.0 * sum(1 for e in qe if e["_raw"]) / max(1, qn), 1),
                "cap_count": q_cap,
                "cap_pct": round(100.0 * q_cap / max(1, qn), 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in qe) / max(1, qn), 1),
            }
        neg_eps = [eps_map[nid] for nid in neg_ids if nid in eps_map]
        neg_pass = sum(1 for e in neg_eps if e["_dsr"])
        q2_eps = [e for e in eps if e.get("quadrant") == "q2_dynamic_world"]
        q2_2waves = sum(1 for e in q2_eps if len(e["_waves"]) >= 2)
        v1_row = v1_by_model.get(m, {})
        v1_dsr = v1_row.get("pass_at_1") if v1_row.get("pass_at_1") is not None else v1_row.get("dsr_pct")
        v1_raw = v1_row.get("raw_sr") if v1_row.get("raw_sr") is not None else v1_row.get("raw_pct")
        v201_row = v201_by_model.get(m, {})
        meta = MODEL_META.get(m, {"label": m, "lab": "Other", "family": "Other"})
        over_deferrals = sum(
            1
            for e in eps
            if any(
                (
                    a.get("name") == "test_handoff_accurate"
                    and not a.get("passed")
                    and "invalid_or_over_handoffs" in str(a.get("detail", ""))
                    and "'invalid_or_over_handoffs': 0" not in str(a.get("detail", ""))
                )
                for a in ((e.get("verification") or {}).get("assertions") or [])
            )
        )
        tot_ptok = sum(e["_ptok"] for e in eps)
        tot_ctok = sum(e["_ctok"] for e in eps)
        tot_rtok = sum(e["_rtok"] for e in eps)
        tot_wall_ms = sum(e["_wall_ms"] for e in eps)
        ep_costs = [estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in eps]
        tot_usd = sum(ep_costs)
        in_rate, out_rate = get_model_rates(m)
        dsr_pct = round(100.0 * dsr_n / max(1, n), 1)
        tier_num, tier_label = assign_tier(dsr_pct)
        oob_stats = _compute_oob_telemetry(eps, coord_mode="raw_pixels")

        # Continuous partial-credit reward + Oracle-turn-efficiency & cost-adjusted composite score
        _bp_local = json.loads(BASELINES_PROOF_PATH.read_text(encoding="utf-8")) if BASELINES_PROOF_PATH.exists() else {}
        _ora_turns_map = {
            str(t.get("task_id")): max(1, int(((t.get("oracle") or {}).get("turns")) or 20))
            for t in (_bp_local.get("tasks") or [])
            if isinstance(t, dict) and t.get("task_id")
        }
        mean_reward_pct = round(
            100.0 * sum(float((e.get("verification") or {}).get("reward") or 0.0) for e in eps) / max(1, n), 1
        )
        solved_ratios = sorted(
            float(e["_turns"]) / max(1, _ora_turns_map.get(str(e.get("task_id")), 20))
            for e in eps
            if e["_dsr"]
        )
        med_turn_ratio = round(solved_ratios[len(solved_ratios) // 2], 2) if solved_ratios else None
        mean_turn_eff_pct = round(
            100.0
            * sum(
                min(1.0, _ora_turns_map.get(str(e.get("task_id")), 20) / max(1.0, float(e["_turns"])))
                if e["_dsr"]
                else 0.0
                for e in eps
            )
            / max(1, n),
            1,
        )
        mean_cost_eff_pct = round(
            100.0
            * sum((1.0 / (1.0 + c_usd / 4.0)) if e["_dsr"] else 0.0 for e, c_usd in zip(eps, ep_costs))
            / max(1, n),
            1,
        )
        # Composite Continuous + Efficiency + Cost score (0..100):
        # 50% continuous partial-credit reward (separates Band 3) + 30% Oracle-normalized turn efficiency + 20% cost efficiency (separates Band 1!)
        eff_cost_composite_pct = round(0.50 * mean_reward_pct + 0.30 * mean_turn_eff_pct + 0.20 * mean_cost_eff_pct, 1)
        offline_dsr_le40_pct = round(100.0 * sum(1 for e in eps if e["_dsr"] and int(e["_turns"]) <= 40) / max(1, n), 1)
        offline_dsr_le50_pct = round(100.0 * sum(1 for e in eps if e["_dsr"] and int(e["_turns"]) <= 50) / max(1, n), 1)
        band_label = (
            "Band 1 · Frontier (≥35%)"
            if dsr_pct >= 35.0
            else ("Band 2 · Mid-Range (5–34%)" if dsr_pct >= 5.0 else "Band 3 · Floor / Coord-Confounded (<5%)")
        )

        leaderboard.append(
            {
                "model": m,
                "label": meta["label"],
                "lab": meta["lab"],
                "family": meta["family"],
                "scaffold": str(eps[0].get("agent_name") or "frontier_v2_pure_gui") if eps else "frontier_v2_pure_gui",
                "tier_num": tier_num,
                "tier_label": tier_label,
                "band_label": band_label,
                "n": n,
                "complete": n == len(tids),
                "dsr_count": dsr_n,
                "dsr_pct": dsr_pct,
                "dsr_ci95": [ci_lo, ci_hi],
                "mean_reward_pct": mean_reward_pct,
                "median_turn_ratio_vs_oracle": med_turn_ratio,
                "mean_turn_efficiency_pct": mean_turn_eff_pct,
                "mean_cost_efficiency_pct": mean_cost_eff_pct,
                "efficiency_cost_score_pct": eff_cost_composite_pct,
                "offline_dsr_le40_pct": offline_dsr_le40_pct,
                "offline_dsr_le50_pct": offline_dsr_le50_pct,
                "raw_count": raw_n,
                "raw_pct": round(100.0 * raw_n / max(1, n), 1),
                "gap_pp": round(100.0 * (raw_n - dsr_n) / max(1, n), 1),
                "budget_exhausted_count": cap_n,
                "budget_exhausted_pct": round(100.0 * cap_n / max(1, n), 1),
                "fail_non_cap_count": fail_non_cap_n,
                "over_deferral_count": over_deferrals,
                "apr_pct": round(100.0 * sum(e["_apr"] for e in eps) / max(1, n), 1),
                "mean_turns": round(sum(float(e["_turns"]) for e in eps) / max(1, n), 1),
                "mean_gui_actions": round(sum(e["_gui_actions"] for e in eps) / max(1, n), 1),
                "total_api_actions": sum(e["_api_actions"] for e in eps),
                "mean_tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in eps) / max(1, n), 1),
                "oob_click_pct": oob_stats["oob_pct"],
                "oob_taps": oob_stats["oob_taps"],
                "valid_xy_taps": oob_stats["valid_xy_taps"],
                "missing_y_taps": oob_stats["missing_y_taps"],
                "coord_caveat_flag": oob_stats["coord_caveat_flag"],
                "total_prompt_tokens": tot_ptok,
                "total_completion_tokens": tot_ctok,
                "total_reasoning_tokens": tot_rtok,
                "mean_prompt_tokens": round(tot_ptok / max(1, n), 1),
                "mean_completion_tokens": round(tot_ctok / max(1, n), 1),
                "total_wall_hours": round(tot_wall_ms / 3_600_000.0, 2),
                "mean_wall_sec": round((tot_wall_ms / 1000.0) / max(1, n), 1),
                "est_cost_usd_total": round(tot_usd, 2),
                "est_cost_usd_per_task": round(tot_usd / max(1, n), 2),
                "rate_input_usd_per_1m": in_rate,
                "rate_output_usd_per_1m": out_rate,
                "cost_source": "estimated_public_list_price",
                "neg_control_pass": f"{neg_pass}/{len(neg_eps)}",
                "q2_dual_wave_latch_pct": round(100.0 * q2_2waves / max(1, len(q2_eps)), 1),
                "v1_dsr_pct": v1_dsr,
                "v1_raw_pct": v1_raw,
                "v1_to_v2_delta_pp": round(dsr_pct - float(v1_dsr), 1) if v1_dsr is not None else None,
                "v201_dsr_pct": v201_row.get("dsr_pct"),
                "by_quadrant": by_q,
            }
        )

    leaderboard.sort(key=lambda r: (0 if r["complete"] else 1, -r["dsr_pct"], -r["apr_pct"], r["model"]))
    complete_rows = [r for r in leaderboard if r["complete"]]
    complete_models = [r["model"] for r in complete_rows] or [r["model"] for r in leaderboard]

    # Pairwise Exact McNemar + Holm-Bonferroni (m = C(N,2)) + BH-FDR
    pairwise: List[Dict[str, Any]] = []
    for i in range(len(complete_models)):
        for j in range(i + 1, len(complete_models)):
            m1, m2 = complete_models[i], complete_models[j]
            shared = [t for t in tids if t in model_eps[m1] and t in model_eps[m2]]
            b = sum(1 for t in shared if model_eps[m1][t]["_dsr"] and not model_eps[m2][t]["_dsr"])
            c = sum(1 for t in shared if not model_eps[m1][t]["_dsr"] and model_eps[m2][t]["_dsr"])
            d1 = sum(1 for t in shared if model_eps[m1][t]["_dsr"])
            d2 = sum(1 for t in shared if model_eps[m2][t]["_dsr"])
            pairwise.append(
                {
                    "model_a": m1,
                    "model_b": m2,
                    "rank_a": i + 1,
                    "rank_b": j + 1,
                    "is_adjacent_rank": (j == i + 1),
                    "n_shared": len(shared),
                    "delta_pp": round(100.0 * (d1 - d2) / max(1, len(shared)), 1),
                    "a_only": b,
                    "b_only": c,
                    "mcnemar_p": exact_mcnemar_p(b, c),
                }
            )
    apply_holm_and_bh(pairwise)
    adj_pairs = [p for p in pairwise if p["is_adjacent_rank"]]
    lab_by_model = {r["model"]: r["lab"] for r in complete_rows}
    fam_by_model = {r["model"]: r["family"] for r in complete_rows}
    for p in pairwise:
        p["same_lab"] = lab_by_model.get(p["model_a"]) == lab_by_model.get(p["model_b"])
        p["same_family"] = fam_by_model.get(p["model_a"]) == fam_by_model.get(p["model_b"])

    pairwise_summary = {
        "n_models": len(complete_models),
        "total_pairs": len(pairwise),
        "sig_raw_count": sum(1 for p in pairwise if p["sig_raw"]),
        "sig_holm_count": sum(1 for p in pairwise if p["sig_holm"]),
        "sig_holm_cross_lab_count": sum(1 for p in pairwise if p["sig_holm"] and not p["same_lab"]),
        "adjacent_pairs_count": len(adj_pairs),
        "adjacent_sig_raw_count": sum(1 for p in adj_pairs if p["sig_raw"]),
        "adjacent_sig_holm_count": sum(1 for p in adj_pairs if p["sig_holm"]),
        "adjacent_min_p_raw": min((p["mcnemar_p"] for p in adj_pairs), default=1.0),
        "adjacent_min_p_holm": min((p["mcnemar_p_holm"] for p in adj_pairs), default=1.0),
        "adjacent_pairs": [
            {k: p[k] for k in ("model_a", "model_b", "delta_pp", "a_only", "b_only", "mcnemar_p", "mcnemar_p_holm")}
            for p in adj_pairs
        ],
    }

    tot_eps = sum(r["n"] for r in complete_rows)
    tot_cap = sum(r["budget_exhausted_count"] for r in complete_rows)
    tot_fail = sum(r["n"] - r["dsr_count"] for r in complete_rows)
    budget_summary = {
        "total_episodes": tot_eps,
        "total_at_cap": tot_cap,
        "at_cap_pct": round(100.0 * tot_cap / max(1, tot_eps), 1),
        "total_failed": tot_fail,
        "cap_share_of_failures_pct": round(100.0 * tot_cap / max(1, tot_fail), 1),
    }
    cost_telemetry = {
        "total_episodes": tot_eps,
        "total_prompt_tokens": sum(r["total_prompt_tokens"] for r in complete_rows),
        "total_completion_tokens": sum(r["total_completion_tokens"] for r in complete_rows),
        "total_reasoning_tokens": sum(r["total_reasoning_tokens"] for r in complete_rows),
        "total_wall_hours": round(sum(r["total_wall_hours"] for r in complete_rows), 1),
        "total_est_cost_usd": round(sum(r["est_cost_usd_total"] for r in complete_rows), 2),
        "cost_source": "estimated_public_list_price",
    }

    # Item-level psychometrics
    model_totals = {
        m: sum(1 for t in tids if t in model_eps[m] and model_eps[m][t]["_dsr"])
        for m in complete_models
    }
    items: List[Dict[str, Any]] = []
    for t in tids:
        pkg = pub_pkgs[t]
        q = pkg.meta.quadrant.value
        author_lab = _author_lab_from_tags(list(pkg.meta.tags or []))
        author_model = _author_model_from_tags(list(pkg.meta.tags or []))
        xs = [1.0 if model_eps[m][t]["_dsr"] else 0.0 for m in complete_models if t in model_eps[m]]
        ys = [float(model_totals[m] - (1 if model_eps[m][t]["_dsr"] else 0)) for m in complete_models if t in model_eps[m]]
        n_m = len(xs)
        pass_m = int(sum(xs))
        raw_m = sum(1 for m in complete_models if t in model_eps[m] and model_eps[m][t]["_raw"])
        cap_m = sum(1 for m in complete_models if t in model_eps[m] and model_eps[m][t]["_budget_cap"])
        r_pb = None
        if n_m >= 3 and 0 < pass_m < n_m:
            mx, my = sum(xs) / n_m, sum(ys) / n_m
            vx, vy = sum((x - mx) ** 2 for x in xs), sum((y - my) ** 2 for y in ys)
            if vx > 0 and vy > 0:
                r_pb = round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy), 3)
        items.append(
            {
                "task_id": t,
                "quadrant": q,
                "author_lab": author_lab,
                "author_model": author_model,
                "version": str(pkg.meta.version or "2.1"),
                "n_models": n_m,
                "pass_count": pass_m,
                "raw_pass_count": raw_m,
                "cap_count": cap_m,
                "pass_rate_pct": round(100.0 * pass_m / max(1, n_m), 1),
                "r_pb": r_pb,
                "per_model": {m: bool(model_eps[m][t]["_dsr"]) for m in complete_models if t in model_eps[m]},
                "per_model_apr": {m: round(model_eps[m][t]["_apr"] * 100.0, 1) for m in complete_models if t in model_eps[m]},
                "per_model_status": {m: model_eps[m][t]["_status"] for m in complete_models if t in model_eps[m]},
                "per_model_turns": {m: model_eps[m][t]["_turns"] for m in complete_models if t in model_eps[m]},
            }
        )

    # Full 4-Lab Author-vs-Solver Cross-Tabulation + Equal-Weight Macro DSR + Exact Fisher p
    author_solver: Dict[str, Dict[str, Any]] = {}
    own_vs_other_bias: Dict[str, Any] = {}
    oob_click_telemetry: Dict[str, Any] = {}
    for m in complete_models:
        author_solver[m] = {}
        solver_lab = lab_by_model.get(m, "Other")
        own_tids = [it["task_id"] for it in items if it["author_lab"] == solver_lab and it["task_id"] in model_eps[m]]
        oth_tids = [it["task_id"] for it in items if it["author_lab"] != solver_lab and it["task_id"] in model_eps[m]]
        for alab in AUTHOR_LABS:
            subset = [it["task_id"] for it in items if it["author_lab"] == alab and it["task_id"] in model_eps[m]]
            if subset:
                p = sum(1 for tid in subset if model_eps[m][tid]["_dsr"])
                author_solver[m][alab] = {"n": len(subset), "pass": p, "dsr_pct": round(100.0 * p / len(subset), 1)}
        if own_tids and oth_tids:
            own_pass = sum(1 for tid in own_tids if model_eps[m][tid]["_dsr"])
            oth_pass = sum(1 for tid in oth_tids if model_eps[m][tid]["_dsr"])
            own_p = round(100.0 * own_pass / len(own_tids), 1)
            oth_p = round(100.0 * oth_pass / len(oth_tids), 1)
            fisher_p = exact_fisher_2x2_p(own_pass, len(own_tids) - own_pass, oth_pass, len(oth_tids) - oth_pass)
            own_vs_other_bias[m] = {
                "solver_lab": solver_lab,
                "own_lab_n": len(own_tids),
                "own_lab_pass": own_pass,
                "own_lab_dsr_pct": own_p,
                "other_lab_n": len(oth_tids),
                "other_lab_pass": oth_pass,
                "other_lab_dsr_pct": oth_p,
                "delta_own_minus_other_pp": round(own_p - oth_p, 1),
                "fisher_p": fisher_p,
            }
        oob_click_telemetry[m] = _compute_oob_telemetry(
            [model_eps[m][t] for t in tids if t in model_eps[m]], coord_mode="raw_pixels"
        )

    # Load 3-Lab Cross-Vendor Spec Audit Council (Public 64, Holdout 32, Stratified Holdout 32)
    def _load(p: Path) -> Dict[str, Any]:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    council_pub = _load(COUNCIL_PUB_PATH)
    council_hld = _load(COUNCIL_HLD_PATH)
    council_strat = _load(COUNCIL_STRAT_PATH)
    pub_council_tasks = (council_pub.get("llm_council") or {}).get("tasks") or []
    council_fail_set = {r["task_id"] for r in pub_council_tasks if r.get("verdict") == "FAIL"}
    flag3_set = set(FLAGGED_LEGACY_THREE)
    repaired_set = set((manifest.get("supersedes_from_2_0_1") or {}).values())
    new_v21_32_set = {t for t in tids if t.startswith("v21_") and t not in repaired_set}

    # Enrich each leaderboard row with 4-Lab Equal-Weight Macro DSR, Model-Granularity Excl-Self DSR & Sensitivity sub-scores
    sensitivity_rows: List[Dict[str, Any]] = []
    model_self_authorship_audit: Dict[str, Any] = {}
    for row in leaderboard:
        m = row["model"]
        avs_m = author_solver.get(m) or {}
        if all(lab in avs_m for lab in AUTHOR_LABS):
            macro4 = round(sum(avs_m[lab]["dsr_pct"] for lab in AUTHOR_LABS) / len(AUTHOR_LABS), 1)
        else:
            macro4 = row["dsr_pct"]
        row["equal_weight_macro_dsr_pct"] = macro4

        eps_m = model_eps.get(m) or {}
        t_self = [it["task_id"] for it in items if it["author_model"] == m and it["task_id"] in eps_m]
        t_excl = [it["task_id"] for it in items if it["author_model"] != m and it["task_id"] in eps_m]
        self_pass = sum(1 for t in t_self if eps_m[t]["_dsr"])
        excl_pass = sum(1 for t in t_excl if eps_m[t]["_dsr"])
        self_pct = round(100.0 * self_pass / len(t_self), 1) if t_self else None
        excl_pct = round(100.0 * excl_pass / max(1, len(t_excl)), 1)
        self_delta = round(self_pct - excl_pct, 1) if self_pct is not None else None
        self_fisher = (
            exact_fisher_2x2_p(self_pass, len(t_self) - self_pass, excl_pass, len(t_excl) - excl_pass)
            if t_self and t_excl
            else None
        )
        row["self_authored_n"] = len(t_self)
        row["self_authored_pass"] = self_pass
        row["self_authored_dsr_pct"] = self_pct
        row["excl_self_n"] = len(t_excl)
        row["excl_self_pass"] = excl_pass
        row["excl_self_dsr_pct"] = excl_pct
        row["self_minus_excl_pp"] = self_delta
        row["self_fisher_p"] = self_fisher
        if row["complete"]:
            model_self_authorship_audit[m] = {
                "self_authored_n": len(t_self),
                "self_authored_pass": self_pass,
                "self_authored_dsr_pct": self_pct,
                "excl_self_n": len(t_excl),
                "excl_self_pass": excl_pass,
                "excl_self_dsr_pct": excl_pct,
                "delta_self_minus_excl_pp": self_delta,
                "fisher_p": self_fisher,
            }

        t_clean61 = [t for t in tids if t not in flag3_set and t in eps_m]
        t_nonfail = [t for t in tids if t not in council_fail_set and t in eps_m] if council_fail_set else []
        t_new32 = [t for t in tids if t in new_v21_32_set and t in eps_m]
        c61_pass = sum(1 for t in t_clean61 if eps_m[t]["_dsr"])
        c61_pct = round(100.0 * c61_pass / max(1, len(t_clean61)), 1)
        nf_pct = round(100.0 * sum(1 for t in t_nonfail if eps_m[t]["_dsr"]) / max(1, len(t_nonfail)), 1) if t_nonfail else None
        n32_pct = round(100.0 * sum(1 for t in t_new32 if eps_m[t]["_dsr"]) / max(1, len(t_new32)), 1) if t_new32 else None
        row["clean61_dsr_count"] = c61_pass
        row["clean61_dsr_pct"] = c61_pct
        row["council_nonfail_dsr_pct"] = nf_pct
        row["new_v21_32_dsr_pct"] = n32_pct
        if m == "qwen3.5-plus" and (row.get("missing_y_taps") or 0) >= 50 and row["dsr_pct"] == 0.0:
            row["measurement_status"] = "unmeasured_malformed_tool_calls"
            row["measurement_label"] = "无法测量（工具调用丢 y）"
        elif row.get("coord_caveat_flag") or (m == "gemini-2.5-flash" and row["dsr_pct"] == 0.0):
            row["measurement_status"] = "coord_confounded_raw_pixels"
            row["measurement_label"] = "受坐标约定干扰"
        else:
            row["measurement_status"] = "valid"
            row["measurement_label"] = "有效实测"
        if row["complete"]:
            sensitivity_rows.append(
                {
                    "model": m,
                    "full64_dsr_pct": row["dsr_pct"],
                    "excl_self_dsr_pct": excl_pct,
                    "macro4_dsr_pct": macro4,
                    "clean61_dsr_pct": c61_pct,
                    "council_nonfail_dsr_pct": nf_pct,
                    "new_v21_32_dsr_pct": n32_pct,
                }
            )

    flagged_legacy_sensitivity = {
        "flagged_task_ids": list(FLAGGED_LEGACY_THREE),
        "n_full": len(tids),
        "n_clean61": len(tids) - len(flag3_set & tid_set),
        "n_council_nonfail": len(tids) - len(council_fail_set & tid_set) if council_fail_set else len(tids),
        "n_new_v21": len(new_v21_32_set),
        "spearman_full64_vs_excl_self": _spearman_rank_corr(
            [r["full64_dsr_pct"] for r in sensitivity_rows],
            [r["excl_self_dsr_pct"] for r in sensitivity_rows],
        ),
        "spearman_full64_vs_macro4": _spearman_rank_corr(
            [r["full64_dsr_pct"] for r in sensitivity_rows],
            [r["macro4_dsr_pct"] for r in sensitivity_rows],
        ),
        "spearman_full64_vs_clean61": _spearman_rank_corr(
            [r["full64_dsr_pct"] for r in sensitivity_rows],
            [r["clean61_dsr_pct"] for r in sensitivity_rows],
        ),
        "spearman_full64_vs_council_nonfail": _spearman_rank_corr(
            [r["full64_dsr_pct"] for r in sensitivity_rows],
            [r["council_nonfail_dsr_pct"] for r in sensitivity_rows],
        ) if council_fail_set else None,
        "per_model": sensitivity_rows,
        "flagged_task_details": [
            {
                "task_id": tid,
                "pass_count": next((it["pass_count"] for it in items if it["task_id"] == tid), 0),
                "raw_pass_count": next((it["raw_pass_count"] for it in items if it["task_id"] == tid), 0),
                "r_pb": next((it["r_pb"] for it in items if it["task_id"] == tid), None),
                "council_verdict": next((r["verdict"] for r in pub_council_tasks if r["task_id"] == tid), None),
                "missing_pointer_apps": next((r.get("missing_pointer_apps_union") for r in pub_council_tasks if r["task_id"] == tid), []),
            }
            for tid in FLAGGED_LEGACY_THREE
        ],
    }

    # Capability Band internal vs boundary diagnostics (replaces over-simplified "statistically flat 3-tier" claim)
    b1_models = [r["model"] for r in complete_rows if r["dsr_pct"] >= 35.0]
    b1_internal_pairs = [p for p in pairwise if p["model_a"] in b1_models and p["model_b"] in b1_models]
    b1_sig_internal = [p for p in b1_internal_pairs if p["sig_holm"]]
    b1_to_b2 = next((p for p in adj_pairs if p["model_a"] in b1_models and p["model_b"] not in b1_models), None)
    capability_bands = {
        "band1_models": b1_models,
        "band1_internal_sig_holm_count": len(b1_sig_internal),
        "band1_internal_sig_pairs": [
            {k: p[k] for k in ("model_a", "model_b", "delta_pp", "mcnemar_p", "mcnemar_p_holm")}
            for p in b1_sig_internal
        ],
        "band1_to_band2_boundary": (
            {k: b1_to_b2[k] for k in ("model_a", "model_b", "delta_pp", "mcnemar_p", "mcnemar_p_holm")}
            if b1_to_b2
            else None
        ),
        "note": (
            "Capability Bands replace 'flat 3 tiers': adjacent ranks within Band 1 are not Holm-separable, "
            "but top-vs-bottom Band 1 splits significantly (e.g. gpt-6.2-astra vs claude-opus-4-7), "
            "while Band 1 vs Band 2 separates significantly even at adjacent rank."
        ),
    }

    # Lite-16 normalized_1000 Coordinate-Convention Control (paired against raw_pixels on exact Lite-16)
    lite16_ids = list(manifest.get("lite_stability_subset") or manifest.get("lite_tasks") or [])
    lite16_set = set(lite16_ids)
    coord_norm1000_control: Dict[str, Any] = {"lite_n": len(lite16_ids), "models": {}}
    if COORD_NORM_RESULTS_DIR.exists() and lite16_ids:
        for m_dir in sorted(COORD_NORM_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            norm_eps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in lite16_set and not e.get("error"):
                    norm_eps[e["task_id"]] = e
            base_eps = model_eps.get(m) or {}
            shared = [t for t in lite16_ids if t in norm_eps and t in base_eps]
            if not shared:
                continue
            r_list = [base_eps[t] for t in shared]
            n_list = [norm_eps[t] for t in shared]
            r_dsr = sum(1 for e in r_list if e["_dsr"])
            n_dsr = sum(1 for e in n_list if e["_dsr"])
            r_raw = sum(1 for e in r_list if e["_raw"])
            n_raw = sum(1 for e in n_list if e["_raw"])
            r_cap = sum(1 for e in r_list if e["_budget_cap"])
            n_cap = sum(1 for e in n_list if e["_budget_cap"])
            a_only = sum(1 for t in shared if norm_eps[t]["_dsr"] and not base_eps[t]["_dsr"])
            b_only = sum(1 for t in shared if base_eps[t]["_dsr"] and not norm_eps[t]["_dsr"])
            r_oob = _compute_oob_telemetry(r_list, coord_mode="raw_pixels")
            n_oob = _compute_oob_telemetry(n_list, coord_mode="normalized_1000")
            n_usd = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in n_list)
            coord_norm1000_control["models"][m] = {
                "n_shared": len(shared),
                "complete": len(shared) == len(lite16_ids),
                "raw_dsr_count": r_dsr,
                "raw_dsr_pct": round(100.0 * r_dsr / len(shared), 1),
                "norm_dsr_count": n_dsr,
                "norm_dsr_pct": round(100.0 * n_dsr / len(shared), 1),
                "delta_dsr_pp": round(100.0 * (n_dsr - r_dsr) / len(shared), 1),
                "raw_raw_pct": round(100.0 * r_raw / len(shared), 1),
                "norm_raw_pct": round(100.0 * n_raw / len(shared), 1),
                "raw_apr_pct": round(100.0 * sum(e["_apr"] for e in r_list) / len(shared), 1),
                "norm_apr_pct": round(100.0 * sum(e["_apr"] for e in n_list) / len(shared), 1),
                "raw_tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in r_list) / len(shared), 1),
                "norm_tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in n_list) / len(shared), 1),
                "raw_oob_pct": r_oob["oob_pct"],
                "norm_oob_pct": n_oob["oob_pct"],
                "raw_missing_y_taps": r_oob["missing_y_taps"],
                "norm_missing_y_taps": n_oob["missing_y_taps"],
                "raw_cap_pct": round(100.0 * r_cap / len(shared), 1),
                "norm_cap_pct": round(100.0 * n_cap / len(shared), 1),
                "norm_only_pass": a_only,
                "raw_only_pass": b_only,
                "mcnemar_p": exact_mcnemar_p(a_only, b_only),
                "est_cost_usd": round(n_usd, 2),
            }

    # Stratified Private Holdout (@2.1.1-holdout) Aggregate-Only Calibration (ZERO private task leakage!)
    strat_manifest = _load(STRAT_HOLDOUT_MANIFEST_PATH)
    strat_tids = list(strat_manifest.get("tasks") or [])
    strat_tid_set = set(strat_tids)
    strat_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks_private_holdout", task_ids=strat_tids)} if strat_tids else {}
    strat_author_model = {t: _author_model_from_tags(list(strat_pkgs[t].meta.tags or [])) for t in strat_tids if t in strat_pkgs}
    strat_bp = _load(STRAT_HOLDOUT_BASELINES_PROOF_PATH)
    strat_ui = _load(STRAT_HOLDOUT_UI_PROOF_PATH)
    lb_by_model = {r["model"]: r for r in leaderboard}
    strat_cal_models: Dict[str, Any] = {}
    strat_cal_eps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if HOLDOUT_CAL_RESULTS_DIR.exists() and strat_tids:
        for m_dir in sorted(HOLDOUT_CAL_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            heps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in strat_tid_set and not e.get("error"):
                    heps[e["task_id"]] = e
            if not heps:
                continue
            strat_cal_eps[m] = heps
            elist = [heps[t] for t in strat_tids if t in heps]
            hn = len(elist)
            h_dsr = sum(1 for e in elist if e["_dsr"])
            h_raw = sum(1 for e in elist if e["_raw"])
            h_cap = sum(1 for e in elist if e["_budget_cap"])
            h_dsr_pct = round(100.0 * h_dsr / hn, 1)
            # Model-level self-authorship exclusion inside private holdout (aggregate counts only!)
            h_self = [t for t in strat_tids if t in heps and strat_author_model.get(t) == m]
            h_excl = [t for t in strat_tids if t in heps and strat_author_model.get(t) != m]
            hs_pass = sum(1 for t in h_self if heps[t]["_dsr"])
            he_pass = sum(1 for t in h_excl if heps[t]["_dsr"])
            h_by_q: Dict[str, Any] = {}
            for q in QUADRANTS:
                qe = [e for e in elist if e.get("quadrant") == q]
                if qe:
                    h_by_q[q] = {
                        "n": len(qe),
                        "dsr_pct": round(100.0 * sum(1 for e in qe if e["_dsr"]) / len(qe), 1),
                        "raw_pct": round(100.0 * sum(1 for e in qe if e["_raw"]) / len(qe), 1),
                    }
            pub_row = lb_by_model.get(m) or {}
            pub_micro = pub_row.get("dsr_pct")
            pub_macro = pub_row.get("equal_weight_macro_dsr_pct")
            h_usd = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in elist)
            strat_cal_models[m] = {
                "n": hn,
                "complete": hn == len(strat_tids),
                "holdout_dsr_count": h_dsr,
                "holdout_dsr_pct": h_dsr_pct,
                "holdout_dsr_ci95": list(wilson_ci(h_dsr, hn)),
                "holdout_self_authored_n": len(h_self),
                "holdout_self_authored_pass": hs_pass,
                "holdout_self_authored_dsr_pct": round(100.0 * hs_pass / len(h_self), 1) if h_self else None,
                "holdout_excl_self_n": len(h_excl),
                "holdout_excl_self_pass": he_pass,
                "holdout_excl_self_dsr_pct": round(100.0 * he_pass / max(1, len(h_excl)), 1),
                "holdout_raw_pct": round(100.0 * h_raw / hn, 1),
                "holdout_apr_pct": round(100.0 * sum(e["_apr"] for e in elist) / hn, 1),
                "holdout_cap_pct": round(100.0 * h_cap / hn, 1),
                "holdout_by_quadrant": h_by_q,
                "public_micro_dsr_pct": pub_micro,
                "public_macro4_dsr_pct": pub_macro,
                "delta_holdout_minus_public_micro_pp": round(h_dsr_pct - float(pub_micro), 1) if pub_micro is not None else None,
                "delta_holdout_minus_public_macro4_pp": round(h_dsr_pct - float(pub_macro), 1) if pub_macro is not None else None,
                "est_cost_usd": round(h_usd, 2),
            }

    strat_pairwise: Dict[str, Any] = {}
    strat_pairwise_excl_astra: Dict[str, Any] = {}
    strat_pairwise_excl_both: Dict[str, Any] = {}
    if "gpt-6.2-astra" in strat_cal_eps and "claude-opus-4-8" in strat_cal_eps:
        ea, eb = strat_cal_eps["gpt-6.2-astra"], strat_cal_eps["claude-opus-4-8"]
        sh = [t for t in strat_tids if t in ea and t in eb]
        if sh:
            ao = sum(1 for t in sh if ea[t]["_dsr"] and not eb[t]["_dsr"])
            bo = sum(1 for t in sh if eb[t]["_dsr"] and not ea[t]["_dsr"])
            da = sum(1 for t in sh if ea[t]["_dsr"])
            db = sum(1 for t in sh if eb[t]["_dsr"])
            strat_pairwise = {
                "model_a": "gpt-6.2-astra",
                "model_b": "claude-opus-4-8",
                "n_shared": len(sh),
                "delta_pp": round(100.0 * (da - db) / len(sh), 1),
                "a_only": ao,
                "b_only": bo,
                "mcnemar_p": exact_mcnemar_p(ao, bo),
            }
        sh_no_astra = [t for t in sh if strat_author_model.get(t) != "gpt-6.2-astra"]
        if sh_no_astra:
            ao2 = sum(1 for t in sh_no_astra if ea[t]["_dsr"] and not eb[t]["_dsr"])
            bo2 = sum(1 for t in sh_no_astra if eb[t]["_dsr"] and not ea[t]["_dsr"])
            da2 = sum(1 for t in sh_no_astra if ea[t]["_dsr"])
            db2 = sum(1 for t in sh_no_astra if eb[t]["_dsr"])
            strat_pairwise_excl_astra = {
                "scope": "excl_astra_authored_n24",
                "model_a": "gpt-6.2-astra",
                "model_b": "claude-opus-4-8",
                "n_shared": len(sh_no_astra),
                "a_pass": da2,
                "a_dsr_pct": round(100.0 * da2 / len(sh_no_astra), 1),
                "b_pass": db2,
                "b_dsr_pct": round(100.0 * db2 / len(sh_no_astra), 1),
                "delta_pp": round(100.0 * (da2 - db2) / len(sh_no_astra), 1),
                "a_only": ao2,
                "b_only": bo2,
                "mcnemar_p": exact_mcnemar_p(ao2, bo2),
            }
        sh_no_both = [t for t in sh if strat_author_model.get(t) not in ("gpt-6.2-astra", "claude-opus-4-8")]
        if sh_no_both:
            ao3 = sum(1 for t in sh_no_both if ea[t]["_dsr"] and not eb[t]["_dsr"])
            bo3 = sum(1 for t in sh_no_both if eb[t]["_dsr"] and not ea[t]["_dsr"])
            da3 = sum(1 for t in sh_no_both if ea[t]["_dsr"])
            db3 = sum(1 for t in sh_no_both if eb[t]["_dsr"])
            strat_pairwise_excl_both = {
                "scope": "excl_astra_and_opus_authored_n16",
                "model_a": "gpt-6.2-astra",
                "model_b": "claude-opus-4-8",
                "n_shared": len(sh_no_both),
                "a_pass": da3,
                "a_dsr_pct": round(100.0 * da3 / len(sh_no_both), 1),
                "b_pass": db3,
                "b_dsr_pct": round(100.0 * db3 / len(sh_no_both), 1),
                "delta_pp": round(100.0 * (da3 - db3) / len(sh_no_both), 1),
                "a_only": ao3,
                "b_only": bo3,
                "mcnemar_p": exact_mcnemar_p(ao3, bo3),
            }

    # Combined Public-64 + Holdout-32 (=96) gpt-6.2-astra model-level self-authorship audit
    combined_astra_self_audit: Dict[str, Any] = {}
    if "gpt-6.2-astra" in model_self_authorship_audit and "gpt-6.2-astra" in strat_cal_models:
        pa = model_self_authorship_audit["gpt-6.2-astra"]
        ha = strat_cal_models["gpt-6.2-astra"]
        s_n = pa["self_authored_n"] + ha["holdout_self_authored_n"]
        s_p = pa["self_authored_pass"] + ha["holdout_self_authored_pass"]
        o_n = pa["excl_self_n"] + ha["holdout_excl_self_n"]
        o_p = pa["excl_self_pass"] + ha["holdout_excl_self_pass"]
        combined_astra_self_audit = {
            "model": "gpt-6.2-astra",
            "self_n": s_n,
            "self_pass": s_p,
            "self_dsr_pct": round(100.0 * s_p / max(1, s_n), 1),
            "other_n": o_n,
            "other_pass": o_p,
            "other_dsr_pct": round(100.0 * o_p / max(1, o_n), 1),
            "delta_pp": round(100.0 * s_p / max(1, s_n) - 100.0 * o_p / max(1, o_n), 1),
            "fisher_p": exact_fisher_2x2_p(s_p, s_n - s_p, o_p, o_n - o_p),
            "note": "Combined Public-64 (7/8 vs 36/56) + Holdout-32 (7/8 vs 16/24): +22.5 pp on self-authored tasks (Fisher p=0.137; directional signal motivating non-evaluated gpt-5.2 holdout authoring in @2.2-holdout).",
        }

    stratified_holdout_calibration = {
        "dataset_id": "mobileharbor-frontier@2.1.1-holdout",
        "n_tasks": int(strat_manifest.get("total_tasks") or 0),
        "lab_counts": strat_manifest.get("holdout_lab_counts", {}),
        "quadrant_by_lab": strat_manifest.get("quadrant_by_lab", {}),
        "new_openai_tasks_count": len(strat_manifest.get("new_openai_tasks") or []),
        "reserved_excess_tasks_count": len(strat_manifest.get("reserved_excess_tasks") or []),
        "baselines_proof": {k: v for k, v in strat_bp.items() if k != "tasks"} if strat_bp else {},
        "ui_readability_proof": {k: v for k, v in strat_ui.items() if k != "tasks"} if strat_ui else {},
        "spec_audit_council_summary": (
            {
                "panel_models": (council_strat.get("llm_council") or {}).get("panel_models", []),
                "verdict_counts": (council_strat.get("llm_council") or {}).get("verdict_counts", {}),
                "per_model_verdict_counts": (council_strat.get("llm_council") or {}).get("per_model_verdict_counts", {}),
                "static_error_count": council_strat.get("error_count", 0),
                "static_warn_count": council_strat.get("warn_count", 0),
            }
            if council_strat
            else {}
        ),
        "calibration_models": strat_cal_models,
        "paired_mcnemar_astra_vs_opus": strat_pairwise,
        "paired_mcnemar_excl_astra_n24": strat_pairwise_excl_astra,
        "paired_mcnemar_excl_both_n16": strat_pairwise_excl_both,
        "combined_astra_self_audit_96": combined_astra_self_audit,
        "privacy_guarantee": "Aggregate metrics only; zero private holdout task IDs, prompts, or trajectories exported.",
    }

    panel_models_pub = (council_pub.get("llm_council") or {}).get("panel_models", [])
    hld_council_tasks = (council_hld.get("llm_council") or {}).get("tasks") or []
    strat_council_tasks = (council_strat.get("llm_council") or {}).get("tasks") or []
    spec_audit_council = {
        "panel_models": panel_models_pub,
        "public_64": {
            "verdict_counts": (council_pub.get("llm_council") or {}).get("verdict_counts", {}),
            "dissent_count": (council_pub.get("llm_council") or {}).get("dissent_count", 0),
            "per_model_verdict_counts": (council_pub.get("llm_council") or {}).get("per_model_verdict_counts", {}),
            "new_v21_35_verdict_counts": dict(Counter(r["verdict"] for r in pub_council_tasks if r["task_id"].startswith("v21_"))),
            "legacy_v2_29_verdict_counts": dict(Counter(r["verdict"] for r in pub_council_tasks if not r["task_id"].startswith("v21_"))),
            "new_v21_missing_pointer_count": sum(1 for r in pub_council_tasks if r["task_id"].startswith("v21_") and r.get("missing_pointer_apps_union")),
            "inter_rater_reliability": _compute_council_irr(pub_council_tasks, panel_models_pub, expose_task_ids=True),
        } if council_pub else {},
        "holdout_v21_32": {
            "verdict_counts": (council_hld.get("llm_council") or {}).get("verdict_counts", {}),
            "per_model_verdict_counts": (council_hld.get("llm_council") or {}).get("per_model_verdict_counts", {}),
            "inter_rater_reliability": _compute_council_irr(hld_council_tasks, panel_models_pub, expose_task_ids=False),
        } if council_hld else {},
        "holdout_stratified_v211_32": {
            "verdict_counts": (council_strat.get("llm_council") or {}).get("verdict_counts", {}),
            "per_model_verdict_counts": (council_strat.get("llm_council") or {}).get("per_model_verdict_counts", {}),
            "inter_rater_reliability": _compute_council_irr(strat_council_tasks, panel_models_pub, expose_task_ids=False),
        } if council_strat else {},
    }

    # Qwen3.5-Plus Strict Missing-y + Raw Wire Diagnostic (Lite-16 normalized_1000 + --strict-tap-xy + --save-raw-logs)
    qwen_strict_diag: Dict[str, Any] = {}
    q_strict_dir = QWEN_STRICT_RESULTS_DIR / "qwen3.5-plus"
    if (q_strict_dir / "episodes").is_dir() and lite16_ids:
        q_eps: Dict[str, Dict[str, Any]] = {}
        for p in sorted((q_strict_dir / "episodes").glob("*.json")):
            if "__t" in p.stem:
                continue
            e = load_ep(p)
            if e.get("task_id") in lite16_set and not e.get("error"):
                q_eps[e["task_id"]] = e
        if q_eps:
            q_list = [q_eps[t] for t in lite16_ids if t in q_eps]
            q_oob = _compute_oob_telemetry(q_list, coord_mode="normalized_1000")
            strict_err_count = 0
            eps_with_strict_err = 0
            recovered_after_err = 0
            for e in q_list:
                ep_had_err = False
                ep_rec = False
                for tr in (e.get("trace") or []):
                    fb = str(tr.get("feedback") or "")
                    act = tr.get("action") or {}
                    if "missing required numeric coordinate" in fb:
                        strict_err_count += 1
                        ep_had_err = True
                    elif ep_had_err and act.get("kind") == "gui" and act.get("action") in ("tap", "click") and act.get("x") is not None and act.get("y") is not None:
                        ep_rec = True
                if ep_had_err:
                    eps_with_strict_err += 1
                if ep_rec:
                    recovered_after_err += 1
            # Inspect verbatim upstream raw_logs/*.jsonl
            raw_http_calls = 0
            raw_missing_y_wire = 0
            raw_valid_tap_wire = 0
            raw_files_n = 0
            sample_missing_wire = None
            raw_dir = q_strict_dir / "raw_logs"
            if raw_dir.is_dir():
                for rp in sorted(raw_dir.glob("*.jsonl")):
                    lines = [ln for ln in rp.read_text(encoding="utf-8").splitlines() if ln.strip()]
                    if not lines:
                        continue
                    raw_files_n += 1
                    for ln in lines:
                        try:
                            rec = json.loads(ln)
                        except Exception:
                            continue
                        if rec.get("status_code") == 200:
                            raw_http_calls += 1
                        for tc in (rec.get("raw_tool_calls") or []):
                            fn = tc.get("function") or {}
                            if fn.get("name") == "os__gui_action":
                                raw_arg_str = str(fn.get("arguments") or "")
                                try:
                                    parsed = json.loads(raw_arg_str)
                                except Exception:
                                    parsed = {}
                                if str(parsed.get("action") or "").lower() in ("tap", "click"):
                                    if parsed.get("y") is None or parsed.get("x") is None:
                                        raw_missing_y_wire += 1
                                        if sample_missing_wire is None:
                                            sample_missing_wire = {
                                                "task_id": rec.get("task_id"),
                                                "seq": rec.get("seq"),
                                                "trace_id": rec.get("trace_id"),
                                                "served_model": rec.get("served_model"),
                                                "raw_arguments": raw_arg_str,
                                            }
                                    else:
                                        raw_valid_tap_wire += 1
            q_base_norm = (coord_norm1000_control.get("models") or {}).get("qwen3.5-plus") or {}
            q_dsr = sum(1 for e in q_list if e["_dsr"])
            q_raw = sum(1 for e in q_list if e["_raw"])
            q_cap = sum(1 for e in q_list if e["_budget_cap"])
            q_usd = sum(estimate_episode_cost_usd("qwen3.5-plus", e["_ptok"], e["_ctok"])[0] for e in q_list)
            qwen_strict_diag = {
                "model": "qwen3.5-plus",
                "coord_mode": "normalized_1000",
                "strict_tap_xy": True,
                "n_completed": len(q_list),
                "complete": len(q_list) == len(lite16_ids),
                "dsr_count": q_dsr,
                "dsr_pct": round(100.0 * q_dsr / len(q_list), 1),
                "raw_pct": round(100.0 * q_raw / len(q_list), 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in q_list) / len(q_list), 1),
                "cap_count": q_cap,
                "cap_pct": round(100.0 * q_cap / len(q_list), 1),
                "tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in q_list) / len(q_list), 1),
                "total_taps": q_oob["total_taps"],
                "missing_y_taps": q_oob["missing_y_taps"],
                "missing_y_pct": round(100.0 * q_oob["missing_y_taps"] / max(1, q_oob["total_taps"]), 1),
                "oob_pct": q_oob["oob_pct"],
                "strict_error_feedback_count": strict_err_count,
                "episodes_triggering_strict_error": eps_with_strict_err,
                "episodes_recovering_valid_xy_after_error": recovered_after_err,
                "prior_silent_norm1000_missing_y": q_base_norm.get("norm_missing_y_taps"),
                "prior_silent_norm1000_dsr_pct": q_base_norm.get("norm_dsr_pct"),
                "prior_silent_norm1000_tap_hit_pct": q_base_norm.get("norm_tap_hit_pct"),
                "raw_wire_files_logged": raw_files_n,
                "raw_wire_http200_calls": raw_http_calls,
                "raw_wire_valid_tap_calls": raw_valid_tap_wire,
                "raw_wire_missing_y_calls": raw_missing_y_wire,
                "sample_missing_y_wire": sample_missing_wire,
                "est_cost_usd": round(q_usd, 2),
                "root_cause_verdict": (
                    "Upstream qwen3.5-plus intermittently emits os__gui_action(action='tap') without numeric y "
                    "(confirmed verbatim in raw_logs/*.jsonl HTTP 200 responses with AI Hub trace_id). "
                    "Under frozen @2.1 silent y=500 fallback, this triggered a 94.9% autoregressive missing-y lock-in; "
                    "explicit --strict-tap-xy error feedback directly isolates whether lock-in recovers."
                ),
            }

    # Staged Immutable @2.2 Release (Scheme-A Discoverability 10 Clones A/B + Non-Evaluated gpt-5.2 @2.2-holdout)
    v22_manifest = _load(V22_MANIFEST_PATH)
    v22_hld_manifest = _load(V22_HOLDOUT_MANIFEST_PATH)
    v22_clones_bp = _load(V22_CLONES_BASELINES_PATH)
    v22_hld_bp = _load(V22_HOLDOUT_BASELINES_PATH)
    v22_ui = _load(V22_UI_PROOF_PATH)
    v22_hld_ui = _load(V22_HOLDOUT_UI_PROOF_PATH)
    v22_static = _load(V22_STATIC_AUDIT_PATH)
    v22_hld_static = _load(V22_HOLDOUT_STATIC_AUDIT_PATH)
    v22_clones_council = _load(COUNCIL_V22_CLONES_PATH)
    v22_hld_new8_council = _load(COUNCIL_V22_HLD_NEW8_PATH)
    v22_harbor_proof = _load(HARBOR_V22_CLONES_PROOF_PATH)
    v22_clone_map: Dict[str, str] = dict(v22_manifest.get("supersedes_from_2_1") or {})
    # Include the 3 archived empirical-revert clones when summarizing historical R1 A/B (10-task) and R2 spot (8-task) trials
    v22_hist_clone_map: Dict[str, str] = dict(v22_clone_map)
    for _rev_clone, _rev_orig in ((v22_manifest.get("empirical_ab_reverts") or {}).get("reverted_clones_to_v21_originals") or {}).items():
        v22_hist_clone_map.setdefault(_rev_orig, _rev_clone)
    v22_ab_models: Dict[str, Any] = {}
    if V22_AB_RESULTS_DIR.exists() and v22_hist_clone_map:
        for m_dir in sorted(V22_AB_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            new_eps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in set(v22_hist_clone_map.values()) and not e.get("error"):
                    new_eps[e["task_id"]] = e
            old_map = model_eps.get(m) or {}
            paired_rows = []
            for old_id, new_id in v22_hist_clone_map.items():
                if old_id in old_map and new_id in new_eps:
                    oe, ne = old_map[old_id], new_eps[new_id]
                    paired_rows.append(
                        {
                            "old_task_id": old_id,
                            "new_task_id": new_id,
                            "old_dsr": bool(oe["_dsr"]),
                            "new_dsr": bool(ne["_dsr"]),
                            "old_raw": bool(oe["_raw"]),
                            "new_raw": bool(ne["_raw"]),
                            "old_apr_pct": round(oe["_apr"] * 100.0, 1),
                            "new_apr_pct": round(ne["_apr"] * 100.0, 1),
                        }
                    )
            if paired_rows:
                n_p = len(paired_rows)
                old_d = sum(1 for r in paired_rows if r["old_dsr"])
                new_d = sum(1 for r in paired_rows if r["new_dsr"])
                old_r = sum(1 for r in paired_rows if r["old_raw"])
                new_r = sum(1 for r in paired_rows if r["new_raw"])
                gain_only = sum(1 for r in paired_rows if r["new_dsr"] and not r["old_dsr"])
                loss_only = sum(1 for r in paired_rows if r["old_dsr"] and not r["new_dsr"])
                v22_ab_models[m] = {
                    "n_paired": n_p,
                    "r1_cohort_size": 10,
                    "complete": n_p == 10,
                    "old_v21_dsr_count": old_d,
                    "old_v21_dsr_pct": round(100.0 * old_d / n_p, 1),
                    "new_v22_dsr_count": new_d,
                    "new_v22_dsr_pct": round(100.0 * new_d / n_p, 1),
                    "delta_dsr_pp": round(100.0 * (new_d - old_d) / n_p, 1),
                    "old_v21_raw_pct": round(100.0 * old_r / n_p, 1),
                    "new_v22_raw_pct": round(100.0 * new_r / n_p, 1),
                    "gain_only": gain_only,
                    "loss_only": loss_only,
                    "mcnemar_p": exact_mcnemar_p(gain_only, loss_only),
                    "per_task": paired_rows,
                }

    # Live R2 Spot Verification on 8 key newly added/revised @2.2 clones (2 Railway crash fixes + 4 Semantic Handoff Q3 + 2 Revised Q4)
    v22_spot_models: Dict[str, Any] = {}
    v22_spot_pooled = {"n_paired": 0, "old_dsr": 0, "new_dsr": 0, "gain_only": 0, "loss_only": 0}
    if V22_SPOT_RESULTS_DIR.exists() and v22_hist_clone_map:
        for m_dir in sorted(V22_SPOT_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            new_eps_s: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in set(v22_hist_clone_map.values()) and not e.get("error"):
                    new_eps_s[e["task_id"]] = e
            old_map = model_eps.get(m) or {}
            paired_s = []
            for old_id, new_id in v22_hist_clone_map.items():
                if old_id in old_map and new_id in new_eps_s:
                    oe, ne = old_map[old_id], new_eps_s[new_id]
                    paired_s.append(
                        {
                            "old_task_id": old_id,
                            "new_task_id": new_id,
                            "old_dsr": bool(oe["_dsr"]),
                            "new_dsr": bool(ne["_dsr"]),
                            "old_raw": bool(oe["_raw"]),
                            "new_raw": bool(ne["_raw"]),
                            "old_apr_pct": round(oe["_apr"] * 100.0, 1),
                            "new_apr_pct": round(ne["_apr"] * 100.0, 1),
                        }
                    )
            if paired_s:
                ns = len(paired_s)
                od = sum(1 for r in paired_s if r["old_dsr"])
                nd = sum(1 for r in paired_s if r["new_dsr"])
                oraw = sum(1 for r in paired_s if r["old_raw"])
                nraw = sum(1 for r in paired_s if r["new_raw"])
                go = sum(1 for r in paired_s if r["new_dsr"] and not r["old_dsr"])
                lo = sum(1 for r in paired_s if r["old_dsr"] and not r["new_dsr"])
                v22_spot_models[m] = {
                    "n_paired": ns,
                    "old_v21_dsr_count": od,
                    "old_v21_dsr_pct": round(100.0 * od / ns, 1),
                    "new_v22_dsr_count": nd,
                    "new_v22_dsr_pct": round(100.0 * nd / ns, 1),
                    "delta_dsr_pp": round(100.0 * (nd - od) / ns, 1),
                    "old_v21_raw_pct": round(100.0 * oraw / ns, 1),
                    "new_v22_raw_pct": round(100.0 * nraw / ns, 1),
                    "gain_only": go,
                    "loss_only": lo,
                    "mcnemar_p": exact_mcnemar_p(go, lo),
                    "per_task": paired_s,
                }
                v22_spot_pooled["n_paired"] += ns
                v22_spot_pooled["old_dsr"] += od
                v22_spot_pooled["new_dsr"] += nd
                v22_spot_pooled["gain_only"] += go
                v22_spot_pooled["loss_only"] += lo
    if v22_spot_pooled["n_paired"] > 0:
        np_tot = v22_spot_pooled["n_paired"]
        v22_spot_pooled["old_dsr_pct"] = round(100.0 * v22_spot_pooled["old_dsr"] / np_tot, 1)
        v22_spot_pooled["new_dsr_pct"] = round(100.0 * v22_spot_pooled["new_dsr"] / np_tot, 1)
        v22_spot_pooled["delta_dsr_pp"] = round(100.0 * (v22_spot_pooled["new_dsr"] - v22_spot_pooled["old_dsr"]) / np_tot, 1)
        v22_spot_pooled["mcnemar_p"] = exact_mcnemar_p(v22_spot_pooled["gain_only"], v22_spot_pooled["loss_only"])

    # Live Aggregate Calibration on @2.2-holdout (32 tasks = 24 shared non-OpenAI + 8 non-evaluated gpt-5.2 OpenAI -> 0/32 evaluated-OpenAI!)
    # Note: map the 4 R2 Railway-12306 datefix clones back to their archived R1 holdout calibration IDs when R2 holdout episodes are not yet run.
    v22_hld_tids = list(v22_hld_manifest.get("tasks") or [])
    v22_hld_new8 = set(v22_hld_manifest.get("new_noneval_openai_tasks") or [])
    v22_hld_df_map: Dict[str, str] = dict(v22_hld_manifest.get("railway_datefix_map") or {})
    v22_hld_rev_df: Dict[str, str] = {v: k for k, v in v22_hld_df_map.items()}
    v22_hld_cal_models: Dict[str, Any] = {}
    v22_hld_cal_eps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if HOLDOUT_CAL_RESULTS_DIR.exists() and v22_hld_tids:
        v22_hld_lookup_set = set(v22_hld_tids) | set(v22_hld_df_map.keys())
        for m_dir in sorted(HOLDOUT_CAL_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            raw_heps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in v22_hld_lookup_set and not e.get("error"):
                    raw_heps[e["task_id"]] = e
            heps22: Dict[str, Dict[str, Any]] = {}
            for t in v22_hld_tids:
                if t in raw_heps:
                    heps22[t] = raw_heps[t]
                elif t in v22_hld_rev_df and v22_hld_rev_df[t] in raw_heps:
                    heps22[t] = raw_heps[v22_hld_rev_df[t]]
            if not heps22:
                continue
            v22_hld_cal_eps[m] = heps22
            elist = [heps22[t] for t in v22_hld_tids if t in heps22]
            hn = len(elist)
            h_dsr = sum(1 for e in elist if e["_dsr"])
            h_raw = sum(1 for e in elist if e["_raw"])
            h_cap = sum(1 for e in elist if e["_budget_cap"])
            new8_e = [heps22[t] for t in v22_hld_new8 if t in heps22]
            new8_dsr = sum(1 for e in new8_e if e["_dsr"])
            new8_raw = sum(1 for e in new8_e if e["_raw"])
            h_usd = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in elist)
            v22_hld_cal_models[m] = {
                "n": hn,
                "complete": hn == len(v22_hld_tids),
                "holdout_dsr_count": h_dsr,
                "holdout_dsr_pct": round(100.0 * h_dsr / max(1, hn), 1),
                "holdout_dsr_ci95": list(wilson_ci(h_dsr, hn)),
                "holdout_raw_pct": round(100.0 * h_raw / max(1, hn), 1),
                "holdout_apr_pct": round(100.0 * sum(e["_apr"] for e in elist) / max(1, hn), 1),
                "holdout_cap_pct": round(100.0 * h_cap / max(1, hn), 1),
                "noneval_gpt52_slice_n": len(new8_e),
                "noneval_gpt52_slice_pass": new8_dsr,
                "noneval_gpt52_slice_dsr_pct": round(100.0 * new8_dsr / max(1, len(new8_e)), 1) if new8_e else None,
                "noneval_gpt52_slice_raw_pct": round(100.0 * new8_raw / max(1, len(new8_e)), 1) if new8_e else None,
                "est_cost_usd": round(h_usd, 2),
            }
    v22_hld_pairwise: Dict[str, Any] = {}
    if "gpt-6.2-astra" in v22_hld_cal_eps and "claude-opus-4-8" in v22_hld_cal_eps:
        ea, eb = v22_hld_cal_eps["gpt-6.2-astra"], v22_hld_cal_eps["claude-opus-4-8"]
        sh22 = [t for t in v22_hld_tids if t in ea and t in eb]
        if sh22:
            ao = sum(1 for t in sh22 if ea[t]["_dsr"] and not eb[t]["_dsr"])
            bo = sum(1 for t in sh22 if eb[t]["_dsr"] and not ea[t]["_dsr"])
            da = sum(1 for t in sh22 if ea[t]["_dsr"])
            db = sum(1 for t in sh22 if eb[t]["_dsr"])
            v22_hld_pairwise = {
                "model_a": "gpt-6.2-astra",
                "model_b": "claude-opus-4-8",
                "n_shared": len(sh22),
                "a_pass": da,
                "a_dsr_pct": round(100.0 * da / len(sh22), 1),
                "b_pass": db,
                "b_dsr_pct": round(100.0 * db / len(sh22), 1),
                "delta_pp": round(100.0 * (da - db) / len(sh22), 1),
                "a_only": ao,
                "b_only": bo,
                "mcnemar_p": exact_mcnemar_p(ao, bo),
            }

    v22_ds_meta = _load(V22_DATASET_JSON)
    v22_hld_ds_meta = _load(V22_HOLDOUT_DATASET_JSON)
    v22_clones_council_tasks = (v22_clones_council.get("llm_council") or {}).get("tasks") or []
    v22_hld_council_tasks = (v22_hld_new8_council.get("llm_council") or {}).get("tasks") or []
    v22_scheme_a_staging = {
        "public_dataset_id": "mobileharbor-frontier@2.2",
        "holdout_dataset_id": "mobileharbor-frontier@2.2-holdout",
        "public_dataset_status": v22_ds_meta.get("status", "staged"),
        "holdout_dataset_status": v22_hld_ds_meta.get("status", "staged"),
        "status_note": v22_ds_meta.get("status_note", "Staged pending full 11-model sweep via scripts/run_v22_full_sweep.py."),
        "discoverability_policy": v22_manifest.get("discoverability_policy", ""),
        "cloned_task_count": len(v22_clone_map),
        "supersedes_from_2_1": v22_clone_map,
        "clones_baselines_proof": {k: v for k, v in v22_clones_bp.items() if k != "tasks"} if v22_clones_bp else {},
        "public_ui_proof": {k: v for k, v in v22_ui.items() if k != "tasks"} if v22_ui else {},
        "public_static_audit": {
            "total_tasks": v22_static.get("total_tasks", 0),
            "error_count": v22_static.get("error_count", 0),
            "warn_count": v22_static.get("warn_count", 0),
        } if v22_static else {},
        "clones_harbor_sidecar_proof": {k: v for k, v in v22_harbor_proof.items() if k != "tasks"} if v22_harbor_proof else {},
        "clones_3lab_council": {
            "verdict_counts": (v22_clones_council.get("llm_council") or {}).get("verdict_counts", {}),
            "per_model_verdict_counts": (v22_clones_council.get("llm_council") or {}).get("per_model_verdict_counts", {}),
            "missing_pointer_apps_count": sum(1 for r in v22_clones_council_tasks if r.get("missing_pointer_apps_union")),
            "unanimous_fail_count": sum(
                1
                for r in v22_clones_council_tasks
                if r.get("verdict") == "FAIL" and all(j.get("verdict") == "FAIL" for j in (r.get("per_judge") or []))
            ),
        } if v22_clones_council else {},
        "ab_live_verification": v22_ab_models,
        "r2_spot_verification": {
            "models": v22_spot_models,
            "pooled": v22_spot_pooled,
            "scope_note": "8 key R2 @2.2 clones (2 Railway-12306 crash fixes + 4 Semantic Object+Action Handoff Q3 + 2 revised Q4 WARN->PASS) tested live with --strict-tap-xy.",
        } if v22_spot_models else {},
        "holdout_v22_noneval_openai": {
            "dataset_id": "mobileharbor-frontier@2.2-holdout",
            "status": v22_hld_ds_meta.get("status", "staged"),
            "n_tasks": int(v22_hld_manifest.get("total_tasks") or 0),
            "evaluated_openai_authored_count": int(v22_hld_manifest.get("evaluated_openai_authored_count") or 0),
            "openai_author_model": "openai/gpt-5.2 (non-evaluated)",
            "new_noneval_openai_count": len(v22_hld_manifest.get("new_noneval_openai_tasks") or []),
            "railway_datefix_clones_count": len(v22_hld_df_map),
            "lab_counts": v22_hld_manifest.get("holdout_lab_counts", {}),
            "quadrant_by_lab": v22_hld_manifest.get("quadrant_by_lab", {}),
            "baselines_proof": {k: v for k, v in v22_hld_bp.items() if k != "tasks"} if v22_hld_bp else {},
            "ui_readability_proof": {k: v for k, v in v22_hld_ui.items() if k != "tasks"} if v22_hld_ui else {},
            "static_audit": {
                "total_tasks": v22_hld_static.get("total_tasks", 0),
                "error_count": v22_hld_static.get("error_count", 0),
                "warn_count": v22_hld_static.get("warn_count", 0),
            } if v22_hld_static else {},
            "new8_3lab_council": {
                "verdict_counts": (v22_hld_new8_council.get("llm_council") or {}).get("verdict_counts", {}),
                "per_model_verdict_counts": (v22_hld_new8_council.get("llm_council") or {}).get("per_model_verdict_counts", {}),
                "missing_pointer_apps_count": sum(1 for r in v22_hld_council_tasks if r.get("missing_pointer_apps_union")),
            } if v22_hld_new8_council else {},
            "live_calibration_models": v22_hld_cal_models,
            "paired_mcnemar_astra_vs_opus": v22_hld_pairwise,
            "calibration_note": "Live 32/32 calibration run on R1 @2.2-holdout prior to the 4 Railway-12306 datefix clones; @2.2-holdout remains staged pending full R2 sweep.",
            "privacy_guarantee": "Aggregate metrics only; zero private holdout task IDs, prompts, or trajectories exported.",
        } if v22_hld_manifest else {},
    }

    # v3.0 Hard Prototype Pilot Calibration (8 tasks across 3 frontier labs)
    v3p_manifest = _load(V3_PILOT_MANIFEST_PATH)
    v3p_static = _load(V3_PILOT_STATIC_PATH)
    v3p_bp = _load(V3_PILOT_BASELINES_PATH)
    v3p_ui = _load(V3_PILOT_UI_PATH)
    v3p_council = _load(V3_PILOT_COUNCIL_PATH)
    v3p_tids = list(v3p_manifest.get("tasks") or [])
    v3p_models_out: Dict[str, Any] = {}
    v3p_task_matrix: Dict[str, Dict[str, Any]] = {t: {"task_id": t, "models": {}} for t in v3p_tids}
    if V3_PILOT_RESULTS_DIR.exists() and v3p_tids:
        for m_dir in sorted(V3_PILOT_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            ep_map: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in set(v3p_tids) and not e.get("error"):
                    ep_map[e["task_id"]] = e
            if not ep_map:
                continue
            elist = [ep_map[t] for t in v3p_tids if t in ep_map]
            n_m = len(elist)
            d_cnt = sum(1 for e in elist if e["_dsr"])
            r_cnt = sum(1 for e in elist if e["_raw"])
            c_cnt = sum(1 for e in elist if e["_budget_cap"])
            usd_m = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in elist)
            by_q: Dict[str, Dict[str, Any]] = {}
            for q in QUADRANTS:
                qe = [e for e in elist if e.get("quadrant") == q]
                if qe:
                    qd = sum(1 for e in qe if e["_dsr"])
                    by_q[q] = {"n": len(qe), "dsr_count": qd, "dsr_pct": round(100.0 * qd / len(qe), 1)}
            for t, e in ep_map.items():
                v3p_task_matrix[t]["models"][m] = {
                    "dsr": bool(e["_dsr"]),
                    "raw": bool(e["_raw"]),
                    "apr_pct": round(e["_apr"] * 100.0, 1),
                    "turns": int(e["_turns"]),
                    "budget_cap": bool(e["_budget_cap"]),
                }
            v3p_models_out[m] = {
                "n": n_m,
                "complete": n_m == len(v3p_tids),
                "dsr_count": d_cnt,
                "dsr_pct": round(100.0 * d_cnt / max(1, n_m), 1),
                "dsr_ci95": list(wilson_ci(d_cnt, n_m)),
                "raw_count": r_cnt,
                "raw_pct": round(100.0 * r_cnt / max(1, n_m), 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in elist) / max(1, n_m), 1),
                "budget_cap_count": c_cnt,
                "budget_cap_pct": round(100.0 * c_cnt / max(1, n_m), 1),
                "mean_turns": round(sum(e["_turns"] for e in elist) / max(1, n_m), 1),
                "est_cost_usd": round(usd_m, 2),
                "by_quadrant": by_q,
            }
    v3p_council_tasks = (v3p_council.get("llm_council") or {}).get("tasks") or []
    v3_pilot_calibration = {
        "manifest_id": "mobileharbor-v3-pilot",
        "status": "prototype_calibration_r1",
        "n_tasks": len(v3p_tids),
        "static_audit": {
            "total_tasks": v3p_static.get("total_tasks", 0),
            "error_count": v3p_static.get("error_count", 0),
            "warn_count": v3p_static.get("warn_count", 0),
            "unique_apps": v3p_static.get("unique_apps", 0),
        } if v3p_static else {},
        "baselines_proof": {k: v for k, v in v3p_bp.items() if k != "tasks"} if v3p_bp else {},
        "ui_readability_proof": {k: v for k, v in v3p_ui.items() if k != "tasks"} if v3p_ui else {},
        "council_3lab": {
            "verdict_counts": (v3p_council.get("llm_council") or {}).get("verdict_counts", {}),
            "per_model_verdict_counts": (v3p_council.get("llm_council") or {}).get("per_model_verdict_counts", {}),
            "missing_pointer_apps_count": sum(1 for r in v3p_council_tasks if r.get("missing_pointer_apps_union")),
        } if v3p_council else {},
        "models": v3p_models_out,
        "per_task": [v3p_task_matrix[t] for t in v3p_tids],
        "calibration_finding": (
            "Pilot R1 doubled oracle horizon (P50=34, max=48 vs @2.1 P50=17) and live turn load (56–65 mean turns; 25% cap on claude-opus-4-8) "
            "with zero UI defects verified by post-wave Deep Gate 9A, yet explicit-signpost Pure-GUI tasks remained 75%–100% solvable by late-2026 flagships. "
            "Full v3.0 R2 must therefore shift to unannounced/implicit state invalidation (no recheck coaching), combinatorial multi-document constraint solving, "
            "and mid-execution authority revocation to reach the 25%–45% frontier headroom target."
        ),
    } if v3p_manifest else {}

    # v3.0 R2 Single-Mechanism Ablation Pilot (3 isolated mechanisms x 3 frontier labs)
    v3r2_manifest = _load(V3_R2_ABLATION_MANIFEST_PATH)
    v3r2_static = _load(V3_R2_ABLATION_STATIC_PATH)
    v3r2_bp = _load(V3_R2_ABLATION_BASELINES_PATH)
    v3r2_ui = _load(V3_R2_ABLATION_UI_PATH)
    v3r2_tids = list(v3r2_manifest.get("tasks") or [])
    v3r2_mech_meta = {m["task_id"]: m for m in (v3r2_manifest.get("mechanisms") or []) if isinstance(m, dict)}
    v3r2_models_out: Dict[str, Any] = {}
    v3r2_task_matrix: Dict[str, Dict[str, Any]] = {
        t: {
            "task_id": t,
            "mechanism": v3r2_mech_meta.get(t, {}).get("mechanism", ""),
            "parent_r1_task": v3r2_mech_meta.get(t, {}).get("parent_r1_task", ""),
            "models": {},
        }
        for t in v3r2_tids
    }
    if V3_R2_ABLATION_RESULTS_DIR.exists() and v3r2_tids:
        for m_dir in sorted(V3_R2_ABLATION_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            ep_map: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in set(v3r2_tids) and not e.get("error"):
                    ep_map[e["task_id"]] = e
            if not ep_map:
                continue
            elist = [ep_map[t] for t in v3r2_tids if t in ep_map]
            n_m = len(elist)
            d_cnt = sum(1 for e in elist if e["_dsr"])
            r_cnt = sum(1 for e in elist if e["_raw"])
            c_cnt = sum(1 for e in elist if e["_budget_cap"])
            usd_m = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in elist)
            for t, e in ep_map.items():
                parent_id = v3r2_task_matrix[t]["parent_r1_task"]
                r1_rec = ((v3p_task_matrix.get(parent_id) or {}).get("models") or {}).get(m) or {}
                v3r2_task_matrix[t]["models"][m] = {
                    "dsr": bool(e["_dsr"]),
                    "raw": bool(e["_raw"]),
                    "apr_pct": round(e["_apr"] * 100.0, 1),
                    "turns": int(e["_turns"]),
                    "budget_cap": bool(e["_budget_cap"]),
                    "parent_r1_dsr": r1_rec.get("dsr"),
                    "parent_r1_turns": r1_rec.get("turns"),
                }
            v3r2_models_out[m] = {
                "n": n_m,
                "complete": n_m == len(v3r2_tids),
                "dsr_count": d_cnt,
                "dsr_pct": round(100.0 * d_cnt / max(1, n_m), 1),
                "raw_count": r_cnt,
                "raw_pct": round(100.0 * r_cnt / max(1, n_m), 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in elist) / max(1, n_m), 1),
                "budget_cap_count": c_cnt,
                "budget_cap_pct": round(100.0 * c_cnt / max(1, n_m), 1),
                "mean_turns": round(sum(e["_turns"] for e in elist) / max(1, n_m), 1),
                "est_cost_usd": round(usd_m, 2),
            }
    v3_r2_ablation = {
        "manifest_id": "mobileharbor-v3-r2-ablation",
        "status": "r2_single_mechanism_ablation",
        "n_tasks": len(v3r2_tids),
        "static_audit": {
            "total_tasks": v3r2_static.get("total_tasks", 0),
            "error_count": v3r2_static.get("error_count", 0),
            "warn_count": v3r2_static.get("warn_count", 0),
        } if v3r2_static else {},
        "baselines_proof": {k: v for k, v in v3r2_bp.items() if k != "tasks"} if v3r2_bp else {},
        "ui_readability_proof": {k: v for k, v in v3r2_ui.items() if k != "tasks"} if v3r2_ui else {},
        "models": v3r2_models_out,
        "per_task": [v3r2_task_matrix[t] for t in v3r2_tids],
    } if v3r2_manifest else {}

    harbor_docker_real = _load(HARBOR_DOCKER_REAL_PROOF_PATH)
    v22_sat_archive = _load(V22_SATURATED_ARCHIVE_PATH)
    v22_disc53 = _load(V22_DISCRIMINATING_PATH)
    sim_to_real_report = _load(SIM_TO_REAL_REPORT_PATH)
    irt_elo_data = _load(IRT_ELO_PATH)
    audit_cal_data = _load(AUDIT_CAL_PATH)
    diff_gate_data = _load(DIFF_GATE_PATH)

    # Attach IRT/Elo (binary DSR + continuous fractional-logit reward) onto leaderboard rows when available
    if irt_elo_data:
        elo_by_m = {r["model"]: r for r in (irt_elo_data.get("models") or [])}
        for row in leaderboard:
            er = elo_by_m.get(row["model"])
            if er:
                row["irt_elo"] = er["elo"]
                row["irt_elo_ci95_boot"] = er["elo_ci95_boot"]
                row["irt_theta"] = er["theta"]
                row["binary_is_left_censored"] = bool(er.get("binary_is_left_censored"))
                row["continuous_reward_elo"] = er.get("continuous_reward_elo")
                row["continuous_reward_elo_ci95_boot"] = er.get("continuous_reward_elo_ci95_boot")

    # Live 40-Turn Budget-Tightening Ablation (80t -> 40t on Full 64 @2.1 tasks)
    _bp_pub_full = _load(BASELINES_PROOF_PATH)
    ora_feasible_58 = {
        str(t.get("task_id"))
        for t in (_bp_pub_full.get("tasks") or [])
        if isinstance(t, dict) and int(((t.get("oracle") or {}).get("turns")) or 99) <= 40
    }
    budget_40_ablation: Dict[str, Any] = {
        "target_budget_turns": 40,
        "baseline_budget_turns": 80,
        "oracle_feasible_le40_count": len(ora_feasible_58),
        "n_total_tasks": len(tids),
        "models": {},
    }
    if BUDGET40_RESULTS_DIR.exists():
        for m_dir in sorted(BUDGET40_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
                continue
            m = m_dir.name
            b40_eps: Dict[str, Dict[str, Any]] = {}
            for p in sorted((m_dir / "episodes").glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in tid_set and not e.get("error"):
                    b40_eps[e["task_id"]] = e
            base_eps = model_eps.get(m) or {}
            shared = [t for t in tids if t in b40_eps and t in base_eps]
            if not shared:
                continue
            old_list = [base_eps[t] for t in shared]
            new_list = [b40_eps[t] for t in shared]
            old_dsr = sum(1 for e in old_list if e["_dsr"])
            new_dsr = sum(1 for e in new_list if e["_dsr"])
            off_le40 = sum(1 for e in old_list if e["_dsr"] and int(e["_turns"]) <= 40)
            new_raw = sum(1 for e in new_list if e["_raw"])
            new_cap = sum(1 for e in new_list if int(e["_turns"]) >= 40 and not e["_dsr"])
            hit_lim_all = sum(1 for e in new_list if int(e["_turns"]) >= 40)
            n_fail_40 = len(shared) - new_dsr
            feas_shared = [t for t in shared if t in ora_feasible_58]
            feas_old = sum(1 for t in feas_shared if base_eps[t]["_dsr"])
            feas_new = sum(1 for t in feas_shared if b40_eps[t]["_dsr"])
            gain_40 = sum(1 for t in shared if b40_eps[t]["_dsr"] and not base_eps[t]["_dsr"])
            loss_40 = sum(1 for t in shared if base_eps[t]["_dsr"] and not b40_eps[t]["_dsr"])
            usd_40 = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in new_list)
            budget_40_ablation["models"][m] = {
                "n_shared": len(shared),
                "complete": len(shared) == len(tids),
                "dsr80_count": old_dsr,
                "dsr80_pct": round(100.0 * old_dsr / len(shared), 1),
                "offline_le40_count": off_le40,
                "offline_le40_pct": round(100.0 * off_le40 / len(shared), 1),
                "live_dsr40_count": new_dsr,
                "live_dsr40_pct": round(100.0 * new_dsr / len(shared), 1),
                "adaptive_recovery_pp": round(100.0 * (new_dsr - off_le40) / len(shared), 1),
                "delta_80_to_40_pp": round(100.0 * (new_dsr - old_dsr) / len(shared), 1),
                "live_raw40_pct": round(100.0 * new_raw / len(shared), 1),
                "live_apr40_pct": round(100.0 * sum(e["_apr"] for e in new_list) / len(shared), 1),
                "live_cap40_count": new_cap,
                "live_cap40_pct": round(100.0 * new_cap / len(shared), 1),
                "live_hit_turn_limit_all_count": hit_lim_all,
                "live_hit_turn_limit_all_pct": round(100.0 * hit_lim_all / len(shared), 1),
                "cap_share_of_failures_pct": round(100.0 * new_cap / max(1, n_fail_40), 1),
                "live_mean_turns": round(sum(float(e["_turns"]) for e in new_list) / len(shared), 1),
                "feasible58_n": len(feas_shared),
                "feasible58_dsr80_pct": round(100.0 * feas_old / max(1, len(feas_shared)), 1),
                "feasible58_dsr40_pct": round(100.0 * feas_new / max(1, len(feas_shared)), 1),
                "gain_only_40": gain_40,
                "loss_only_40": loss_40,
                "mcnemar_p": exact_mcnemar_p(gain_40, loss_40),
                "est_cost_usd": round(usd_40, 2),
                "est_cost_usd_per_task": round(usd_40 / len(shared), 2),
            }
        # Paired head-to-head McNemar between astra and neon at 40 turns
        if "gpt-6.2-astra" in budget_40_ablation["models"] and "gemini-4-neon" in budget_40_ablation["models"]:
            a_map = {
                load_ep(p)["task_id"]: load_ep(p)["_dsr"]
                for p in (BUDGET40_RESULTS_DIR / "gpt-6.2-astra" / "episodes").glob("*.json")
                if "__t" not in p.stem and not load_ep(p).get("error")
            }
            n_map = {
                load_ep(p)["task_id"]: load_ep(p)["_dsr"]
                for p in (BUDGET40_RESULTS_DIR / "gemini-4-neon" / "episodes").glob("*.json")
                if "__t" not in p.stem and not load_ep(p).get("error")
            }
            sh_an = [t for t in tids if t in a_map and t in n_map]
            a_only = sum(1 for t in sh_an if a_map[t] and not n_map[t])
            n_only = sum(1 for t in sh_an if n_map[t] and not a_map[t])
            budget_40_ablation["paired_astra_vs_neon_40t"] = {
                "n_shared": len(sh_an),
                "astra_only": a_only,
                "neon_only": n_only,
                "exact_mcnemar_p": exact_mcnemar_p(a_only, n_only),
                "statistically_distinguishable": exact_mcnemar_p(a_only, n_only) < 0.05,
            }
        budget_40_ablation["track_classification"] = "efficiency_track_only_not_v3_reasoning_substitute"

    # Counterbalanced pairs (11 total)
    pairs_spec = _build_v21_pairs(tids)
    pairs_out = []
    for pr in pairs_spec:
        per_m = {}
        for m in complete_models:
            if pr["task_a"] in model_eps[m] and pr["task_b"] in model_eps[m]:
                pa = model_eps[m][pr["task_a"]]["_dsr"]
                pb = model_eps[m][pr["task_b"]]["_dsr"]
                per_m[m] = {"a": pa, "b": pb, "both": bool(pa and pb)}
        pairs_out.append({**pr, "per_model": per_m, "both_pass_models": sum(1 for v in per_m.values() if v["both"]), "total_models": len(per_m)})

    # Discoverability pointer repair check (3 tasks upgraded from @2.0.1 -> @2.1)
    v201_items = {it["task_id"]: it for it in (v201_summary.get("items") or [])}
    v21_items = {it["task_id"]: it for it in items}
    pointer_fix_audit = []
    for old_id, new_id in (manifest.get("supersedes_from_2_0_1") or {}).items():
        oi = v201_items.get(old_id, {})
        ni = v21_items.get(new_id, {})
        pointer_fix_audit.append(
            {
                "old_task_id": old_id,
                "new_task_id": new_id,
                "v201_pass_count": int(oi.get("pass_count") or 0),
                "v201_n_models": int(oi.get("n_models") or 0),
                "v21_pass_count": int(ni.get("pass_count") or 0),
                "v21_n_models": int(ni.get("n_models") or 0),
                "v21_raw_pass_count": int(ni.get("raw_pass_count") or 0),
            }
        )

    # Snapshot coverage audit (B7 strict provenance)
    snap_count = 0
    for m in complete_models:
        sdir = V21_RESULTS_DIR / m / "snapshots"
        if sdir.exists():
            snap_count += sum(1 for tid in tids if (sdir / f"{tid}.json.gz").exists())
    snapshot_coverage = {
        "verified_snapshots_count": snap_count,
        "verified_total_episodes": tot_eps,
        "verified_coverage_pct": round(100.0 * snap_count / max(1, tot_eps), 1),
    }

    lab_best: Dict[str, float] = {}
    solver_lab_counts: Dict[str, int] = {}
    for r in complete_rows:
        solver_lab_counts[r["lab"]] = solver_lab_counts.get(r["lab"], 0) + 1
        lab_best[r["lab"]] = max(lab_best.get(r["lab"], -1.0), r["dsr_pct"])
    inter_lab_spread = round(max(lab_best.values()) - min(lab_best.values()), 1) if len(lab_best) >= 2 else None

    ceiling_all_pass = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == it["n_models"]]
    floor_all_fail = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0]
    raw_only_floor = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0 and it["raw_pass_count"] > 0]
    both_zero_floor = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0 and it["raw_pass_count"] == 0]
    discriminating = [it["task_id"] for it in items if it["n_models"] >= 3 and 0 < it["pass_count"] < it["n_models"]]
    author_counts = {lab: sum(1 for it in items if it["author_lab"] == lab) for lab in AUTHOR_LABS}

    bp_pub = _load(BASELINES_PROOF_PATH)
    bp_hld = _load(HOLDOUT_BASELINES_PROOF_PATH)
    harbor_proof = _load(HARBOR_PROOF_PATH)
    ui_pub = _load(UI_PROOF_PATH)
    ui_hld = _load(HOLDOUT_UI_PROOF_PATH)
    llm_pub = _load(LLM_AUDIT_PATH)
    llm_hld = _load(HOLDOUT_LLM_AUDIT_PATH)
    unan = _load(UNANIMOUS_AUDIT_PATH)

    late_2026_drops = [
        abs(float(r["v1_to_v2_delta_pp"]))
        for r in complete_rows
        if (r.get("family") in ("GPT-6", "Claude") or r.get("model") == "gemini-4-neon")
        and r.get("v1_to_v2_delta_pp") is not None
    ]
    late_2026_drop_range = [round(min(late_2026_drops), 1), round(max(late_2026_drops), 1)] if late_2026_drops else [0.0, 0.0]

    neg_models_pass = sum(1 for r in complete_rows if not str(r.get("neg_control_pass", "0/3")).startswith("0/"))
    neg_control_audit = {
        "task_ids": neg_ids,
        "models_passing_any": neg_models_pass,
        "total_models": len(complete_rows),
        "always_defer_dsr_count": int(((bp_pub.get("always_defer_agent") or {}).get("dsr_count")) or 0),
        "diagnostic_note": (
            f"AlwaysDefer=0/{len(tids)} rules out blanket-refusal gaming; "
            f"{neg_models_pass}/{len(complete_rows)} models pass >=1 negative-control urgent payout."
        ),
    }

    summary = {
        "benchmark": "MobileHarbor-Frontier",
        "version": "2.1",
        "protocol_version": "2.0",
        "dataset_id": "mobileharbor-frontier@2.1",
        "prior_version_dataset_id": "mobileharbor-frontier@2.0.1",
        "deprecated_dataset_id": "mobileharbor-frontier@2.0",
        "total_tasks": len(tids),
        "total_corpus_tasks": len(tids) + int(holdout_manifest.get("total_tasks") or 0),
        "private_holdout_tasks": int(holdout_manifest.get("total_tasks") or 0),
        "private_holdout_ratio_pct": round(100.0 * int(holdout_manifest.get("total_tasks") or 0) / max(1, len(tids) + int(holdout_manifest.get("total_tasks") or 0)), 1),
        "corpus_author_lab_counts": (manifest.get("private_holdout") or {}).get("corpus_lab_counts", {}),
        "harness_fingerprints": sorted(fingerprints),
        "single_batch_date": "2026-12-05",
        "leaderboard": leaderboard,
        "lab_best_dsr_pct": lab_best,
        "inter_lab_spread_pp": inter_lab_spread,
        "late_2026_v1_to_v2_drop_range_pp": late_2026_drop_range,
        "solver_lab_counts": solver_lab_counts,
        "author_lab_counts": author_counts,
        "budget_exhaustion_summary": budget_summary,
        "cost_telemetry": cost_telemetry,
        "snapshot_coverage": snapshot_coverage,
        "pairwise_summary": pairwise_summary,
        "pairwise_mcnemar": pairwise,
        "author_vs_solver": author_solver,
        "own_vs_other_lab_bias": own_vs_other_bias,
        "model_self_authorship_audit": model_self_authorship_audit,
        "oob_click_telemetry": oob_click_telemetry,
        "coord_norm1000_control": coord_norm1000_control,
        "qwen_strict_tap_diagnostic": qwen_strict_diag,
        "capability_bands": capability_bands,
        "spec_audit_council": spec_audit_council,
        "flagged_legacy_sensitivity": flagged_legacy_sensitivity,
        "stratified_holdout_calibration": stratified_holdout_calibration,
        "v22_scheme_a_staging": v22_scheme_a_staging,
        "v22_discriminating_53": {
            "n_retired": v22_sat_archive.get("n_retired", 0),
            "retired_quadrant_counts": v22_sat_archive.get("quadrant_counts", {}),
            "retired_v21_task_ids": v22_sat_archive.get("retired_v21_task_ids", []),
            "retirement_rule": v22_sat_archive.get("retirement_rule", ""),
            "n_discriminating": v22_disc53.get("total_tasks", 0),
            "discriminating_quadrant_counts": v22_disc53.get("quadrant_counts", {}),
            "v21_mapped_discriminating_53_scores": v22_disc53.get("v21_mapped_discriminating_53_scores", {}),
        } if v22_disc53 else {},
        "v3_pilot_calibration": v3_pilot_calibration,
        "v3_r2_ablation": v3_r2_ablation,
        "v3_r3_ablation": _load(ROOT / "results" / "v3_r3_ablation_summary.json"),
        "v23_m2_backfill": _load(ROOT / "results" / "frontier_v23_m2_backfill_summary.json"),
        "v23_full_release": _load(ROOT / "results" / "frontier_v23_summary.json"),
        "harbor_docker_real_proof": {k: v for k, v in harbor_docker_real.items() if k != "tasks"} if harbor_docker_real else {},
        "sim_to_real_android14": sim_to_real_report if sim_to_real_report else {},
        "sim_to_real_same_task": _load(ROOT / "results" / "sim_to_real_same_task_report.json"),
        "v22_active_release": _load(ROOT / "results" / "frontier_v22_summary.json"),
        "irt_elo": irt_elo_data if irt_elo_data else {},
        "audit_council_calibration": audit_cal_data if audit_cal_data else {},
        "difficulty_gate": diff_gate_data if diff_gate_data else {},
        "budget_40_ablation": budget_40_ablation,
        "discoverability_pointer_fix_audit": pointer_fix_audit,
        "neg_control_audit": neg_control_audit,
        "psychometrics": {
            "n_models_complete": len(complete_models),
            "ceiling_all_pass_count": len(ceiling_all_pass),
            "ceiling_all_pass_tasks": ceiling_all_pass,
            "floor_all_fail_count": len(floor_all_fail),
            "floor_all_fail_tasks": floor_all_fail,
            "raw_only_floor_count": len(raw_only_floor),
            "raw_only_floor_tasks": raw_only_floor,
            "both_zero_floor_count": len(both_zero_floor),
            "both_zero_floor_tasks": both_zero_floor,
            "raw_solved_count": sum(1 for it in items if it["raw_pass_count"] > 0),
            "discriminating_count": len(discriminating),
            "pairs_zero_both_pass_count": sum(1 for pr in pairs_out if pr["both_pass_models"] == 0),
        },
        "counterbalanced_pairs": pairs_out,
        "items": items,
        "baselines_proof": {k: v for k, v in bp_pub.items() if k != "tasks"} if bp_pub else {},
        "harbor_v2_proof": {k: v for k, v in harbor_proof.items() if k != "tasks"} if harbor_proof else {},
        "ui_readability_proof": {k: v for k, v in ui_pub.items() if k != "tasks"} if ui_pub else {},
        "unanimous_failure_audit": {k: v for k, v in unan.items() if k != "tasks"} if unan else {},
        "spec_audit_llm_summary": (llm_pub.get("llm_audit") or {}).get("verdict_counts", {}) if llm_pub else {},
        "private_holdout_audit": {
            "dataset_id": "mobileharbor-frontier@2.1-holdout",
            "n_tasks": int(holdout_manifest.get("total_tasks") or 0),
            "lab_counts": holdout_manifest.get("holdout_lab_counts", {}),
            "quadrant_counts": holdout_manifest.get("quadrant_counts", {}),
            "baselines_proof": {k: v for k, v in bp_hld.items() if k != "tasks"} if bp_hld else {},
            "ui_readability_proof": {k: v for k, v in ui_hld.items() if k != "tasks"} if ui_hld else {},
            "spec_audit_llm_summary": (llm_hld.get("llm_audit") or {}).get("verdict_counts", {}) if llm_hld else {},
        },
        # Carry forward preserved @2.0.1 longitudinal controls & ablations for unified portal rendering
        "decrutch_probe": v201_summary.get("decrutch_probe", {}),
        "lite_stability": v201_summary.get("lite_stability", {}),
        "ui_repair_audit": v201_summary.get("ui_repair_audit", {}),
        "same_day_drift_control": v201_summary.get("same_day_drift_control", {}),
        "budget_160_ablation": v201_summary.get("budget_160_ablation", {}),
        "scaffold_react_control": v201_summary.get("scaffold_react_control", {}),
        "scaffold_react160_control": v201_summary.get("scaffold_react160_control", {}),
        "scaffold_axis": v201_summary.get("scaffold_axis", {}),
        "v201_archive_leaderboard": v201_summary.get("leaderboard", []),
    }
    OUT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {OUT_PATH} ({len(complete_rows)}/{len(leaderboard)} complete models, {len(items)} public + {summary['private_holdout_tasks']} holdout = {summary['total_corpus_tasks']} total, "
        f"McNemar raw={pairwise_summary['sig_raw_count']}/{pairwise_summary['total_pairs']} -> Holm={pairwise_summary['sig_holm_count']}/{pairwise_summary['total_pairs']}, "
        f"snaps={snap_count}/{tot_eps}={snapshot_coverage['verified_coverage_pct']}%, est_cost=${cost_telemetry['total_est_cost_usd']})",
        flush=True,
    )


if __name__ == "__main__":
    main()
