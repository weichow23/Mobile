#!/usr/bin/env python3
"""Computes TB4-grade verified statistics for MobileHarbor-Frontier @2.3.

Reads:
  - `benchmarks/mobileharbor_v23_frontier.json` (64 tasks: unchanged @2.2 tasks +
    6 static-M6 Q1 replacements + environment-only M2 Q2/Q3/Q4 backfills, ALL with
    100% byte-identical `instruction.md` vs their @2.2 parents)
  - `results/frontier_v23_verified/` (all complete primary models x 64 tasks, --strict-tap-xy)
  - `results/frontier_v23_coord_norm1000/` (Google/Alibaba Band-3 models x 64 tasks, normalized_1000)
  - `results/frontier_v22_verified/` (paired slot-by-slot comparison against staged @2.2)
  - `results/frontier_v21_verified/` (paired slot-by-slot comparison against immutable @2.1)
  - `results/frontier_v23_irt_elo.json` (optional: attached when fit_irt_elo.py has run on @2.3)

Writes: `results/frontier_v23_summary.json`
"""

from __future__ import annotations

import json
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

V23_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v23_frontier.json"
V22_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v22_frontier.json"
V21_MANIFEST_PATH = ROOT / "benchmarks" / "mobileharbor_v21_frontier.json"
V23_DATASET_JSON = ROOT / "harbor_datasets" / "mobileharbor-frontier@2.3" / "dataset.json"
V23_RESULTS_DIR = ROOT / "results" / "frontier_v23_verified"
V23_NORM_DIR = ROOT / "results" / "frontier_v23_coord_norm1000"
V22_RESULTS_DIR = ROOT / "results" / "frontier_v22_verified"
V21_RESULTS_DIR = ROOT / "results" / "frontier_v21_verified"
V23_IRT_PATH = ROOT / "results" / "frontier_v23_irt_elo.json"
V23_STATIC_PATH = ROOT / "results" / "v23_full64_static_audit.json"
V23_BASELINES_PATH = ROOT / "results" / "v23_full64_baselines_proof.json"
V23_UI_PATH = ROOT / "results" / "v23_full64_ui_proof.json"
OUT_PATH = ROOT / "results" / "frontier_v23_summary.json"

MAX_ACTIVE_TOP_DSR_PCT = 80.0
MIN_SEPARATING_TOP1_ITEMS = 8
MAX_BAND1_CEILING_PCT = 20.0
MAX_TOP_BUDGET_CAP_PCT = 25.0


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
    """Canonical 64-slot key pairing v2/v21/v22/v23/v23m6 variants (incl. 10b -> 10)."""
    parts = tid.split("_")
    if len(parts) >= 3 and parts[0] in ("v2", "v21", "v22", "v23", "v23m6"):
        return f"{parts[1]}_{parts[2].rstrip('b')}"
    return tid


def main() -> None:
    v23_m = json.loads(V23_MANIFEST_PATH.read_text(encoding="utf-8"))
    v22_m = json.loads(V22_MANIFEST_PATH.read_text(encoding="utf-8"))
    v21_m = json.loads(V21_MANIFEST_PATH.read_text(encoding="utf-8"))
    tids: List[str] = list(v23_m["tasks"])
    tid_set = set(tids)
    v22_tids: List[str] = list(v22_m["tasks"])
    v21_tids: List[str] = list(v21_m["tasks"])
    v22_by_slot = {_slot_key(t): t for t in v22_tids}
    v21_by_slot = {_slot_key(t): t for t in v21_tids}

    # Exact 64-slot mapping: (t23, t22, t21, is_v23_backfill)
    slot_pairs: List[Tuple[str, str, str, bool]] = []
    for t23 in tids:
        sk = _slot_key(t23)
        t22 = v22_by_slot.get(sk, t23)
        t21 = v21_by_slot.get(sk, t23)
        slot_pairs.append((t23, t22, t21, t23 != t22))

    n_backfilled = sum(1 for _, _, _, mod in slot_pairs if mod)
    n_unchanged_v22 = len(slot_pairs) - n_backfilled
    n_m6_q1 = sum(1 for t in tids if t.startswith("v23m6_"))
    n_m2_backfill = sum(1 for t in tids if t.startswith("v23_"))

    pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=tids)}
    v22_pkgs = {p.meta.task_id: p for p in discover_tasks(ROOT / "tasks", task_ids=v22_tids)}

    # Verify byte-identical instruction.md across ALL v23/v23m6 backfilled tasks vs @2.2 parents
    byte_identical_ok = 0
    byte_identical_mismatch: List[str] = []
    for t23, t22, _, is_mod in slot_pairs:
        if not is_mod:
            continue
        p23 = pkgs.get(t23)
        p22 = v22_pkgs.get(t22)
        if p23 and p22 and (p23.task_dir / "instruction.md").read_bytes() == (p22.task_dir / "instruction.md").read_bytes():
            byte_identical_ok += 1
        else:
            byte_identical_mismatch.append(t23)

    baselines = json.loads(V23_BASELINES_PATH.read_text(encoding="utf-8")) if V23_BASELINES_PATH.is_file() else {}
    oracle_turns_map = {
        r["task_id"]: int(r.get("turns") or 20)
        for r in ((baselines.get("oracle") or {}).get("tasks") or [])
    }

    model_eps = _load_model_dir(V23_RESULTS_DIR, tid_set)
    norm_eps = _load_model_dir(V23_NORM_DIR, tid_set)
    v22_eps = _load_model_dir(V22_RESULTS_DIR, set(v22_tids))
    v21_eps = _load_model_dir(V21_RESULTS_DIR, set(v21_tids))

    author_lab_counts: Counter[str] = Counter()
    for tid in tids:
        pkg = pkgs.get(tid)
        tags = list(pkg.meta.tags) if pkg else []
        author_lab_counts[_author_lab_from_tags(tags)] += 1

    all_rows: List[Dict[str, Any]] = []
    fingerprints = set()
    total_snaps = 0
    total_eps = 0

    for m, eps_map in model_eps.items():
        eps = [eps_map[t] for t in tids if t in eps_map]
        n = len(eps)
        total_eps += n
        snaps_dir = V23_RESULTS_DIR / m / "snapshots"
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

        p_tok = sum(int(e.get("prompt_tokens") or 0) for e in eps)
        c_tok = sum(int(e.get("completion_tokens") or 0) for e in eps)
        r_tok = sum(int(e.get("reasoning_tokens") or 0) for e in eps)
        wall_h = round(sum(float(e.get("wall_time_ms") or 0.0) for e in eps) / 3600000.0, 2)
        ep_costs = [estimate_episode_cost_usd(m, int(e.get("prompt_tokens") or 0), int(e.get("completion_tokens") or 0))[0] for e in eps]
        tot_usd = round(sum(ep_costs), 2)
        per_task_usd = round(tot_usd / max(1, n), 2)
        mean_rew = sum(float((e.get("verification") or {}).get("reward") or e["_apr"]) for e in eps) / max(1, n)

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

        # Paired @2.2 -> @2.3 comparison (all 64, backfilled subset, unchanged subset)
        v22_m_eps = v22_eps.get(m, {})
        v21_m_eps = v21_eps.get(m, {})
        p64_a = p64_b = p64_v22_ok = p64_v23_ok = p64_n = 0
        pb_a = pb_b = pb_v22_ok = pb_v23_ok = pb_n = 0
        pu_a = pu_b = pu_v22_ok = pu_v23_ok = pu_n = 0
        v21_ok = v21_n = 0
        for t23, t22, t21, is_mod in slot_pairs:
            if t23 in eps_map and t21 in v21_m_eps:
                v21_n += 1
                v21_ok += int(bool(v21_m_eps[t21]["_dsr"]))
            if t23 in eps_map and t22 in v22_m_eps:
                ok23 = bool(eps_map[t23]["_dsr"])
                ok22 = bool(v22_m_eps[t22]["_dsr"])
                p64_n += 1
                p64_v22_ok += int(ok22)
                p64_v23_ok += int(ok23)
                if ok23 and not ok22:
                    p64_a += 1
                elif ok22 and not ok23:
                    p64_b += 1
                if is_mod:
                    pb_n += 1
                    pb_v22_ok += int(ok22)
                    pb_v23_ok += int(ok23)
                    if ok23 and not ok22:
                        pb_a += 1
                    elif ok22 and not ok23:
                        pb_b += 1
                else:
                    pu_n += 1
                    pu_v22_ok += int(ok22)
                    pu_v23_ok += int(ok23)
                    if ok23 and not ok22:
                        pu_a += 1
                    elif ok22 and not ok23:
                        pu_b += 1

        v22_dsr_pct = round(100.0 * p64_v22_ok / max(1, p64_n), 1) if p64_n == len(tids) else None
        v21_dsr_pct = round(100.0 * v21_ok / max(1, v21_n), 1) if v21_n == len(tids) else None

        all_rows.append(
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
                "total_prompt_tokens": p_tok,
                "total_completion_tokens": c_tok,
                "total_reasoning_tokens": r_tok,
                "total_wall_hours": wall_h,
                "est_cost_usd_total": tot_usd,
                "est_cost_usd_per_task": per_task_usd,
                "cost_source": "estimated_public_list_price",
                "by_quadrant": by_q,
                "v21_dsr_pct": v21_dsr_pct,
                "v22_dsr_pct": v22_dsr_pct,
                "delta_v22_to_v23_pp": round(dsr_pct - v22_dsr_pct, 1) if v22_dsr_pct is not None else None,
                "delta_v21_to_v23_pp": round(dsr_pct - v21_dsr_pct, 1) if v21_dsr_pct is not None else None,
                "paired_v22_all64": {
                    "n": p64_n,
                    "v22_pass": p64_v22_ok,
                    "v23_pass": p64_v23_ok,
                    "v23_only": p64_a,
                    "v22_only": p64_b,
                    "mcnemar_p": exact_mcnemar_p(p64_a, p64_b),
                },
                "paired_v22_backfilled": {
                    "n": pb_n,
                    "v22_pass": pb_v22_ok,
                    "v23_pass": pb_v23_ok,
                    "v22_dsr_pct": round(100.0 * pb_v22_ok / max(1, pb_n), 1),
                    "v23_dsr_pct": round(100.0 * pb_v23_ok / max(1, pb_n), 1),
                    "delta_pp": round(100.0 * (pb_v23_ok - pb_v22_ok) / max(1, pb_n), 1),
                    "v23_only": pb_a,
                    "v22_only": pb_b,
                    "mcnemar_p": exact_mcnemar_p(pb_a, pb_b),
                },
                "paired_v22_unchanged": {
                    "n": pu_n,
                    "v22_pass": pu_v22_ok,
                    "v23_pass": pu_v23_ok,
                    "v22_dsr_pct": round(100.0 * pu_v22_ok / max(1, pu_n), 1),
                    "v23_dsr_pct": round(100.0 * pu_v23_ok / max(1, pu_n), 1),
                    "delta_pp": round(100.0 * (pu_v23_ok - pu_v22_ok) / max(1, pu_n), 1),
                    "v23_only": pu_a,
                    "v22_only": pu_b,
                    "mcnemar_p": exact_mcnemar_p(pu_a, pu_b),
                },
            }
        )

    all_rows.sort(key=lambda r: (not r["complete"], -r["dsr_pct"], -r["mean_reward_pct"], r["model"]))
    leaderboard = [r for r in all_rows if r["complete"]]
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
            "exclusion_reason": "Completeness Release Gate: incomplete run excluded from scored leaderboard.",
        }
        for r in all_rows
        if not r["complete"]
    ]
    complete_models = [r["model"] for r in leaderboard]

    # Explicit disclosure for claude-opus-4-7 if absent due to AI Hub upstream Anthropic suspension / code 1011
    upstream_outage_disclosures: List[Dict[str, Any]] = []
    if "claude-opus-4-7" not in complete_models:
        partial_dir = ROOT / "results" / "frontier_v23_partial_outage" / "claude-opus-4-7" / "episodes"
        partial_n = len(list(partial_dir.glob("*.json"))) if partial_dir.is_dir() else 0
        upstream_outage_disclosures.append(
            {
                "track": "primary_raw_pixels",
                "model": "claude-opus-4-7",
                "completed_n": 0,
                "archived_partial_n": partial_n,
                "archived_partial_dir": "results/frontier_v23_partial_outage/claude-opus-4-7/" if partial_n > 0 else "",
                "target_n": len(tids),
                "excluded_from_leaderboard": True,
                "status": "absent_upstream_outage",
                "reason": (
                    f"Explicitly absent on @2.3 due to external Anthropic/AI Hub upstream outage after {partial_n}/64 episodes "
                    "(HTTP 400 code 3002: organization temporarily suspended until 2026-12-13T08:19:16Z, followed by HTTP 500 "
                    "PlatformNoAvailableAccount code 1011). Partial episodes were archived out of the scored directory; per "
                    "Completeness Release Gate, zero partial scores are included on the leaderboard or mixed with @2.1/@2.2."
                ),
                "sample_trace_ids": [
                    "HtPPXw4X8YxJmjsvy37BNi",
                    "hkcNUkXeKMQAChjDCHdwri",
                    "X9MyogsvoruFzEJxLAeA5d",
                ],
            }
        )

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

    # Pooled @2.2 -> @2.3 transfer across complete valid models
    valid_models = [r["model"] for r in leaderboard if r["complete"] and r["measurement_status"] == "valid"]
    pb_a_tot = sum(r["paired_v22_backfilled"]["v23_only"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pb_b_tot = sum(r["paired_v22_backfilled"]["v22_only"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pb_v22_tot = sum(r["paired_v22_backfilled"]["v22_pass"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pb_v23_tot = sum(r["paired_v22_backfilled"]["v23_pass"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pb_n_tot = sum(r["paired_v22_backfilled"]["n"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)

    pu_a_tot = sum(r["paired_v22_unchanged"]["v23_only"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pu_b_tot = sum(r["paired_v22_unchanged"]["v22_only"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pu_v22_tot = sum(r["paired_v22_unchanged"]["v22_pass"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pu_v23_tot = sum(r["paired_v22_unchanged"]["v23_pass"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)
    pu_n_tot = sum(r["paired_v22_unchanged"]["n"] for r in leaderboard if r["model"] in valid_models and r["v22_dsr_pct"] is not None)

    # Full-64 Dual-Track normalized_1000 comparison (Google & Alibaba)
    dual_track_norm1000: Dict[str, Any] = {}
    norm_snaps_total = 0
    norm_eps_total = 0
    for m, n_map in norm_eps.items():
        ne = [n_map[t] for t in tids if t in n_map]
        nn = len(ne)
        norm_eps_total += nn
        nsd = V23_NORM_DIR / m / "snapshots"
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

    # Per-item matrix & psychometric saturation audit
    items_out: List[Dict[str, Any]] = []
    floor_all_fail = 0
    ceiling_all_valid = 0
    for t23, t22, _, is_mod in slot_pairs:
        pkg = pkgs.get(t23)
        tags = list(pkg.meta.tags) if pkg else []
        per_m = {m: bool(model_eps[m][t23]["_dsr"]) for m in complete_models if t23 in model_eps[m]}
        pass_all = sum(1 for v in per_m.values() if v)
        pass_val = sum(1 for m in valid_models if per_m.get(m))
        if pass_all == 0:
            floor_all_fail += 1
        if valid_models and pass_val == len(valid_models):
            ceiling_all_valid += 1
        mech = "static_m6" if t23.startswith("v23m6_") else ("m2_silent_invalidation" if t23.startswith("v23_") else "unchanged_v22")
        items_out.append(
            {
                "task_id": t23,
                "parent_v22_task_id": t22,
                "quadrant": pkg.meta.quadrant.value if pkg else "",
                "author_lab": _author_lab_from_tags(tags),
                "author_model": _author_model_from_tags(tags),
                "is_v23_backfill": is_mod,
                "backfill_mechanism": mech,
                "pass_count": pass_all,
                "pass_count_valid": pass_val,
                "per_model": per_m,
            }
        )

    irt_data = json.loads(V23_IRT_PATH.read_text(encoding="utf-8")) if V23_IRT_PATH.is_file() else {}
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

    ds_meta = json.loads(V23_DATASET_JSON.read_text(encoding="utf-8")) if V23_DATASET_JSON.is_file() else {}

    both_v22 = [r for r in leaderboard if r["complete"] and r["v22_dsr_pct"] is not None]
    both_v21 = [r for r in leaderboard if r["complete"] and r["v21_dsr_pct"] is not None]
    v22_vs_v23_rho = _spearman_rank_corr([float(r["v22_dsr_pct"]) for r in both_v22], [float(r["dsr_pct"]) for r in both_v22])
    v21_vs_v23_rho = _spearman_rank_corr([float(r["v21_dsr_pct"]) for r in both_v21], [float(r["dsr_pct"]) for r in both_v21])

    # Band-1 Frontier Cohort matches assign_tier() Tier-1 (>=30.0%) and @2.2's exact 6-model frontier cohort
    # (gemini-4-neon, gpt-6.2-astra, gpt-6.2-sol, gpt-6-astra, gpt-6.1-sol, claude-opus-4-8).
    # We also report the narrower >=35.0% sub-cohort ceiling transparently alongside it.
    band1_complete = [r["model"] for r in leaderboard if r["dsr_pct"] >= 30.0]
    ge35_complete = [r["model"] for r in leaderboard if r["dsr_pct"] >= 35.0]
    top1_model = leaderboard[0]["model"] if leaderboard else ""
    top1_dsr_pct = float(leaderboard[0]["dsr_pct"]) if leaderboard else 0.0
    top1_cap_pct = float(leaderboard[0]["budget_exhausted_pct"]) if leaderboard else 0.0
    band1_ceiling_tids = [
        it["task_id"]
        for it in items_out
        if band1_complete and all(it["per_model"].get(m) is True for m in band1_complete)
    ]
    ge35_ceiling_tids = [
        it["task_id"]
        for it in items_out
        if ge35_complete and all(it["per_model"].get(m) is True for m in ge35_complete)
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
        and any(it["per_model"].get(m) is True for m in complete_models if m != top1_model)
    ]
    band1_ceiling_pct = round(100.0 * len(band1_ceiling_tids) / max(1, len(tids)), 1)
    completeness_gate_ok = (len(excluded_incomplete_models) == 0) and (len(complete_models) >= 10)
    anti_saturation_gate_ok = (
        (top1_dsr_pct <= MAX_ACTIVE_TOP_DSR_PCT)
        and (len(items_separating_top1) >= MIN_SEPARATING_TOP1_ITEMS)
        and (band1_ceiling_pct <= MAX_BAND1_CEILING_PCT)
        and (top1_cap_pct <= MAX_TOP_BUDGET_CAP_PCT)
    )

    out = {
        "benchmark": "MobileHarbor-Frontier",
        "version": "2.3",
        "dataset_id": ds_meta.get("dataset_id", "mobileharbor-frontier@2.3"),
        "dataset_status": ds_meta.get("status", "staged"),
        "supersedes": "mobileharbor-frontier@2.2 (staged) & mobileharbor-frontier@2.1",
        "total_tasks": len(tids),
        "n_backfilled_tasks": n_backfilled,
        "n_static_m6_q1_tasks": n_m6_q1,
        "n_m2_backfill_tasks": n_m2_backfill,
        "n_unchanged_v22_tasks": n_unchanged_v22,
        "instruction_byte_identical_verified": f"{byte_identical_ok}/{n_backfilled}",
        "instruction_byte_identical_mismatches": byte_identical_mismatch,
        "harness_fingerprints": sorted(fingerprints),
        "author_lab_counts": dict(author_lab_counts),
        "complete_models_count": len(complete_models),
        "excluded_incomplete_models": excluded_incomplete_models,
        "upstream_outage_disclosures": upstream_outage_disclosures,
        "saturation_audit": {
            "top_model": top1_model,
            "top_model_dsr_pct": top1_dsr_pct,
            "top_model_budget_cap_pct": top1_cap_pct,
            "band1_complete_models": band1_complete,
            "band1_ceiling_count": len(band1_ceiling_tids),
            "band1_ceiling_pct": band1_ceiling_pct,
            "band1_ceiling_task_ids": band1_ceiling_tids,
            "ge35_complete_models": ge35_complete,
            "ge35_ceiling_count": len(ge35_ceiling_tids),
            "ge35_ceiling_pct": round(100.0 * len(ge35_ceiling_tids) / max(1, len(tids)), 1),
            "top1_failed_count": len(top1_failed_tids),
            "items_separating_top1_count": len(items_separating_top1),
            "items_separating_top1_ids": items_separating_top1,
            "floor_all_fail_count": floor_all_fail,
            "discriminating_items_count": len(tids) - floor_all_fail - len(band1_ceiling_tids),
        },
        "release_eligibility": {
            "completeness_gate_passed": completeness_gate_ok,
            "anti_saturation_gate_passed": anti_saturation_gate_ok,
            "eligible_for_active_release": completeness_gate_ok and anti_saturation_gate_ok and (len(byte_identical_mismatch) == 0),
            "gate_thresholds": {
                "require_100pct_complete_leaderboard": True,
                "max_top_dsr_pct": MAX_ACTIVE_TOP_DSR_PCT,
                "min_items_separating_top1": MIN_SEPARATING_TOP1_ITEMS,
                "max_band1_ceiling_pct": MAX_BAND1_CEILING_PCT,
                "max_top_budget_cap_pct": MAX_TOP_BUDGET_CAP_PCT,
            },
            "verdict_note": (
                f"ELIGIBLE FOR ACTIVE FRONTIER RELEASE: top model {top1_model} = {top1_dsr_pct:.1f}% DSR (<=80.0%), "
                f"items_separating_top1 = {len(items_separating_top1)} (>=8), "
                f"Band-1 ceiling = {len(band1_ceiling_tids)}/64 ({band1_ceiling_pct:.1f}% <= 20.0%), "
                f"top BUDGET_CAP = {top1_cap_pct:.1f}% (<=25.0%), "
                f"{len(complete_models)} complete primary models (0 incomplete scored)."
                if (completeness_gate_ok and anti_saturation_gate_ok and len(byte_identical_mismatch) == 0)
                else (
                    f"BLOCKED FOR ACTIVE RELEASE: top={top1_model} {top1_dsr_pct:.1f}% (<=80%), "
                    f"separating={len(items_separating_top1)} (>=8), ceiling={len(band1_ceiling_tids)}/64 ({band1_ceiling_pct:.1f}% <=20%), "
                    f"top_cap={top1_cap_pct:.1f}% (<=25%), complete_models={len(complete_models)}, incomplete={len(excluded_incomplete_models)}."
                )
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
            "total_est_cost_usd": round(sum(r["est_cost_usd_total"] for r in all_rows), 2),
            "complete_models_est_cost_usd": round(sum(r["est_cost_usd_total"] for r in leaderboard), 2),
            "total_wall_hours": round(sum(r["total_wall_hours"] for r in all_rows), 2),
            "total_prompt_tokens": sum(r["total_prompt_tokens"] for r in all_rows),
            "total_completion_tokens": sum(r["total_completion_tokens"] for r in all_rows),
            "cost_source": "estimated_public_list_price",
        },
        "psychometrics": {
            "floor_all_fail_count": floor_all_fail,
            "ceiling_all_valid_count": ceiling_all_valid,
            "band1_ceiling_count": len(band1_ceiling_tids),
            "items_separating_top1_count": len(items_separating_top1),
            "discriminating_items_count": len(tids) - floor_all_fail - len(band1_ceiling_tids),
        },
        "pairwise_summary": {
            "total_pairs": len(pairwise),
            "sig_raw_count": sig_raw,
            "sig_holm_count": sig_holm,
            "sig_holm_cross_lab_count": sig_holm_xl,
        },
        "v22_to_v23_paired_transfer": {
            "spearman_rho_vs_v22": v22_vs_v23_rho,
            "spearman_rho_vs_v21": v21_vs_v23_rho,
            "valid_models_pooled_backfilled": {
                "n_cells": pb_n_tot,
                "v22_pass": pb_v22_tot,
                "v23_pass": pb_v23_tot,
                "v22_dsr_pct": round(100.0 * pb_v22_tot / max(1, pb_n_tot), 1),
                "v23_dsr_pct": round(100.0 * pb_v23_tot / max(1, pb_n_tot), 1),
                "delta_pp": round(100.0 * (pb_v23_tot - pb_v22_tot) / max(1, pb_n_tot), 1),
                "v23_only": pb_a_tot,
                "v22_only": pb_b_tot,
                "mcnemar_p": exact_mcnemar_p(pb_a_tot, pb_b_tot),
            },
            "valid_models_pooled_unchanged": {
                "n_cells": pu_n_tot,
                "v22_pass": pu_v22_tot,
                "v23_pass": pu_v23_tot,
                "v22_dsr_pct": round(100.0 * pu_v22_tot / max(1, pu_n_tot), 1),
                "v23_dsr_pct": round(100.0 * pu_v23_tot / max(1, pu_n_tot), 1),
                "delta_pp": round(100.0 * (pu_v23_tot - pu_v22_tot) / max(1, pu_n_tot), 1),
                "v23_only": pu_a_tot,
                "v22_only": pu_b_tot,
                "mcnemar_p": exact_mcnemar_p(pu_a_tot, pu_b_tot),
            },
        },
        "dual_track_norm1000_full64": dual_track_norm1000,
        "qa_gates": {
            "static_audit": json.loads(V23_STATIC_PATH.read_text(encoding="utf-8")) if V23_STATIC_PATH.is_file() else {},
            "baselines_proof": baselines,
            "ui_readability_proof": json.loads(V23_UI_PATH.read_text(encoding="utf-8")) if V23_UI_PATH.is_file() else {},
        },
        "irt_elo": irt_data,
        "leaderboard": leaderboard,
        "pairwise_mcnemar": pairwise,
        "items": items_out,
    }

    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(complete_models)} complete, {total_eps} primary + {norm_eps_total} norm1000 eps, snaps={total_snaps}/{total_eps})", flush=True)
    print(f"  Gates: eligible={out['release_eligibility']['eligible_for_active_release']} | {out['release_eligibility']['verdict_note']}", flush=True)
    for r in leaderboard:
        d22 = r["delta_v22_to_v23_pp"] if r["delta_v22_to_v23_pp"] is not None else 0.0
        print(
            f"  {r['model']:24s} ({r['n']:2d}/64) | DSR={r['dsr_pct']:5.1f}% (Δv2.2={d22:+.1f}pp) "
            f"| ExclSelf={r['excl_self_dsr_pct']:5.1f}% | Cap={r['budget_exhausted_pct']:5.1f}% | ${r['est_cost_usd_per_task']:.2f}/task",
            flush=True,
        )


if __name__ == "__main__":
    main()
