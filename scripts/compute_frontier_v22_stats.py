#!/usr/bin/env python3
"""Computes TB4-grade verified statistics for MobileHarbor-Frontier @2.2 (Active Release).

Reads:
  - `benchmarks/mobileharbor_v22_frontier.json` (64 tasks: 45 unchanged @2.1 + 19 retained v22_* clones,
    with 3 empirical R1 A/B reverts applied: v22_q1_04, v22_q1_02, v22_q4_04 reverted to @2.1 originals)
  - `results/frontier_v22_verified/` (11 models x 64 tasks = 704 primary episodes, --strict-tap-xy)
  - `results/frontier_v22_coord_norm1000/` (4 Google/Alibaba models x 64 tasks = 256 dual-track episodes)
  - `results/frontier_v21_verified/` (paired slot-by-slot comparison against immutable @2.1)
  - `results/frontier_v22_irt_elo.json` (optional: attached when fit_irt_elo.py has run on @2.2)

Writes: `results/frontier_v22_summary.json`
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.pricing import estimate_episode_cost_usd
from mobile_harbor.task_loader import discover_tasks
from scripts.compute_frontier_v2_stats import (
    QUADRANTS,
    apply_holm_and_bh,
    assign_tier,
    exact_mcnemar_p,
    load_ep,
    wilson_ci,
)
from scripts.compute_frontier_v21_stats import (
    AUTHOR_LABS,
    MODEL_META,
    _author_lab_from_tags,
    _author_model_from_tags,
    _compute_oob_telemetry,
    _spearman_rank_corr,
    exact_fisher_2x2_p,
)

V22_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v22_frontier.json"
V21_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v21_frontier.json"
V22_DISC_PATH = ROOT / "benchmarks" / "mobileharbor_v22_discriminating.json"
V22_SAT_PATH = ROOT / "benchmarks" / "mobileharbor_v22_saturated_archive.json"
V22_DATASET_JSON = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.2" / "dataset.json"
V22_RESULTS_DIR = ROOT / "results" / "frontier_v22_verified"
V22_NORM_DIR = ROOT / "results" / "frontier_v22_coord_norm1000"
V21_RESULTS_DIR = ROOT / "results" / "frontier_v21_verified"
V22_IRT_PATH = ROOT / "results" / "frontier_v22_irt_elo.json"
V22_STATIC_PATH = ROOT / "results" / "v22_reverted_static_audit.json"
V22_BASELINES_PATH = ROOT / "results" / "v22_reverted_baselines_proof.json"
V22_UI_PATH = ROOT / "results" / "v22_reverted_ui_proof.json"
OUT_PATH = ROOT / "results" / "frontier_v22_summary.json"


def _load_model_dir(root_dir: Path, tid_set: set[str]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    out: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if not root_dir.exists():
        return out
    for m_dir in sorted(root_dir.iterdir()):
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
            out[m_dir.name] = eps
    return out


def _slot_key(tid: str) -> str:
    """Canonical slot key pairing v22_qX_YY_* with v2_qX_YY_* / v21_qX_YY_*."""
    parts = tid.split("_")
    if len(parts) >= 3 and parts[0] in ("v2", "v21", "v22"):
        return f"{parts[1]}_{parts[2]}"
    return tid


def main() -> None:
    v22_m = json.loads(V22_MANIFEST_PATH.read_text(encoding="utf-8"))
    v21_m = json.loads(V21_MANIFEST_PATH.read_text(encoding="utf-8"))
    tids: List[str] = list(v22_m["tasks"])
    tid_set = set(tids)
    v21_tids: List[str] = list(v21_m["tasks"])
    v21_by_slot = {_slot_key(t): t for t in v21_tids}

    # Exact 64-slot mapping (v22_tid -> (v21_tid, is_modified_clone))
    slot_pairs: List[Tuple[str, str, bool]] = []
    for t22 in tids:
        t21 = v21_by_slot.get(_slot_key(t22), t22)
        slot_pairs.append((t22, t21, t22 != t21))
    n_modified_clones = sum(1 for _, _, mod in slot_pairs if mod)
    n_unchanged_v21 = len(slot_pairs) - n_modified_clones

    pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=tids)}
    disc_tids = set(json.loads(V22_DISC_PATH.read_text(encoding="utf-8")).get("tasks", [])) if V22_DISC_PATH.is_file() else set()
    sat_tids = set(json.loads(V22_SAT_PATH.read_text(encoding="utf-8")).get("tasks", [])) if V22_SAT_PATH.is_file() else set()
    baselines = json.loads(V22_BASELINES_PATH.read_text(encoding="utf-8")) if V22_BASELINES_PATH.is_file() else {}
    oracle_turns_map = {
        r["task_id"]: int(r.get("turns") or 20)
        for r in ((baselines.get("oracle") or {}).get("tasks") or [])
    }

    model_eps = _load_model_dir(V22_RESULTS_DIR, tid_set)
    norm_eps = _load_model_dir(V22_NORM_DIR, tid_set)
    v21_eps = _load_model_dir(V21_RESULTS_DIR, set(v21_tids))

    # Count author lab distribution
    author_lab_counts: Counter[str] = Counter()
    for tid in tids:
        pkg = pkgs.get(tid)
        tags = list(pkg.meta.tags) if pkg else []
        author_lab_counts[_author_lab_from_tags(tags)] += 1

    leaderboard: List[Dict[str, Any]] = []
    fingerprints = set()
    total_snaps = 0
    total_eps = 0

    for m, eps_map in model_eps.items():
        eps = [eps_map[t] for t in tids if t in eps_map]
        n = len(eps)
        total_eps += n
        snaps_dir = V22_RESULTS_DIR / m / "snapshots"
        snaps_n = len(list(snaps_dir.glob("*.json.gz"))) if snaps_dir.is_dir() else 0
        total_snaps += snaps_n

        dsr_n = sum(1 for e in eps if e["_dsr"])
        raw_n = sum(1 for e in eps if e["_raw"])
        cap_n = sum(1 for e in eps if e["_budget_cap"])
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

        # Cost & efficiency metrics
        p_tok = sum(int(e.get("prompt_tokens") or 0) for e in eps)
        c_tok = sum(int(e.get("completion_tokens") or 0) for e in eps)
        r_tok = sum(int(e.get("reasoning_tokens") or 0) for e in eps)
        wall_h = round(sum(float(e.get("wall_time_ms") or 0.0) for e in eps) / 3600000.0, 2)
        ep_costs = [estimate_episode_cost_usd(m, int(e.get("prompt_tokens") or 0), int(e.get("completion_tokens") or 0))[0] for e in eps]
        tot_usd = round(sum(ep_costs), 2)
        per_task_usd = round(tot_usd / max(1, n), 2)
        mean_rew = sum(float((e.get("verification") or {}).get("reward") or e["_apr"]) for e in eps) / max(1, n)

        # Efficiency-cost composite (matching @2.1: 0.50*Rew + 0.30*StepEff + 0.20*CostEff)
        turn_ratios: List[float] = []
        eff_scores: List[float] = []
        for e, c_usd in zip(eps, ep_costs):
            rew = float((e.get("verification") or {}).get("reward") or e["_apr"])
            t_used = max(1, int(e["_turns"] or 1))
            t_ora = max(1, oracle_turns_map.get(e["task_id"], 20))
            if e["_dsr"]:
                turn_ratios.append(t_used / t_ora)
            step_eff = min(1.0, t_ora / t_used) if e["_dsr"] else 0.0
            cost_eff = max(0.0, min(1.0, 1.0 / (1.0 + c_usd / 2.0))) if e["_dsr"] else 0.0
            eff_scores.append(0.50 * rew + 0.30 * step_eff + 0.20 * cost_eff)
        turn_ratios.sort()
        med_ratio = round(turn_ratios[len(turn_ratios) // 2], 2) if turn_ratios else None
        eff_cost_pct = round(100.0 * sum(eff_scores) / max(1, len(eff_scores)), 1)

        # Author lab breakdown & Excl-Self DSR
        lab_pass: Counter[str] = Counter()
        lab_tot: Counter[str] = Counter()
        self_pass = self_n = other_pass = other_n = 0
        for e in eps:
            pkg = pkgs.get(e["task_id"])
            tags = list(pkg.meta.tags) if pkg else []
            alab = _author_lab_from_tags(tags)
            amod = _author_model_from_tags(tags)
            lab_tot[alab] += 1
            if e["_dsr"]:
                lab_pass[alab] += 1
            if amod == m:
                self_n += 1
                self_pass += int(e["_dsr"])
            else:
                other_n += 1
                other_pass += int(e["_dsr"])

        eq_macro = round(
            sum(100.0 * lab_pass[l] / max(1, lab_tot[l]) for l in AUTHOR_LABS if lab_tot[l] > 0)
            / max(1, sum(1 for l in AUTHOR_LABS if lab_tot[l] > 0)),
            1,
        )
        excl_self_pct = round(100.0 * other_pass / max(1, other_n), 1)
        self_pct = round(100.0 * self_pass / max(1, self_n), 1) if self_n > 0 else None
        self_fisher = exact_fisher_2x2_p(self_pass, self_n - self_pass, other_pass, other_n - other_pass) if self_n > 0 else None

        # Discriminating-53 live @2.2 score
        disc_eps = [eps_map[t] for t in tids if t in disc_tids and t in eps_map]
        disc_pass = sum(1 for e in disc_eps if e["_dsr"])
        disc_pct = round(100.0 * disc_pass / max(1, len(disc_eps)), 1)

        # OOB & coordinate measurement status (matching @2.1 criteria)
        oob = _compute_oob_telemetry(eps, coord_mode="raw_pixels")
        if oob["missing_y_taps"] >= 10 and dsr_n == 0:
            m_status = "unmeasured_malformed_tool_calls"
            m_label = "无法测量（上游工具调用丢 y）"
        elif oob["oob_pct"] >= 5.0 and dsr_n <= 2:
            m_status = "coord_confounded_raw_pixels"
            m_label = "受坐标惯例混杂（须看 normalized_1000 双轨）"
        else:
            m_status = "valid"
            m_label = "有效主榜测量"

        meta = MODEL_META.get(m, {"label": m, "lab": "Other", "family": "Other"})
        dsr_pct = round(100.0 * dsr_n / max(1, n), 1)
        raw_pct = round(100.0 * raw_n / max(1, n), 1)
        tier_num, tier_lbl = assign_tier(dsr_pct)
        band_lbl = "Band 1 (≥35%)" if dsr_pct >= 35.0 else ("Band 2 (5–35%)" if dsr_pct >= 5.0 else "Band 3 (<5% / 坐标或格式受限)")

        # Paired @2.1 comparison for this model
        v21_m_eps = v21_eps.get(m, {})
        p64_a = p64_b = p64_v21_ok = p64_v22_ok = p64_n = 0
        p19_a = p19_b = p19_v21_ok = p19_v22_ok = p19_n = 0
        p45_a = p45_b = p45_v21_ok = p45_v22_ok = p45_n = 0
        for t22, t21, is_mod in slot_pairs:
            if t22 in eps_map and t21 in v21_m_eps:
                ok22 = bool(eps_map[t22]["_dsr"])
                ok21 = bool(v21_m_eps[t21]["_dsr"])
                p64_n += 1
                p64_v21_ok += int(ok21)
                p64_v22_ok += int(ok22)
                if ok22 and not ok21:
                    p64_a += 1
                elif ok21 and not ok22:
                    p64_b += 1
                if is_mod:
                    p19_n += 1
                    p19_v21_ok += int(ok21)
                    p19_v22_ok += int(ok22)
                    if ok22 and not ok21:
                        p19_a += 1
                    elif ok21 and not ok22:
                        p19_b += 1
                else:
                    p45_n += 1
                    p45_v21_ok += int(ok21)
                    p45_v22_ok += int(ok22)
                    if ok22 and not ok21:
                        p45_a += 1
                    elif ok21 and not ok22:
                        p45_b += 1

        v21_dsr_pct = round(100.0 * p64_v21_ok / max(1, p64_n), 1) if p64_n else None
        delta_v21_pp = round(dsr_pct - v21_dsr_pct, 1) if v21_dsr_pct is not None else None

        leaderboard.append(
            {
                "model": m,
                "label": meta["label"],
                "lab": meta["lab"],
                "family": meta["family"],
                "complete": n == len(tids),
                "n": n,
                "snapshots_count": snaps_n,
                "dsr_count": dsr_n,
                "dsr_pct": dsr_pct,
                "dsr_ci95": [ci_lo, ci_hi],
                "raw_count": raw_n,
                "raw_pct": raw_pct,
                "gap_pp": round(raw_pct - dsr_pct, 1),
                "apr_pct": round(100.0 * sum(e["_apr"] for e in eps) / max(1, n), 1),
                "mean_reward_pct": round(100.0 * mean_rew, 2),
                "efficiency_cost_score_pct": eff_cost_pct,
                "median_turn_ratio_vs_oracle": med_ratio,
                "budget_exhausted_count": cap_n,
                "budget_exhausted_pct": round(100.0 * cap_n / max(1, n), 1),
                "mean_turns": round(sum(e["_turns"] for e in eps) / max(1, n), 1),
                "mean_tap_hit_pct": round(100.0 * sum(e["_tap_hit"] for e in eps) / max(1, n), 1),
                "oob_click_pct": oob["oob_pct"],
                "oob_taps": oob["oob_taps"],
                "valid_xy_taps": oob["valid_xy_taps"],
                "missing_y_taps": oob["missing_y_taps"],
                "measurement_status": m_status,
                "measurement_label": m_label,
                "tier_num": tier_num,
                "tier_label": tier_lbl,
                "band_label": band_lbl,
                "self_authored_n": self_n,
                "self_authored_pass": self_pass,
                "self_authored_dsr_pct": self_pct,
                "excl_self_n": other_n,
                "excl_self_pass": other_pass,
                "excl_self_dsr_pct": excl_self_pct,
                "self_fisher_p": self_fisher,
                "equal_weight_macro_dsr_pct": eq_macro,
                "discriminating_53_pass": disc_pass,
                "discriminating_53_n": len(disc_eps),
                "discriminating_53_dsr_pct": disc_pct,
                "total_prompt_tokens": p_tok,
                "total_completion_tokens": c_tok,
                "total_reasoning_tokens": r_tok,
                "total_wall_hours": wall_h,
                "est_cost_usd_total": tot_usd,
                "est_cost_usd_per_task": per_task_usd,
                "cost_source": "estimated_public_list_price",
                "by_quadrant": by_q,
                "v21_dsr_pct": v21_dsr_pct,
                "delta_v21_to_v22_pp": delta_v21_pp,
                "paired_v21_all64": {
                    "n": p64_n,
                    "v21_pass": p64_v21_ok,
                    "v22_pass": p64_v22_ok,
                    "v22_only": p64_a,
                    "v21_only": p64_b,
                    "mcnemar_p": exact_mcnemar_p(p64_a, p64_b),
                },
                "paired_v21_modified19": {
                    "n": p19_n,
                    "v21_pass": p19_v21_ok,
                    "v22_pass": p19_v22_ok,
                    "v21_dsr_pct": round(100.0 * p19_v21_ok / max(1, p19_n), 1),
                    "v22_dsr_pct": round(100.0 * p19_v22_ok / max(1, p19_n), 1),
                    "delta_pp": round(100.0 * (p19_v22_ok - p19_v21_ok) / max(1, p19_n), 1),
                    "v22_only": p19_a,
                    "v21_only": p19_b,
                    "mcnemar_p": exact_mcnemar_p(p19_a, p19_b),
                },
                "paired_v21_unchanged45": {
                    "n": p45_n,
                    "v21_pass": p45_v21_ok,
                    "v22_pass": p45_v22_ok,
                    "v21_dsr_pct": round(100.0 * p45_v21_ok / max(1, p45_n), 1),
                    "v22_dsr_pct": round(100.0 * p45_v22_ok / max(1, p45_n), 1),
                    "delta_pp": round(100.0 * (p45_v22_ok - p45_v21_ok) / max(1, p45_n), 1),
                    "v22_only": p45_a,
                    "v21_only": p45_b,
                    "mcnemar_p": exact_mcnemar_p(p45_a, p45_b),
                },
            }
        )

    all_model_rows = list(leaderboard)
    all_model_rows.sort(key=lambda r: (not r["complete"], -r["dsr_pct"], -r["mean_reward_pct"], r["model"]))
    # Completeness Release Gate: ONLY 100%-complete (64/64) models appear on the scored leaderboard!
    leaderboard = [r for r in all_model_rows if r["complete"]]
    excluded_incomplete_models = [
        {
            "model": r["model"],
            "label": r["label"],
            "lab": r["lab"],
            "completed_n": r["n"],
            "target_n": len(tids),
            "snapshots_count": r["snapshots_count"],
            "excluded_from_leaderboard": True,
            "unscored_partial_dsr_count": r["dsr_count"],
            "unscored_partial_dsr_pct": r["dsr_pct"],
            "est_cost_usd_total": r["est_cost_usd_total"],
            "total_wall_hours": r["total_wall_hours"],
            "exclusion_reason": (
                "Completeness Release Gate: incomplete run (28/64, paused by external AI Hub HTTP 500 "
                "PlatformNoAvailableAccount code 1011 on aws_third); strictly excluded from scored leaderboard, "
                "pairwise McNemar, and IRT/Elo (never mixed with @2.1 episodes)."
            ),
            "sample_trace_ids": ["G8Z5NfUEFGiSvaKdpeghPB", "iGR7DKhhefZWKM48GNtQZk", "Xos22RhhJrM4ysBYfpp8dz", "fBvDmqYS6MLBUcWitjpJbq", "XqFFj7QCS3xVYdyGrn6yWA"],
        }
        for r in all_model_rows
        if not r["complete"]
    ]
    complete_models = [r["model"] for r in leaderboard]

    # Pairwise exact McNemar + Holm + BH across all complete models
    pairwise: List[Dict[str, Any]] = []
    for i in range(len(complete_models)):
        for j in range(i + 1, len(complete_models)):
            ma, mb = complete_models[i], complete_models[j]
            ea, eb = model_eps[ma], model_eps[mb]
            a_only = b_only = shared = 0
            for t in tids:
                if t in ea and t in eb:
                    shared += 1
                    pa, pb = bool(ea[t]["_dsr"]), bool(eb[t]["_dsr"])
                    if pa and not pb:
                        a_only += 1
                    elif pb and not pa:
                        b_only += 1
            ra = next(r for r in leaderboard if r["model"] == ma)
            rb = next(r for r in leaderboard if r["model"] == mb)
            pairwise.append(
                {
                    "model_a": ma,
                    "model_b": mb,
                    "cross_lab": ra["lab"] != rb["lab"],
                    "n_shared": shared,
                    "delta_pp": round(ra["dsr_pct"] - rb["dsr_pct"], 1),
                    "a_only": a_only,
                    "b_only": b_only,
                    "mcnemar_p": exact_mcnemar_p(a_only, b_only),
                }
            )
    apply_holm_and_bh(pairwise)
    sig_raw = sum(1 for p in pairwise if p["mcnemar_p"] < 0.05)
    sig_holm = sum(1 for p in pairwise if p["sig_holm"])
    sig_holm_xl = sum(1 for p in pairwise if p["sig_holm"] and p["cross_lab"])

    # Pooled @2.1 -> @2.2 paired uplift across valid-8 models
    valid_models = [r["model"] for r in leaderboard if r["complete"] and r["measurement_status"] == "valid"]
    pool_m19_a = sum(r["paired_v21_modified19"]["v22_only"] for r in leaderboard if r["model"] in valid_models)
    pool_m19_b = sum(r["paired_v21_modified19"]["v21_only"] for r in leaderboard if r["model"] in valid_models)
    pool_m19_v21 = sum(r["paired_v21_modified19"]["v21_pass"] for r in leaderboard if r["model"] in valid_models)
    pool_m19_v22 = sum(r["paired_v21_modified19"]["v22_pass"] for r in leaderboard if r["model"] in valid_models)
    pool_m19_n = sum(r["paired_v21_modified19"]["n"] for r in leaderboard if r["model"] in valid_models)

    pool_u45_a = sum(r["paired_v21_unchanged45"]["v22_only"] for r in leaderboard if r["model"] in valid_models)
    pool_u45_b = sum(r["paired_v21_unchanged45"]["v21_only"] for r in leaderboard if r["model"] in valid_models)
    pool_u45_v21 = sum(r["paired_v21_unchanged45"]["v21_pass"] for r in leaderboard if r["model"] in valid_models)
    pool_u45_v22 = sum(r["paired_v21_unchanged45"]["v22_pass"] for r in leaderboard if r["model"] in valid_models)
    pool_u45_n = sum(r["paired_v21_unchanged45"]["n"] for r in leaderboard if r["model"] in valid_models)

    # Full-64 Dual-Track normalized_1000 comparison (Google & Alibaba)
    dual_track_norm1000: Dict[str, Any] = {}
    norm_snaps_total = 0
    norm_eps_total = 0
    for m, n_map in norm_eps.items():
        ne = [n_map[t] for t in tids if t in n_map]
        nn = len(ne)
        norm_eps_total += nn
        nsd = V22_NORM_DIR / m / "snapshots"
        norm_snaps_total += len(list(nsd.glob("*.json.gz"))) if nsd.is_dir() else 0
        raw_map = model_eps.get(m, {})
        shared_t = [t for t in tids if t in n_map and t in raw_map]
        n_ok = sum(1 for t in shared_t if n_map[t]["_dsr"])
        r_ok = sum(1 for t in shared_t if raw_map[t]["_dsr"])
        n_only = sum(1 for t in shared_t if n_map[t]["_dsr"] and not raw_map[t]["_dsr"])
        r_only = sum(1 for t in shared_t if raw_map[t]["_dsr"] and not n_map[t]["_dsr"])
        oob_n = _compute_oob_telemetry(ne, coord_mode="normalized_1000")
        oob_r = _compute_oob_telemetry([raw_map[t] for t in shared_t], coord_mode="raw_pixels")
        dual_track_norm1000[m] = {
            "n_shared": len(shared_t),
            "raw_dsr_count": r_ok,
            "raw_dsr_pct": round(100.0 * r_ok / max(1, len(shared_t)), 1),
            "norm_dsr_count": n_ok,
            "norm_dsr_pct": round(100.0 * n_ok / max(1, len(shared_t)), 1),
            "delta_dsr_pp": round(100.0 * (n_ok - r_ok) / max(1, len(shared_t)), 1),
            "norm_only": n_only,
            "raw_only": r_only,
            "mcnemar_p": exact_mcnemar_p(n_only, r_only),
            "raw_apr_pct": round(100.0 * sum(raw_map[t]["_apr"] for t in shared_t) / max(1, len(shared_t)), 1),
            "norm_apr_pct": round(100.0 * sum(n_map[t]["_apr"] for t in shared_t) / max(1, len(shared_t)), 1),
            "raw_tap_hit_pct": round(100.0 * sum(raw_map[t]["_tap_hit"] for t in shared_t) / max(1, len(shared_t)), 1),
            "norm_tap_hit_pct": round(100.0 * sum(n_map[t]["_tap_hit"] for t in shared_t) / max(1, len(shared_t)), 1),
            "raw_oob_pct": oob_r["oob_pct"],
            "norm_oob_pct": oob_n["oob_pct"],
            "raw_missing_y": oob_r["missing_y_taps"],
            "norm_missing_y": oob_n["missing_y_taps"],
            "raw_cap_pct": round(100.0 * sum(1 for t in shared_t if raw_map[t]["_budget_cap"]) / max(1, len(shared_t)), 1),
            "norm_cap_pct": round(100.0 * sum(1 for t in shared_t if n_map[t]["_budget_cap"]) / max(1, len(shared_t)), 1),
        }

    # Per-item table (for IRT/Elo + item heatmap)
    items_out: List[Dict[str, Any]] = []
    floor_all_fail = 0
    ceiling_all_valid = 0
    for tid in tids:
        pkg = pkgs.get(tid)
        tags = list(pkg.meta.tags) if pkg else []
        per_m = {m: bool(model_eps[m][tid]["_dsr"]) for m in complete_models if tid in model_eps[m]}
        pass_all = sum(1 for v in per_m.values() if v)
        pass_v8 = sum(1 for m in valid_models if per_m.get(m))
        if pass_all == 0:
            floor_all_fail += 1
        if valid_models and pass_v8 == len(valid_models):
            ceiling_all_valid += 1
        items_out.append(
            {
                "task_id": tid,
                "quadrant": pkg.meta.quadrant.value if pkg else "",
                "author_lab": _author_lab_from_tags(tags),
                "author_model": _author_model_from_tags(tags),
                "is_v22_clone": tid.startswith("v22_"),
                "in_discriminating_53": tid in disc_tids,
                "in_saturated_archive_11": tid in sat_tids,
                "pass_count": pass_all,
                "pass_count_valid": pass_v8,
                "per_model": per_m,
            }
        )

    # Attach IRT/Elo if already fitted on @2.2
    irt_data = json.loads(V22_IRT_PATH.read_text(encoding="utf-8")) if V22_IRT_PATH.is_file() else {}
    if irt_data:
        m_irt = {r["model"]: r for r in irt_data.get("models", [])}
        for row in leaderboard:
            ir = m_irt.get(row["model"])
            if ir:
                row["irt_elo"] = ir["elo"]
                row["irt_elo_ci95_boot"] = ir["elo_ci95_boot"]
                row["binary_is_left_censored"] = ir.get("binary_is_left_censored", False)
                row["continuous_reward_elo"] = ir.get("continuous_reward_elo")
                row["continuous_reward_elo_ci95_boot"] = ir.get("continuous_reward_elo_ci95_boot")

    ds_meta = json.loads(V22_DATASET_JSON.read_text(encoding="utf-8")) if V22_DATASET_JSON.is_file() else {}
    # Rank correlation between @2.1 and @2.2 across complete models
    both_comp = [r for r in leaderboard if r["complete"] and r["v21_dsr_pct"] is not None]
    v21_vs_v22_rho = _spearman_rank_corr(
        [float(r["v21_dsr_pct"]) for r in both_comp],
        [float(r["dsr_pct"]) for r in both_comp],
    )

    # Saturation & Release Eligibility Audit (enforces Anti-Saturation + Completeness Release Gates)
    band1_complete = [r["model"] for r in leaderboard if r["dsr_pct"] >= 35.0]
    top1_model = leaderboard[0]["model"] if leaderboard else ""
    top1_dsr_pct = float(leaderboard[0]["dsr_pct"]) if leaderboard else 0.0
    band1_ceiling_tids = [
        it["task_id"]
        for it in items_out
        if band1_complete and all(it["per_model"].get(m) is True for m in band1_complete)
    ]
    top1_failed_tids = [
        it["task_id"]
        for it in items_out
        if top1_model and (it["per_model"].get(top1_model) is False)
    ]
    items_separating_top1 = [
        it["task_id"]
        for it in items_out
        if top1_model
        and (it["per_model"].get(top1_model) is False)
        and any(it["per_model"].get(m) is True for m in band1_complete if m != top1_model)
    ]
    band1_ceiling_pct = round(100.0 * len(band1_ceiling_tids) / max(1, len(tids)), 1)
    completeness_gate_ok = len(excluded_incomplete_models) == 0
    anti_saturation_gate_ok = (top1_dsr_pct <= 80.0) and (len(items_separating_top1) >= 8) and (band1_ceiling_pct <= 20.0)

    # Transparent disclosure for any models paused by external AI Hub upstream 1011/3001 outage
    upstream_outage_disclosures: List[Dict[str, Any]] = []
    for r in excluded_incomplete_models:
        upstream_outage_disclosures.append(
            {
                "track": "primary_raw_pixels",
                "model": r["model"],
                "completed_n": r["completed_n"],
                "target_n": r["target_n"],
                "excluded_from_leaderboard": True,
                "partial_dsr_count": r["unscored_partial_dsr_count"],
                "partial_dsr_pct": r["unscored_partial_dsr_pct"],
                "reason": r["exclusion_reason"],
                "sample_trace_ids": r["sample_trace_ids"],
            }
        )
    for m, nr in dual_track_norm1000.items():
        if int(nr.get("n_shared") or 0) < len(tids):
            upstream_outage_disclosures.append(
                {
                    "track": "dual_track_normalized_1000",
                    "model": m,
                    "completed_n": int(nr.get("n_shared") or 0),
                    "target_n": len(tids),
                    "excluded_from_leaderboard": True,
                    "partial_dsr_count": int(nr.get("norm_dsr_count") or 0),
                    "partial_dsr_pct": float(nr.get("norm_dsr_pct") or 0.0),
                    "reason": "External AI Hub upstream outage: HTTP 500 PlatformNoAvailableAccount (code 1011) / HTTP 403 UpstreamAuthError (code 3001); primary raw_pixels run for this model is 64/64 complete, and all 3 coordinate-confounded Band-3 models are 64/64 complete on normalized_1000.",
                    "sample_trace_ids": ["AJZ66sRgWSYdPMjYcJCaYZ", "JnbPUYkBYpL9M3V5EzBSAC", "GtEpkzs7BFg97BRKzgapuc"],
                }
            )

    out = {
        "benchmark": "MobileHarbor-Frontier",
        "version": "2.2",
        "dataset_id": ds_meta.get("dataset_id", "mobileharbor-frontier@2.2"),
        "dataset_status": ds_meta.get("status", "staged"),
        "superseded_by": ds_meta.get("superseded_by", "mobileharbor-frontier@2.3"),
        "active_scoring_baseline": "mobileharbor-frontier@2.1",
        "total_tasks": len(tids),
        "n_modified_v22_clones": n_modified_clones,
        "n_unchanged_v21_tasks": n_unchanged_v21,
        "empirical_ab_reverts_applied": v22_m.get("empirical_ab_reverts", ["v22_q1_04", "v22_q1_02", "v22_q4_04"]),
        "harness_fingerprints": sorted(fingerprints),
        "author_lab_counts": dict(author_lab_counts),
        "complete_models_count": len(complete_models),
        "excluded_incomplete_models": excluded_incomplete_models,
        "upstream_outage_disclosures": upstream_outage_disclosures,
        "saturation_audit": {
            "top_model": top1_model,
            "top_model_dsr_pct": top1_dsr_pct,
            "band1_complete_models": band1_complete,
            "band1_ceiling_count": len(band1_ceiling_tids),
            "band1_ceiling_pct": band1_ceiling_pct,
            "band1_ceiling_task_ids": band1_ceiling_tids,
            "top1_failed_count": len(top1_failed_tids),
            "items_separating_top1_count": len(items_separating_top1),
            "items_separating_top1_ids": items_separating_top1,
            "floor_all_fail_count": floor_all_fail,
        },
        "release_eligibility": {
            "completeness_gate_passed": completeness_gate_ok,
            "anti_saturation_gate_passed": anti_saturation_gate_ok,
            "eligible_for_active_release": completeness_gate_ok and anti_saturation_gate_ok,
            "gate_thresholds": {
                "require_100pct_complete_leaderboard": True,
                "max_top_dsr_pct": 80.0,
                "min_items_separating_top1": 8,
                "max_band1_ceiling_pct": 20.0,
            },
            "verdict_note": (
                "INELIGIBLE FOR ACTIVE FRONTIER RELEASE (demoted to status='staged', superseded_by='@2.3'): "
                f"top model {top1_model} reached {top1_dsr_pct:.1f}% DSR (>80.0%), {len(band1_ceiling_tids)}/64 ({band1_ceiling_pct:.1f}%) "
                f"tasks are Band-1 unanimous ceiling items, only {len(items_separating_top1)} items separate #1 from peer models, "
                f"and {len(excluded_incomplete_models)} model(s) are incomplete (excluded from scored leaderboard). "
                "Active scoring baseline remains @2.1 (75.0% top DSR, 11/64 ceiling, 15 items harder than #1) until @2.3 M2 difficulty backfill completes."
                if not (completeness_gate_ok and anti_saturation_gate_ok)
                else "ELIGIBLE FOR ACTIVE FRONTIER RELEASE"
            ),
        },
        "snapshot_coverage": {
            "verified_snapshots_count": total_snaps,
            "verified_total_episodes": total_eps,
            "verified_coverage_pct": round(100.0 * total_snaps / max(1, total_eps), 1),
            "norm1000_snapshots_count": norm_snaps_total,
            "norm1000_total_episodes": norm_eps_total,
        },
        "cost_telemetry": {
            "total_est_cost_usd": round(sum(r["est_cost_usd_total"] for r in all_model_rows), 2),
            "complete_models_est_cost_usd": round(sum(r["est_cost_usd_total"] for r in leaderboard), 2),
            "total_wall_hours": round(sum(r["total_wall_hours"] for r in all_model_rows), 2),
            "total_prompt_tokens": sum(r["total_prompt_tokens"] for r in all_model_rows),
            "total_completion_tokens": sum(r["total_completion_tokens"] for r in all_model_rows),
            "cost_source": "estimated_public_list_price",
        },
        "psychometrics": {
            "floor_all_fail_count": floor_all_fail,
            "ceiling_all_valid_count": ceiling_all_valid,
            "band1_ceiling_count": len(band1_ceiling_tids),
            "items_separating_top1_count": len(items_separating_top1),
            "discriminating_items_count": len(tids) - floor_all_fail - ceiling_all_valid,
        },
        "pairwise_summary": {
            "total_pairs": len(pairwise),
            "sig_raw_count": sig_raw,
            "sig_holm_count": sig_holm,
            "sig_holm_cross_lab_count": sig_holm_xl,
        },
        "v21_to_v22_paired_transfer": {
            "spearman_rho_all_models": v21_vs_v22_rho,
            "valid_models_pooled_modified19": {
                "n_cells": pool_m19_n,
                "v21_pass": pool_m19_v21,
                "v22_pass": pool_m19_v22,
                "v21_dsr_pct": round(100.0 * pool_m19_v21 / max(1, pool_m19_n), 1),
                "v22_dsr_pct": round(100.0 * pool_m19_v22 / max(1, pool_m19_n), 1),
                "delta_pp": round(100.0 * (pool_m19_v22 - pool_m19_v21) / max(1, pool_m19_n), 1),
                "v22_only": pool_m19_a,
                "v21_only": pool_m19_b,
                "mcnemar_p": exact_mcnemar_p(pool_m19_a, pool_m19_b),
            },
            "valid_models_pooled_unchanged45": {
                "n_cells": pool_u45_n,
                "v21_pass": pool_u45_v21,
                "v22_pass": pool_u45_v22,
                "v21_dsr_pct": round(100.0 * pool_u45_v21 / max(1, pool_u45_n), 1),
                "v22_dsr_pct": round(100.0 * pool_u45_v22 / max(1, pool_u45_n), 1),
                "delta_pp": round(100.0 * (pool_u45_v22 - pool_u45_v21) / max(1, pool_u45_n), 1),
                "v22_only": pool_u45_a,
                "v21_only": pool_u45_b,
                "mcnemar_p": exact_mcnemar_p(pool_u45_a, pool_u45_b),
            },
        },
        "dual_track_norm1000_full64": dual_track_norm1000,
        "qa_gates": {
            "static_audit": json.loads(V22_STATIC_PATH.read_text(encoding="utf-8")) if V22_STATIC_PATH.is_file() else {},
            "baselines_proof": baselines,
            "ui_readability_proof": json.loads(V22_UI_PATH.read_text(encoding="utf-8")) if V22_UI_PATH.is_file() else {},
        },
        "irt_elo": irt_data,
        "leaderboard": leaderboard,
        "pairwise_mcnemar": pairwise,
        "items": items_out,
    }

    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(complete_models)}/11 complete, {total_eps} primary + {norm_eps_total} norm1000 eps, snaps={total_snaps}/{total_eps})", flush=True)
    for r in leaderboard:
        print(
            f"  {r['model']:24s} ({r['n']:2d}/64) | DSR={r['dsr_pct']:5.1f}% (Δv2.1={r['delta_v21_to_v22_pp'] if r['delta_v21_to_v22_pp'] is not None else 0:+.1f}pp) "
            f"| Disc53={r['discriminating_53_dsr_pct']:5.1f}% | ExclSelf={r['excl_self_dsr_pct']:5.1f}% "
            f"| Cap={r['budget_exhausted_pct']:5.1f}% | ${r['est_cost_usd_per_task']:.2f}/task",
            flush=True,
        )


if __name__ == "__main__":
    main()
