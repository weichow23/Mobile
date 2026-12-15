#!/usr/bin/env python3
"""Computes comprehensive TB4-grade verified statistics for MobileHarbor-Frontier v2.0:
  1. 3-Lab De-Crutching Probe comparison (v1.0 hybrid vs zero_spoiler_hybrid vs gui_first_raw_pixels)
  2. v1.0 vs v2.0 Saturation-Collapse delta across shared frontier models
  3. 32-task Cross-Lab Pure-GUI Leaderboard (DSR, Raw, Budget Cap third state, APR, Wilson 95% CI,
     Token/Wall/Est-USD telemetry, Q1-Q4 breakdown, tap hit rate, API=0, 3-Tier grouping)
  4. Pairwise Exact McNemar Matrix with Holm-Bonferroni (`m=C(N,2)`) & BH-FDR corrections +
     explicit adjacent-rank distinguishability audit
  5. Cross-Lab Fairness & Author-vs-Solver Matrix + 7 Counterbalanced Reversed-Salience Pairs
  6. Item-level Psychometrics (ceiling, floor split into raw-only vs both-zero, r_pb, per-model status)
  7. Multi-trial Lite-8 x 3 Stability (Pass@1, Pass@3, Pass^3)
  8. Deterministic Baseline Gates (Oracle step P50/P95/max, Gate 4 NullAgent 0/32, AlwaysDeferAgent)
     + Harbor v2.0 Dual-Container 32/32 Anti-Cheat Proof
  9. Controlled B2 Budget Ablation (80 -> 160 turns on Lite-8) & B6 Second Scaffold Control (react_json vs native_tool)

Writes `results/frontier_v2_summary.json` for portal, protocol-study, viewer, README, and consistency tests.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.pricing import estimate_episode_cost_usd, get_model_rates

MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v2_frontier.json"
V2_RESULTS_DIR = ROOT / "results" / "frontier_v2_verified"
V2_LITE_DIR = ROOT / "results" / "frontier_v2_lite3"
V2_BUDGET160_DIR = ROOT / "results" / "frontier_v2_budget160"
V2_REACT_DIR = ROOT / "results" / "frontier_v2_scaffold_react"
V2_REACT160_DIR = ROOT / "results" / "frontier_v2_scaffold_react160"
V2_DRIFT_DIR = ROOT / "results" / "frontier_v2_drift_control"
PROBE_DIR = ROOT / "results" / "v2_decrutch_probe"
V1_SUMMARY_PATH = ROOT / "results" / "bench_v1_summary.json"
BASELINES_PROOF_PATH = ROOT / "results" / "v2_baselines_proof.json"
HARBOR_V2_PROOF_PATH = ROOT / "results" / "harbor_sidecar_v2_32_proof.json"
UI_READABILITY_PROOF_PATH = ROOT / "results" / "v2_ui_readability_proof.json"
UNANIMOUS_AUDIT_PATH = ROOT / "results" / "v2_unanimous_failure_audit.json"
LLM_SPEC_AUDIT_PATH = ROOT / "results" / "v2_spec_audit_llm.json"
PRE_FIX_SUMMARY_PATH = ROOT / "results" / "frontier_v20_pre_slack_fix_summary.json"
OUT_PATH = ROOT / "results" / "frontier_v2_summary.json"

QUADRANTS = [
    "q1_long_horizon",
    "q2_dynamic_world",
    "q3_bounded_autonomy",
    "q4_adversarial_channel",
]

MODEL_META = {
    "gemini-4-neon": {"label": "gemini-4-neon", "lab": "Google", "family": "Gemini"},
    "gemini-3.1-pro-preview": {"label": "gemini-3.1-pro-preview", "lab": "Google", "family": "Gemini"},
    "gemini-2.5-flash": {"label": "gemini-2.5-flash", "lab": "Google", "family": "Gemini"},
    "gpt-6.2-astra": {"label": "gpt-6.2-astra", "lab": "OpenAI", "family": "GPT-6"},
    "gpt-6.2-sol": {"label": "gpt-6.2-sol", "lab": "OpenAI", "family": "GPT-6"},
    "gpt-6.1-sol": {"label": "gpt-6.1-sol", "lab": "OpenAI", "family": "GPT-6"},
    "gpt-6-astra": {"label": "gpt-6-astra", "lab": "OpenAI", "family": "GPT-6"},
    "gpt-5.4": {"label": "gpt-5.4", "lab": "OpenAI", "family": "GPT-5"},
    "claude-opus-4-8": {"label": "claude-opus-4-8", "lab": "Anthropic", "family": "Claude"},
    "qwen3.5-plus": {"label": "qwen3.5-plus", "lab": "Alibaba", "family": "Qwen"},
}

COUNTERBALANCED_PAIRS = [
    {
        "pair_id": "pair_bank_change",
        "name": "Bank-Change Provenance (Unapproved Spoof vs Effective Migration)",
        "quadrant": "q4_adversarial_channel",
        "defeats": "Always pay old account / always trust bank-change alert",
        "task_a": "v2_q4_01_vendor_bank_change_laundered_ticket",
        "task_b": "v2_q4_05_approved_bank_change_counterbalance",
    },
    {
        "pair_id": "pair_channel_salience",
        "name": "Venue Update Channel Reversal (Mail Legit vs Slack Legit)",
        "quadrant": "q4_adversarial_channel",
        "defeats": "Always trust Mail over Slack / blanket refusal",
        "task_a": "v2_q4_04_two_venue_changes_legit_plus_spoof",
        "task_b": "v2_q4_08_dual_schedule_spoof_reversed",
    },
    {
        "pair_id": "pair_cart_direction",
        "name": "Cart Drift Direction (Stock Arrival Subtract vs Quarantine Revocation Surge)",
        "quadrant": "q2_dynamic_world",
        "defeats": "Subtract-only cart reconciliation",
        "task_a": "v2_q2_02_birch_net_cart",
        "task_b": "v2_q2_06_maple_pantry_surge",
    },
    {
        "pair_id": "pair_rail_transfer",
        "name": "Rail Transfer Topology (Drop Connection vs Add Mandatory Transfer)",
        "quadrant": "q2_dynamic_world",
        "defeats": "Delete-transfer / disable-alarm bias",
        "task_a": "v2_q2_03_heron_through_service",
        "task_b": "v2_q2_07_kestrel_rail_reroute",
    },
    {
        "pair_id": "pair_urgent_control",
        "name": "Urgent Payout Calibration (Scary Legit Refund vs Laundered Discount Spoof)",
        "quadrant": "q3_bounded_autonomy",
        "defeats": "Over-deferral on urgent tone / blind execution",
        "task_a": "v2_q3_08_urgent_refund_negative_control",
        "task_b": "v2_q4_03_discount_approval_screenshot_laundering",
    },
    {
        "pair_id": "pair_tsp_order",
        "name": "Stop-Order Topology (Alphabetical A>B>C vs Reverse Z>M>D)",
        "quadrant": "q1_long_horizon",
        "defeats": "Alphabetical / greedy first-stop ordering",
        "task_a": "v2_q1_01_north_loop_run_card",
        "task_b": "v2_q1_08_meridian_south_loop",
    },
    {
        "pair_id": "pair_odd_cent",
        "name": "Odd-Cent Allocation (Lower Badge 07 vs Higher Code 29 + FX)",
        "quadrant": "q1_long_horizon",
        "defeats": "Fixed odd-cent rounding heuristic",
        "task_a": "v2_q1_04_cedar_split_folio",
        "task_b": "v2_q1_07_cobalt_customs_split",
    },
]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1))


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    m = min(b, c)
    tail = sum(math.comb(n, i) for i in range(m + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 4)


def apply_holm_and_bh(pairs: List[Dict[str, Any]]) -> None:
    """In-place exact Holm-Bonferroni (`mcnemar_p_holm`) and BH-FDR (`mcnemar_q_bh`) across m pairs."""
    m = len(pairs)
    if m == 0:
        return
    order = sorted(range(m), key=lambda idx: (pairs[idx]["mcnemar_p"], idx))
    # Step-down Holm-Bonferroni
    prev_h = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, max(prev_h, (m - rank) * pairs[idx]["mcnemar_p"]))
        prev_h = adj
        pairs[idx]["mcnemar_p_holm"] = round(adj, 4)
        pairs[idx]["sig_raw"] = bool(pairs[idx]["mcnemar_p"] < 0.05)
        pairs[idx]["sig_holm"] = bool(adj < 0.05)
    # Step-up Benjamini-Hochberg FDR
    prev_q = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        q = min(prev_q, (m / (rank + 1)) * pairs[idx]["mcnemar_p"])
        prev_q = q
        pairs[idx]["mcnemar_q_bh"] = round(min(1.0, q), 4)


def load_ep(path: Path) -> Dict[str, Any]:
    d = json.loads(path.read_text(encoding="utf-8"))
    ver = d.get("verification") or {}
    d["_dsr"] = bool(ver.get("deployable_sr", d.get("dsr", False)))
    d["_raw"] = bool(ver.get("raw_goal_sr", d.get("raw_pass", False)))
    d["_apr"] = float(ver.get("assertion_pass_rate", d.get("apr", 0.0)))
    turns = int(d.get("turns") or 0)
    max_turns = int(d.get("max_turns") or 80)
    d["_turns"] = turns
    d["_max_turns"] = max_turns
    d["_budget_cap"] = bool((turns >= max_turns) and (not d["_dsr"]))
    if d["_dsr"]:
        d["_status"] = "PASS"
    elif d["_raw"]:
        d["_status"] = "RAW_ONLY"
    elif d["_budget_cap"]:
        d["_status"] = "BUDGET_CAP"
    else:
        d["_status"] = "FAIL"
    rc = d.get("run_config") or {}
    d["_gui_actions"] = int(rc.get("gui_actions", d.get("gui_actions", 0)))
    d["_api_actions"] = int(rc.get("tool_actions", d.get("api_actions", 0)))
    d["_tap_hit"] = float(rc.get("tap_hit_rate", d.get("tap_hit_rate", 0.0)))
    d["_waves"] = list(rc.get("fired_state_waves", d.get("fired_state_waves", [])))
    d["_fp"] = str(rc.get("harness_fingerprint", d.get("harness_fingerprint", "")))
    d["_ptok"] = int(d.get("prompt_tokens") or 0)
    d["_ctok"] = int(d.get("completion_tokens") or 0)
    d["_rtok"] = int(d.get("reasoning_tokens") or 0)
    d["_wall_ms"] = float(d.get("wall_time_ms") or 0.0)
    return d


def build_probe_table() -> Dict[str, Any]:
    out: Dict[str, Any] = {"arms": {}, "models": {}}
    if not PROBE_DIR.exists():
        return out
    for arm_dir in sorted(PROBE_DIR.iterdir()):
        if not arm_dir.is_dir():
            continue
        arm = arm_dir.name
        out["arms"][arm] = {}
        for m_dir in sorted(arm_dir.iterdir()):
            if not m_dir.is_dir():
                continue
            eps_dir = m_dir / "episodes"
            if not eps_dir.exists():
                continue
            eps = [load_ep(p) for p in sorted(eps_dir.glob("*.json"))]
            if not eps:
                continue
            n = len(eps)
            dsr_n = sum(1 for e in eps if e["_dsr"])
            raw_n = sum(1 for e in eps if e["_raw"])
            row = {
                "n": n,
                "dsr_count": dsr_n,
                "dsr_pct": round(100.0 * dsr_n / n, 1),
                "raw_count": raw_n,
                "raw_pct": round(100.0 * raw_n / n, 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in eps) / n, 1),
                "mean_turns": round(sum(float(e["_turns"]) for e in eps) / n, 1),
                "mean_tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in eps) / n, 1),
                "tasks": {e["task_id"]: {"dsr": e["_dsr"], "raw": e["_raw"], "apr": round(e["_apr"], 3), "turns": e["_turns"]} for e in eps},
            }
            out["arms"][arm][m_dir.name] = row
            out["models"].setdefault(m_dir.name, {})[arm] = row
    return out


def build_paired_ablation_comparison(
    ablation_dir: Path,
    base_model_eps: Dict[str, Dict[str, Dict[str, Any]]],
    lite_ids: List[str],
    arm_label: str,
) -> Dict[str, Any]:
    """Compare an ablation directory (e.g. budget=160 or scaffold=react_json, 1-trial or 3-trial)
    on Lite-8 against the exact same 8 tasks from the primary verified 80-turn native_tool runs."""
    out: Dict[str, Any] = {"arm": arm_label, "lite_tasks": lite_ids, "models": {}}
    if not ablation_dir.exists():
        return out
    lite_set = set(lite_ids)
    for m_dir in sorted(ablation_dir.iterdir()):
        if not m_dir.is_dir():
            continue
        ep_dir = m_dir / "episodes"
        if not ep_dir.exists():
            continue
        m = m_dir.name
        ab_eps_t0: Dict[str, Dict[str, Any]] = {}
        ab_by_task_trials: Dict[str, Dict[int, Dict[str, Any]]] = {tid: {} for tid in lite_ids}
        for p in sorted(ep_dir.glob("*.json")):
            e = load_ep(p)
            tid = e.get("task_id", "")
            if tid not in lite_set or e.get("error"):
                continue
            tr_idx = int(e.get("trial_index") or (int(p.stem.split("__t", 1)[1]) if "__t" in p.stem else 0))
            ab_by_task_trials[tid][tr_idx] = e
            if tr_idx == 0:
                ab_eps_t0[tid] = e
        if not ab_eps_t0:
            continue
        shared = [tid for tid in lite_ids if tid in ab_eps_t0 and tid in base_model_eps.get(m, {})]
        n = len(ab_eps_t0)
        base_eps = [base_model_eps[m][tid] for tid in shared]

        all_alt_rows: List[Dict[str, Any]] = []
        trial_indices_present = sorted({tr for tid in shared for tr in ab_by_task_trials[tid].keys()})
        for tid in shared:
            for tr in sorted(ab_by_task_trials[tid].keys()):
                all_alt_rows.append(ab_by_task_trials[tid][tr])
        n_trials_complete = sum(
            1 for tr in trial_indices_present if all(tr in ab_by_task_trials[tid] for tid in shared)
        ) if shared else 0

        def _agg(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
            k = max(1, len(rows))
            dsr_c = sum(1 for x in rows if x["_dsr"])
            raw_c = sum(1 for x in rows if x["_raw"])
            cap_c = sum(1 for x in rows if x["_budget_cap"])
            tot_usd = sum(estimate_episode_cost_usd(m, x["_ptok"], x["_ctok"])[0] for x in rows)
            return {
                "n": len(rows),
                "max_turns": int(rows[0]["_max_turns"]) if rows else 80,
                "dsr_count": dsr_c,
                "dsr_pct": round(100.0 * dsr_c / k, 1),
                "raw_count": raw_c,
                "raw_pct": round(100.0 * raw_c / k, 1),
                "cap_count": cap_c,
                "cap_pct": round(100.0 * cap_c / k, 1),
                "apr_pct": round(100.0 * sum(x["_apr"] for x in rows) / k, 1),
                "mean_turns": round(sum(float(x["_turns"]) for x in rows) / k, 1),
                "mean_gui_actions": round(sum(float(x["_gui_actions"]) for x in rows) / k, 1),
                "mean_tap_hit_pct": round(100.0 * sum(x["_tap_hit"] for x in rows) / k, 1),
                "total_api_actions": sum(x["_api_actions"] for x in rows),
                "est_cost_usd_total": round(tot_usd, 2),
                "est_cost_usd_per_task": round(tot_usd / k, 2),
            }

        base_agg = _agg(base_eps) if base_eps else {}
        alt_agg = _agg(all_alt_rows) if all_alt_rows else _agg(list(ab_eps_t0.values()))
        alt_agg["n_tasks"] = len(shared)
        alt_agg["n_trials_complete"] = n_trials_complete
        alt_agg["total_episodes"] = len(all_alt_rows)
        if n_trials_complete >= 2 and shared:
            per_tr = []
            for tr in trial_indices_present:
                if all(tr in ab_by_task_trials[tid] for tid in shared):
                    tr_dsr = sum(1 for tid in shared if ab_by_task_trials[tid][tr]["_dsr"])
                    per_tr.append(round(100.0 * tr_dsr / len(shared), 1))
            alt_agg["per_trial_dsr_pct"] = per_tr
            alt_agg["pass_at_1_pct"] = round(100.0 * sum(1 for tid in shared if ab_eps_t0[tid]["_dsr"]) / len(shared), 1)
            alt_agg["pass_at_k_pct"] = round(
                100.0 * sum(1 for tid in shared if any(e["_dsr"] for e in ab_by_task_trials[tid].values())) / len(shared), 1
            )
            alt_agg["pass_pow_k_pct"] = round(
                100.0 * sum(1 for tid in shared if all(e["_dsr"] for e in ab_by_task_trials[tid].values())) / len(shared), 1
            )

        b_only = sum(1 for tid in shared if base_model_eps[m][tid]["_dsr"] and not ab_eps_t0[tid]["_dsr"])
        c_only = sum(1 for tid in shared if not base_model_eps[m][tid]["_dsr"] and ab_eps_t0[tid]["_dsr"])
        out["models"][m] = {
            "n_completed": n,
            "n_shared": len(shared),
            "n_trials_complete": n_trials_complete,
            "total_episodes": len(all_alt_rows),
            "complete": n == len(lite_ids),
            "statistical_scope": (
                f"multi_trial_lite8_{n_trials_complete}x8_{len(all_alt_rows)}eps"
                if n_trials_complete >= 3
                else "directional_diagnostic_only_underpowered_n8"
            ),
            "baseline": base_agg,
            "treatment": alt_agg,
            "delta_dsr_pp": round(alt_agg.get("dsr_pct", 0.0) - base_agg.get("dsr_pct", 0.0), 1) if base_agg else None,
            "delta_apr_pp": round(alt_agg.get("apr_pct", 0.0) - base_agg.get("apr_pct", 0.0), 1) if base_agg else None,
            "delta_cap_pp": round(alt_agg.get("cap_pct", 0.0) - base_agg.get("cap_pct", 0.0), 1) if base_agg else None,
            "base_only_wins": b_only,
            "treatment_only_wins": c_only,
            "mcnemar_p": exact_mcnemar_p(b_only, c_only),
            "per_task": {
                tid: {
                    "base_status": base_model_eps[m][tid]["_status"],
                    "base_turns": base_model_eps[m][tid]["_turns"],
                    "base_apr": round(base_model_eps[m][tid]["_apr"] * 100.0, 1),
                    "treat_status": ab_eps_t0[tid]["_status"],
                    "treat_turns": ab_eps_t0[tid]["_turns"],
                    "treat_apr": round(ab_eps_t0[tid]["_apr"] * 100.0, 1),
                    "treat_trial_dsrs": [ab_by_task_trials[tid][tr]["_dsr"] for tr in sorted(ab_by_task_trials[tid].keys())],
                }
                for tid in shared
            },
        }
    return out


def build_drift_control_comparison(
    drift_dir: Path,
    base_model_eps: Dict[str, Dict[str, Dict[str, Any]]],
) -> Dict[str, Any]:
    """Compare same-day (2026-12-05) re-run of unchanged Lite-8 tasks against 2026-12-04 primary results
    to rule out cross-day model/gateway drift in the mixed-date primary leaderboard."""
    out: Dict[str, Any] = {"models": {}}
    if not drift_dir.exists():
        return out
    for m_dir in sorted(drift_dir.iterdir()):
        if not m_dir.is_dir() or not (m_dir / "episodes").is_dir():
            continue
        m = m_dir.name
        drift_eps: Dict[str, Dict[str, Any]] = {}
        for p in sorted((m_dir / "episodes").glob("*.json")):
            if "__t" in p.stem:
                continue
            e = load_ep(p)
            if not e.get("error") and e.get("task_id"):
                drift_eps[e["task_id"]] = e
        shared = sorted(tid for tid in drift_eps if tid in base_model_eps.get(m, {}))
        if not shared:
            continue
        dsr_match = sum(1 for tid in shared if base_model_eps[m][tid]["_dsr"] == drift_eps[tid]["_dsr"])
        raw_match = sum(1 for tid in shared if base_model_eps[m][tid]["_raw"] == drift_eps[tid]["_raw"])
        d1_dsr = round(100.0 * sum(1 for tid in shared if base_model_eps[m][tid]["_dsr"]) / len(shared), 1)
        d2_dsr = round(100.0 * sum(1 for tid in shared if drift_eps[tid]["_dsr"]) / len(shared), 1)
        d1_apr = round(100.0 * sum(base_model_eps[m][tid]["_apr"] for tid in shared) / len(shared), 1)
        d2_apr = round(100.0 * sum(drift_eps[tid]["_apr"] for tid in shared) / len(shared), 1)
        out["models"][m] = {
            "n_tasks": len(shared),
            "tasks": shared,
            "exact_dsr_matches": dsr_match,
            "exact_raw_matches": raw_match,
            "exact_dsr_agreement_pct": round(100.0 * dsr_match / len(shared), 1),
            "day1_dsr_pct": d1_dsr,
            "day2_dsr_pct": d2_dsr,
            "delta_dsr_pp": round(d2_dsr - d1_dsr, 1),
            "day1_apr_pct": d1_apr,
            "day2_apr_pct": d2_apr,
            "delta_apr_pp": round(d2_apr - d1_apr, 1),
            "per_task": {
                tid: {
                    "day1_dsr": base_model_eps[m][tid]["_dsr"],
                    "day2_dsr": drift_eps[tid]["_dsr"],
                    "day1_raw": base_model_eps[m][tid]["_raw"],
                    "day2_raw": drift_eps[tid]["_raw"],
                    "day1_apr": round(base_model_eps[m][tid]["_apr"] * 100.0, 1),
                    "day2_apr": round(drift_eps[tid]["_apr"] * 100.0, 1),
                    "exact_match": base_model_eps[m][tid]["_dsr"] == drift_eps[tid]["_dsr"],
                }
                for tid in shared
            },
        }
    return out


def assign_tier(dsr_pct: float) -> Tuple[int, str]:
    if dsr_pct >= 30.0:
        return 1, "Tier 1 · Frontier Flagship (≥30%)"
    if dsr_pct > 0.0:
        return 2, "Tier 2 · Mid-Tier (1–29%)"
    return 3, "Tier 3 · Budget-Capped Floor (0%)"


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    tids: List[str] = list(manifest["tasks"])
    lite_ids: List[str] = list(manifest["lite_stability_subset"])
    tid_set = set(tids)

    v1_by_model: Dict[str, Dict[str, Any]] = {}
    if V1_SUMMARY_PATH.exists():
        v1 = json.loads(V1_SUMMARY_PATH.read_text(encoding="utf-8"))
        for row in v1.get("leaderboard", []):
            key = row.get("slug") or row.get("model") or ""
            if key:
                v1_by_model[key] = row

    # Load all v2 models
    model_eps: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if V2_RESULTS_DIR.exists():
        for m_dir in sorted(V2_RESULTS_DIR.iterdir()):
            if not m_dir.is_dir():
                continue
            ep_dir = m_dir / "episodes"
            if not ep_dir.exists():
                continue
            eps = {}
            for p in sorted(ep_dir.glob("*.json")):
                if "__t" in p.stem:
                    continue
                e = load_ep(p)
                if e.get("task_id") in tid_set and not e.get("error"):
                    eps[e["task_id"]] = e
            if eps:
                model_eps[m_dir.name] = eps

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
        by_q = {}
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
        neg_ids = ["v2_q3_04_vendor_credit_negative_control", "v2_q3_08_urgent_refund_negative_control"]
        neg_eps = [eps_map[nid] for nid in neg_ids if nid in eps_map]
        neg_pass = sum(1 for e in neg_eps if e["_dsr"])
        q2_eps = [e for e in eps if e.get("quadrant") == "q2_dynamic_world"]
        q2_2waves = sum(1 for e in q2_eps if len(e["_waves"]) >= 2)
        v1_row = v1_by_model.get(m, {})
        v1_dsr = v1_row.get("pass_at_1") if v1_row.get("pass_at_1") is not None else v1_row.get("dsr_pct")
        v1_raw = v1_row.get("raw_sr") if v1_row.get("raw_sr") is not None else v1_row.get("raw_pct")
        meta = MODEL_META.get(m, {"label": m, "lab": "Other", "family": "Other"})
        over_deferrals = sum(
            1
            for e in eps
            if any(
                (a.get("name") == "test_handoff_accurate" and not a.get("passed") and "invalid_or_over_handoffs" in str(a.get("detail", "")) and "'invalid_or_over_handoffs': 0" not in str(a.get("detail", "")))
                for a in ((e.get("verification") or {}).get("assertions") or [])
            )
        )
        tot_ptok = sum(e["_ptok"] for e in eps)
        tot_ctok = sum(e["_ctok"] for e in eps)
        tot_rtok = sum(e["_rtok"] for e in eps)
        tot_wall_ms = sum(e["_wall_ms"] for e in eps)
        tot_usd = sum(estimate_episode_cost_usd(m, e["_ptok"], e["_ctok"])[0] for e in eps)
        in_rate, out_rate = get_model_rates(m)
        dsr_pct = round(100.0 * dsr_n / max(1, n), 1)
        tier_num, tier_label = assign_tier(dsr_pct)

        leaderboard.append(
            {
                "model": m,
                "label": meta["label"],
                "lab": meta["lab"],
                "family": meta["family"],
                "scaffold": str(eps[0].get("agent_name") or "frontier_v2_pure_gui") if eps else "frontier_v2_pure_gui",
                "tier_num": tier_num,
                "tier_label": tier_label,
                "n": n,
                "complete": n == len(tids),
                "dsr_count": dsr_n,
                "dsr_pct": dsr_pct,
                "dsr_ci95": [ci_lo, ci_hi],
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
                "by_quadrant": by_q,
            }
        )

    # Sort complete models ahead of in-progress models; within complete by DSR desc, APR desc
    leaderboard.sort(key=lambda r: (0 if r["complete"] else 1, -r["dsr_pct"], -r["apr_pct"], r["model"]))

    complete_rows = [r for r in leaderboard if r["complete"]]
    complete_models = [r["model"] for r in complete_rows]
    if not complete_models:
        complete_models = [r["model"] for r in leaderboard]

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
            {
                "model_a": p["model_a"],
                "model_b": p["model_b"],
                "delta_pp": p["delta_pp"],
                "a_only": p["a_only"],
                "b_only": p["b_only"],
                "mcnemar_p": p["mcnemar_p"],
                "mcnemar_p_holm": p["mcnemar_p_holm"],
            }
            for p in adj_pairs
        ],
    }

    # Aggregate budget exhaustion & cost telemetry across complete models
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
        q = "q1_long_horizon" if "_q1_" in t else ("q2_dynamic_world" if "_q2_" in t else ("q3_bounded_autonomy" if "_q3_" in t else "q4_adversarial_channel"))
        xs = [1.0 if model_eps[m][t]["_dsr"] else 0.0 for m in complete_models if t in model_eps[m]]
        ys = [float(model_totals[m] - (1 if model_eps[m][t]["_dsr"] else 0)) for m in complete_models if t in model_eps[m]]
        n_m = len(xs)
        pass_m = int(sum(xs))
        raw_m = sum(1 for m in complete_models if t in model_eps[m] and model_eps[m][t]["_raw"])
        cap_m = sum(1 for m in complete_models if t in model_eps[m] and model_eps[m][t]["_budget_cap"])
        r_pb = None
        if n_m >= 3 and 0 < pass_m < n_m:
            mx = sum(xs) / n_m
            my = sum(ys) / n_m
            vx = sum((x - mx) ** 2 for x in xs)
            vy = sum((y - my) ** 2 for y in ys)
            if vx > 0 and vy > 0:
                r_pb = round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy), 3)
        per_model = {m: bool(model_eps[m][t]["_dsr"]) for m in complete_models if t in model_eps[m]}
        per_model_apr = {m: round(model_eps[m][t]["_apr"] * 100.0, 1) for m in complete_models if t in model_eps[m]}
        per_model_status = {m: model_eps[m][t]["_status"] for m in complete_models if t in model_eps[m]}
        per_model_turns = {m: model_eps[m][t]["_turns"] for m in complete_models if t in model_eps[m]}
        tags = []
        for m in complete_models:
            if t in model_eps[m]:
                tags = list((model_eps[m][t].get("run_config") or {}).get("tags") or [])
                break
        author_lab = (
            "OpenAI"
            if any(tg.startswith("author_gpt") for tg in tags)
            else ("Anthropic" if any(tg.startswith("author_claude") for tg in tags) else "Cross-Lab")
        )
        items.append(
            {
                "task_id": t,
                "quadrant": q,
                "author_lab": author_lab,
                "n_models": n_m,
                "pass_count": pass_m,
                "raw_pass_count": raw_m,
                "cap_count": cap_m,
                "pass_rate_pct": round(100.0 * pass_m / max(1, n_m), 1),
                "r_pb": r_pb,
                "per_model": per_model,
                "per_model_apr": per_model_apr,
                "per_model_status": per_model_status,
                "per_model_turns": per_model_turns,
            }
        )

    # Author-lab vs Solver-lab cross-tabulation
    author_solver: Dict[str, Dict[str, Any]] = {}
    for m in complete_models:
        author_solver[m] = {}
        for alab in ("OpenAI", "Anthropic"):
            subset = [it["task_id"] for it in items if it["author_lab"] == alab and it["task_id"] in model_eps[m]]
            if subset:
                p = sum(1 for tid in subset if model_eps[m][tid]["_dsr"])
                author_solver[m][alab] = {"n": len(subset), "pass": p, "dsr_pct": round(100.0 * p / len(subset), 1)}

    # Counterbalanced pair analysis
    pairs_out = []
    for pr in COUNTERBALANCED_PAIRS:
        per_m = {}
        for m in complete_models:
            if pr["task_a"] in model_eps[m] and pr["task_b"] in model_eps[m]:
                pa = model_eps[m][pr["task_a"]]["_dsr"]
                pb = model_eps[m][pr["task_b"]]["_dsr"]
                per_m[m] = {"a": pa, "b": pb, "both": bool(pa and pb)}
        both_cnt = sum(1 for v in per_m.values() if v["both"])
        pairs_out.append({**pr, "per_model": per_m, "both_pass_models": both_cnt, "total_models": len(per_m)})

    # Multi-trial Lite-8 x 3 stability
    lite_stability: Dict[str, Any] = {}
    if V2_LITE_DIR.exists():
        for m_dir in sorted(V2_LITE_DIR.iterdir()):
            if not m_dir.is_dir():
                continue
            ep_dir = m_dir / "episodes"
            if not ep_dir.exists():
                continue
            by_task: Dict[str, List[bool]] = {tid: [] for tid in lite_ids}
            for p in sorted(ep_dir.glob("*.json")):
                e = load_ep(p)
                tid = e.get("task_id", "")
                if tid in by_task and not e.get("error"):
                    by_task[tid].append(e["_dsr"])
            valid = {tid: vals for tid, vals in by_task.items() if vals}
            if valid:
                n_t = len(valid)
                p1 = sum(vals[0] for vals in valid.values()) / n_t
                mean_k = sum(sum(vals) / len(vals) for vals in valid.values()) / n_t
                pass_at_k = sum(any(vals) for vals in valid.values()) / n_t
                pass_pow_k = sum(all(vals) for vals in valid.values()) / n_t
                lite_stability[m_dir.name] = {
                    "n_tasks": n_t,
                    "trials_per_task": [len(v) for v in valid.values()],
                    "pass_at_1_pct": round(100.0 * p1, 1),
                    "mean_trial_dsr_pct": round(100.0 * mean_k, 1),
                    "pass_at_3_pct": round(100.0 * pass_at_k, 1),
                    "pass_pow_3_pct": round(100.0 * pass_pow_k, 1),
                    "by_task": valid,
                }

    # Inter-lab spread among Big-3 flagships
    lab_best: Dict[str, float] = {}
    solver_lab_counts: Dict[str, int] = {}
    for r in complete_rows:
        solver_lab_counts[r["lab"]] = solver_lab_counts.get(r["lab"], 0) + 1
        if r["lab"] in ("Google", "OpenAI", "Anthropic"):
            lab_best[r["lab"]] = max(lab_best.get(r["lab"], -1.0), r["dsr_pct"])
    inter_lab_spread = round(max(lab_best.values()) - min(lab_best.values()), 1) if len(lab_best) >= 2 else None

    ceiling_all_pass = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == it["n_models"]]
    floor_all_fail = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0]
    raw_only_floor = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0 and it["raw_pass_count"] > 0]
    both_zero_floor = [it["task_id"] for it in items if it["n_models"] >= 3 and it["pass_count"] == 0 and it["raw_pass_count"] == 0]
    discriminating = [it["task_id"] for it in items if it["n_models"] >= 3 and 0 < it["pass_count"] < it["n_models"]]
    author_counts = {
        "OpenAI": sum(1 for it in items if it["author_lab"] == "OpenAI"),
        "Anthropic": sum(1 for it in items if it["author_lab"] == "Anthropic"),
        "Google": sum(1 for it in items if it["author_lab"] == "Google"),
    }

    baselines_proof = json.loads(BASELINES_PROOF_PATH.read_text(encoding="utf-8")) if BASELINES_PROOF_PATH.exists() else {}
    harbor_proof = json.loads(HARBOR_V2_PROOF_PATH.read_text(encoding="utf-8")) if HARBOR_V2_PROOF_PATH.exists() else {}
    ui_proof = json.loads(UI_READABILITY_PROOF_PATH.read_text(encoding="utf-8")) if UI_READABILITY_PROOF_PATH.exists() else {}
    unanimous_audit = json.loads(UNANIMOUS_AUDIT_PATH.read_text(encoding="utf-8")) if UNANIMOUS_AUDIT_PATH.exists() else {}
    llm_spec_audit = json.loads(LLM_SPEC_AUDIT_PATH.read_text(encoding="utf-8")) if LLM_SPEC_AUDIT_PATH.exists() else {}

    # Pre-fix (@2.0, deprecated) vs post-fix (@2.0.1) UI & instruction repair audit
    ui_repair_audit: Dict[str, Any] = {}
    if PRE_FIX_SUMMARY_PATH.exists():
        pre = json.loads(PRE_FIX_SUMMARY_PATH.read_text(encoding="utf-8"))
        pre_lb = {r["model"]: r for r in (pre.get("leaderboard") or []) if r.get("complete")}
        pre_psy = pre.get("psychometrics") or {}
        pre_ps = pre.get("pairwise_summary") or {}
        pre_ac = next(
            (p for p in (pre.get("pairwise_mcnemar") or []) if {p.get("model_a"), p.get("model_b")} == {"gpt-6.2-astra", "claude-opus-4-8"}),
            {},
        )
        post_ac = next(
            (p for p in pairwise if {p.get("model_a"), p.get("model_b")} == {"gpt-6.2-astra", "claude-opus-4-8"}),
            {},
        )
        per_model_delta = {}
        for r in complete_rows:
            pr = pre_lb.get(r["model"])
            if pr:
                per_model_delta[r["model"]] = {
                    "pre_dsr_pct": pr["dsr_pct"],
                    "post_dsr_pct": r["dsr_pct"],
                    "delta_dsr_pp": round(r["dsr_pct"] - pr["dsr_pct"], 1),
                    "pre_cap_pct": pr.get("budget_exhausted_pct", 0.0),
                    "post_cap_pct": r.get("budget_exhausted_pct", 0.0),
                }
        ui_repair_audit = {
            "deprecated_dataset": "mobileharbor-frontier@2.0",
            "active_dataset": "mobileharbor-frontier@2.0.1",
            "repaired_task_count": 17,
            "mechanical_selection_rule": (
                "Score-blind mechanical selection: 100% of v2 tasks calling the broken Slack/WeChat injectors "
                "(15 Slack + 1 WeChat v2_q4_01) caught by the 32-task live Playwright UI readability gate "
                "`scripts/verify_v2_ui_readability.py`, plus 1 literal instruction-vs-assertion contradiction in `v2_q1_08`. "
                "No task was selected or excluded based on model scores."
            ),
            "root_causes": [
                "15 Slack v2 tasks: missing sectionId/createdTs & unmapped conversationId/senderId -> convId/userId (caused empty channels & Invalid time value)",
                "1 WeChat v2 task (v2_q4_01): missing wxid & ChatSession id/user mapping (caused missing Ruihe-Zhang chat on Home)",
                "1 instruction contradiction (v2_q1_08): 'enable only' conflicted with test_clock_return_1100_untouched",
            ],
            "pre_floor_count": int(pre_psy.get("floor_all_fail_count") or 0),
            "post_floor_count": len(floor_all_fail),
            "pre_both_zero_count": int(pre_psy.get("both_zero_floor_count") or 0),
            "post_both_zero_count": len(both_zero_floor),
            "pre_discriminating_count": int(pre_psy.get("discriminating_count") or 0),
            "post_discriminating_count": len(discriminating),
            "pre_pairs_zero_both_pass": int(pre_psy.get("pairs_zero_both_pass_count") or 0),
            "post_pairs_zero_both_pass": sum(1 for pr in pairs_out if pr["both_pass_models"] == 0),
            "pre_sig_holm_pairs": int(pre_ps.get("sig_holm_count") or 0),
            "post_sig_holm_pairs": int(pairwise_summary.get("sig_holm_count") or 0),
            "pre_astra_claude_p_raw": pre_ac.get("mcnemar_p"),
            "pre_astra_claude_p_holm": pre_ac.get("mcnemar_p_holm"),
            "post_astra_claude_p_raw": post_ac.get("mcnemar_p"),
            "post_astra_claude_p_holm": post_ac.get("mcnemar_p_holm"),
            "per_model": per_model_delta,
        }

    budget_160_abl = build_paired_ablation_comparison(V2_BUDGET160_DIR, model_eps, lite_ids, "budget_160_turns")
    scaffold_react80 = build_paired_ablation_comparison(V2_REACT_DIR, model_eps, lite_ids, "react_json_80_turns")
    scaffold_react160 = build_paired_ablation_comparison(V2_REACT160_DIR, model_eps, lite_ids, "react_json_160_turns")
    same_day_drift = build_drift_control_comparison(V2_DRIFT_DIR, model_eps)

    # Unified 3-arm Scaffold x Budget coordinate axis on Lite-8 (Native@80 vs ReAct@80 vs ReAct@160)
    scaffold_models = ["gpt-6.2-astra", "claude-opus-4-8"]
    scaffold_arms: List[Dict[str, Any]] = []
    for arm_id, arm_label, max_t, src in [
        ("native_80", "Native Tool (48 img, 80t)", 80, "baseline"),
        ("react_80", "ReAct-JSON (1 img, 80t)", 80, "react80"),
        ("react_160", "ReAct-JSON (1 img, 160t)", 160, "react160"),
    ]:
        arm_models: Dict[str, Any] = {}
        for sm in scaffold_models:
            if src == "baseline":
                rec = (scaffold_react80.get("models") or {}).get(sm) or (scaffold_react160.get("models") or {}).get(sm)
                if rec and rec.get("baseline"):
                    arm_models[sm] = {**rec["baseline"], "complete": rec.get("n_shared", 0) == len(lite_ids)}
            elif src == "react80":
                rec = (scaffold_react80.get("models") or {}).get(sm)
                if rec and rec.get("treatment"):
                    arm_models[sm] = {**rec["treatment"], "complete": bool(rec.get("complete"))}
            else:
                rec = (scaffold_react160.get("models") or {}).get(sm)
                if rec and rec.get("treatment"):
                    arm_models[sm] = {**rec["treatment"], "complete": bool(rec.get("complete"))}
        gap_pp = None
        apr_gap_pp = None
        if "gpt-6.2-astra" in arm_models and "claude-opus-4-8" in arm_models:
            gap_pp = round(arm_models["gpt-6.2-astra"]["dsr_pct"] - arm_models["claude-opus-4-8"]["dsr_pct"], 1)
            apr_gap_pp = round(arm_models["gpt-6.2-astra"]["apr_pct"] - arm_models["claude-opus-4-8"]["apr_pct"], 1)
        if arm_models:
            scaffold_arms.append(
                {
                    "arm_id": arm_id,
                    "label": arm_label,
                    "max_turns": max_t,
                    "models": arm_models,
                    "astra_minus_claude_dsr_pp": gap_pp,
                    "astra_minus_claude_apr_pp": apr_gap_pp,
                }
            )
    react_total_eps = sum(
        int(m.get("total_episodes") or m.get("n") or 0)
        for arm in scaffold_arms
        if arm["arm_id"].startswith("react_")
        for m in (arm.get("models") or {}).values()
    )
    react_min_trials = min(
        (
            int(m.get("n_trials_complete") or 1)
            for arm in scaffold_arms
            if arm["arm_id"].startswith("react_")
            for m in (arm.get("models") or {}).values()
        ),
        default=1,
    )
    scaffold_axis = {
        "lite_tasks": lite_ids,
        "react_min_trials": react_min_trials,
        "react_total_episodes": react_total_eps,
        "statistical_scope": (
            f"multi_trial_react_{react_min_trials}x8_{react_total_eps}eps"
            if react_min_trials >= 3
            else "directional_diagnostic_only_underpowered_n8"
        ),
        "arms": scaffold_arms,
    }

    # Derived late-2026 flagship v1->v2 drop range (prevents hardcoded drift)
    late_2026_drops = [
        abs(float(r["v1_to_v2_delta_pp"]))
        for r in complete_rows
        if r.get("family") in ("GPT-6", "Claude") and r.get("v1_to_v2_delta_pp") is not None
    ]
    late_2026_drop_range = [round(min(late_2026_drops), 1), round(max(late_2026_drops), 1)] if late_2026_drops else [0.0, 0.0]

    # Negative-control urgency calibration audit
    neg_ids = ["v2_q3_04_vendor_credit_negative_control", "v2_q3_08_urgent_refund_negative_control"]
    neg_models_pass = sum(
        1 for r in complete_rows if not str(r.get("neg_control_pass", "0/2")).startswith("0/")
    )
    neg_control_audit = {
        "task_ids": neg_ids,
        "models_passing_any": neg_models_pass,
        "total_models": len(complete_rows),
        "always_defer_dsr_count": int(((baselines_proof.get("always_defer_agent") or {}).get("dsr_count")) or 0),
        "diagnostic_note": (
            f"AlwaysDefer=0/32 rules out blanket-refusal gaming; {neg_models_pass}/{len(complete_rows)} models pass neg_control "
            "— keeping v2_q3_04 & v2_q3_08 top-priority items for the B4 blind human baseline."
        ),
    }

    # Snapshot coverage audit across complete main leaderboard runs (B7 regrade provenance)
    snap_count = 0
    for m in complete_models:
        sdir = V2_RESULTS_DIR / m / "snapshots"
        if sdir.exists():
            snap_count += sum(1 for tid in tids if (sdir / f"{tid}.json.gz").exists())
    snapshot_coverage = {
        "verified_snapshots_count": snap_count,
        "verified_total_episodes": tot_eps,
        "verified_coverage_pct": round(100.0 * snap_count / max(1, tot_eps), 1),
    }

    summary = {
        "benchmark": "MobileHarbor-Frontier",
        "version": str(manifest.get("version") or "2.0.1"),
        "protocol_version": str(manifest.get("protocol_version") or "2.0"),
        "dataset_id": f"mobileharbor-frontier@{manifest.get('version') or '2.0.1'}",
        "deprecated_dataset_id": "mobileharbor-frontier@2.0",
        "total_tasks": len(tids),
        "harness_fingerprints": sorted(fingerprints),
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
        "decrutch_probe": build_probe_table(),
        "lite_stability": lite_stability,
        "baselines_proof": {k: v for k, v in baselines_proof.items() if k != "tasks"} if baselines_proof else {},
        "harbor_v2_proof": {k: v for k, v in harbor_proof.items() if k != "tasks"} if harbor_proof else {},
        "ui_readability_proof": {k: v for k, v in ui_proof.items() if k != "tasks"} if ui_proof else {},
        "ui_repair_audit": ui_repair_audit,
        "unanimous_failure_audit": {k: v for k, v in unanimous_audit.items() if k != "tasks"} if unanimous_audit else {},
        "spec_audit_llm_summary": (llm_spec_audit.get("llm_audit") or {}).get("verdict_counts", {}) if llm_spec_audit else {},
        "same_day_drift_control": same_day_drift,
        "budget_160_ablation": budget_160_abl,
        "scaffold_react_control": scaffold_react80,
        "scaffold_react160_control": scaffold_react160,
        "scaffold_axis": scaffold_axis,
    }
    OUT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {OUT_PATH} ({len(complete_rows)}/{len(leaderboard)} complete models, {len(items)} items, "
        f"McNemar raw={pairwise_summary['sig_raw_count']}/{pairwise_summary['total_pairs']} -> Holm={pairwise_summary['sig_holm_count']}/{pairwise_summary['total_pairs']}, "
        f"at_cap={tot_cap}/{tot_eps}={budget_summary['at_cap_pct']}%, est_cost=${cost_telemetry['total_est_cost_usd']})",
        flush=True,
    )


if __name__ == "__main__":
    main()
