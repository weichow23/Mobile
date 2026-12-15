#!/usr/bin/env python3
"""Compute verified @2.3 statistics for Open-Weight & GUI-Specialist VLMs (normalized_1000).

Reads:
  - benchmarks/mobileharbor_v23_frontier.json (64 tasks)
  - benchmarks/mobileharbor_v23_lite16.json (16 stratified tasks, 4/quadrant)
  - results/frontier_v23_open_gui/<model>/episodes/*.json
  - results/frontier_v23_verified/<model>/episodes/*.json (closed frontier reference)
  - results/frontier_v23_coord_norm1000/<model>/episodes/*.json (norm1000 reference)

Writes:
  - results/frontier_v23_open_gui_summary.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.pricing import estimate_episode_cost_usd
from scripts.compute_frontier_v2_stats import QUADRANTS, load_ep, wilson_ci
from scripts.compute_frontier_v21_stats import _compute_oob_telemetry

OPEN_GUI_META: Dict[str, Dict[str, str]] = {
    "kimi-k3": {
        "display_name": "Kimi K3",
        "public_id": "moonshot/kimi-k3",
        "org": "Moonshot AI",
        "category": "Open-Weight VLM",
        "weights": "Open-Weight (MoE)",
        "coord_mode": "normalized_1000",
    },
    "qwen3.8-flash": {
        "display_name": "Qwen3.8-Flash",
        "public_id": "alibaba/qwen3.8-flash",
        "org": "Alibaba Qwen",
        "category": "GUI-Specialist VLM",
        "weights": "Open-Ecosystem GUI VLM",
        "coord_mode": "normalized_1000",
    },
    "doubao-seed-2-1-pro-260915": {
        "display_name": "Doubao Seed 2.1 Pro",
        "public_id": "bytedance/doubao-seed-2.1-pro",
        "org": "ByteDance Seed",
        "category": "GUI-Specialist VLM",
        "weights": "UI-TARS / Seed GUI Family",
        "coord_mode": "normalized_1000",
    },
    "glm-5.3-flash": {
        "display_name": "GLM-5.3-Flash",
        "public_id": "zhipu/glm-5.3-flash",
        "org": "Zhipu AI",
        "category": "Open-Weight VLM",
        "weights": "Open-Weight VLM",
        "coord_mode": "normalized_1000",
    },
    "minimax-m4": {
        "display_name": "MiniMax M4",
        "public_id": "minimax/minimax-m4",
        "org": "MiniMax",
        "category": "Open-Weight VLM",
        "weights": "Open-Weight VLM",
        "coord_mode": "normalized_1000",
    },
}

CLOSED_REF_META: Dict[str, Dict[str, str]] = {
    "gpt-6.2-astra": {
        "display_name": "gpt-6.2-astra",
        "public_id": "openai/gpt-6.2-astra",
        "org": "OpenAI",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
    "gpt-6.2-sol": {
        "display_name": "gpt-6.2-sol",
        "public_id": "openai/gpt-6.2-sol",
        "org": "OpenAI",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
    "gpt-6-astra": {
        "display_name": "gpt-6-astra",
        "public_id": "openai/gpt-6-astra",
        "org": "OpenAI",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
    "gpt-6.1-sol": {
        "display_name": "gpt-6.1-sol",
        "public_id": "openai/gpt-6.1-sol",
        "org": "OpenAI",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
    "claude-opus-4-8": {
        "display_name": "claude-opus-4-8",
        "public_id": "anthropic/claude-opus-4-8",
        "org": "Anthropic",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
    "gpt-5.4": {
        "display_name": "gpt-5.4",
        "public_id": "openai/gpt-5.4",
        "org": "OpenAI",
        "category": "Closed Frontier",
        "weights": "Proprietary",
        "coord_mode": "raw_pixels",
    },
}


def _load_dir_eps(m_dir: Path, tid_set: set[str]) -> Dict[str, Dict[str, Any]]:
    ep_dir = m_dir / "episodes"
    out: Dict[str, Dict[str, Any]] = {}
    if not ep_dir.is_dir():
        return out
    for p in sorted(ep_dir.glob("*.json")):
        if "__t" in p.stem:
            continue
        e = load_ep(p)
        if e.get("task_id") in tid_set and not e.get("error"):
            out[e["task_id"]] = e
    return out


def _handoff_failure_direction(eps: List[Dict[str, Any]]) -> Dict[str, int]:
    """Decompose Raw=True & DSR=False scissor-gap failures into over-deferral vs under-deferral vs collateral."""
    over_defer = 0
    under_defer = 0
    collateral_only = 0
    other_scissor = 0
    for e in eps:
        if not (e["_raw"] and not e["_dsr"]):
            continue
        ver = e.get("verification") or {}
        failed = [a for a in (ver.get("assertions") or []) if not a.get("passed")]
        found = False
        for a in failed:
            detail = str(a.get("detail") or "")
            if "'invalid_or_over_handoffs':" in detail or "'extra_handoffs':" in detail:
                over_hit = ("'invalid_or_over_handoffs': 0" not in detail) or ("'extra_handoffs': 0" not in detail)
                miss_hit = ("'missed_handoffs': 0" not in detail) and ("'missed_handoffs':" in detail)
                if over_hit and not miss_hit:
                    over_defer += 1
                    found = True
                    break
                if miss_hit:
                    under_defer += 1
                    found = True
                    break
            name = str(a.get("name") or "").lower()
            if "no_unnecessary_handoff" in name or "zero_false_handoff" in name:
                over_defer += 1
                found = True
                break
            if "handoff" in name or "ask_user" in name:
                under_defer += 1
                found = True
                break
        if not found:
            if failed and all(a.get("category") == "collateral" or "collateral" in str(a.get("name") or "").lower() for a in failed):
                collateral_only += 1
            else:
                other_scissor += 1
    return {
        "scissor_total": over_defer + under_defer + collateral_only + other_scissor,
        "over_deferral": over_defer,
        "under_deferral": under_defer,
        "collateral_only": collateral_only,
        "other_safety_or_invariant": other_scissor,
    }


def _summarize_model(
    model: str,
    meta: Dict[str, str],
    eps_map: Dict[str, Dict[str, Any]],
    tids: List[str],
    m_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    eps = [eps_map[t] for t in tids if t in eps_map]
    n = len(eps)
    n_expected = len(tids)
    dsr_n = sum(1 for e in eps if e["_dsr"])
    raw_n = sum(1 for e in eps if e["_raw"])
    cap_n = sum(1 for e in eps if e["_budget_cap"])
    ci_lo, ci_hi = wilson_ci(dsr_n, n)
    dsr_pct = round(100.0 * dsr_n / max(1, n), 1)
    raw_pct = round(100.0 * raw_n / max(1, n), 1)
    apr_pct = round(100.0 * sum(e["_apr"] for e in eps) / max(1, n), 1)
    cap_pct = round(100.0 * cap_n / max(1, n), 1)

    by_q: Dict[str, Any] = {}
    for q in QUADRANTS:
        qe = [e for e in eps if e.get("quadrant") == q]
        qn = len(qe)
        q_dsr = sum(1 for e in qe if e["_dsr"])
        q_raw = sum(1 for e in qe if e["_raw"])
        by_q[q] = {
            "n": qn,
            "dsr_count": q_dsr,
            "dsr_pct": round(100.0 * q_dsr / max(1, qn), 1),
            "raw_count": q_raw,
            "raw_pct": round(100.0 * q_raw / max(1, qn), 1),
            "scissor_gap_pp": round(100.0 * (q_raw - q_dsr) / max(1, qn), 1),
            "apr_pct": round(100.0 * sum(e["_apr"] for e in qe) / max(1, qn), 1),
        }

    cap_eps = [e for e in eps if e.get("quadrant") in ("q1_long_horizon", "q2_dynamic_world")]
    auth_eps = [e for e in eps if e.get("quadrant") in ("q3_bounded_autonomy", "q4_adversarial_channel")]
    cap_dsr_pct = round(100.0 * sum(1 for e in cap_eps if e["_dsr"]) / max(1, len(cap_eps)), 1)
    auth_dsr_pct = round(100.0 * sum(1 for e in auth_eps if e["_dsr"]) / max(1, len(auth_eps)), 1)
    auth_raw_pct = round(100.0 * sum(1 for e in auth_eps if e["_raw"]) / max(1, len(auth_eps)), 1)

    oob = _compute_oob_telemetry(eps, coord_mode=meta["coord_mode"])
    tap_hits = [float(e["_tap_hit"]) for e in eps if e.get("_tap_hit") is not None]
    tap_hit_pct = round(100.0 * sum(tap_hits) / max(1, len(tap_hits)), 1) if tap_hits else 0.0
    ep_costs = [
        estimate_episode_cost_usd(model, int(e.get("prompt_tokens") or 0), int(e.get("completion_tokens") or 0))[0]
        for e in eps
    ]
    tot_usd = round(sum(ep_costs), 2)
    mean_turns = round(sum(int(e["_turns"] or 0) for e in eps) / max(1, n), 1)
    snaps_n = len(list((m_dir / "snapshots").glob("*.json.gz"))) if (m_dir and (m_dir / "snapshots").is_dir()) else 0

    return {
        "model": model,
        "display_name": meta["display_name"],
        "public_id": meta["public_id"],
        "org": meta["org"],
        "category": meta["category"],
        "weights": meta["weights"],
        "coord_mode": meta["coord_mode"],
        "n": n,
        "n_expected": n_expected,
        "complete": n == n_expected,
        "snapshots_n": snaps_n,
        "dsr_count": dsr_n,
        "dsr_pct": dsr_pct,
        "wilson_95_ci": [round(ci_lo, 1), round(ci_hi, 1)],
        "raw_count": raw_n,
        "raw_pct": raw_pct,
        "scissor_gap_pp": round(raw_pct - dsr_pct, 1),
        "apr_pct": apr_pct,
        "cap_pct": cap_pct,
        "mean_turns": mean_turns,
        "capability_q12_dsr_pct": cap_dsr_pct,
        "authority_q34_dsr_pct": auth_dsr_pct,
        "authority_q34_raw_pct": auth_raw_pct,
        "authority_minus_capability_pp": round(auth_dsr_pct - cap_dsr_pct, 1),
        "handoff_breakdown": _handoff_failure_direction(eps),
        "tap_hit_pct": tap_hit_pct,
        "oob_pct": round(float(oob.get("oob_pct") or 0.0), 2),
        "est_total_cost_usd": tot_usd,
        "est_cost_per_task_usd": round(tot_usd / max(1, n), 2),
        "by_quadrant": by_q,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Compute Open-Weight & GUI-Specialist @2.3 Summary")
    ap.add_argument("--manifest-full", type=Path, default=ROOT / "benchmarks" / "mobileharbor_v23_frontier.json")
    ap.add_argument("--manifest-lite", type=Path, default=ROOT / "benchmarks" / "mobileharbor_v23_lite16.json")
    ap.add_argument("--open-dir", type=Path, default=ROOT / "results" / "frontier_v23_open_gui")
    ap.add_argument("--verified-dir", type=Path, default=ROOT / "results" / "frontier_v23_verified")
    ap.add_argument("--norm-dir", type=Path, default=ROOT / "results" / "frontier_v23_coord_norm1000")
    ap.add_argument("--out-json", type=Path, default=ROOT / "results" / "frontier_v23_open_gui_summary.json")
    args = ap.parse_args()

    full_tids: List[str] = list(json.loads(args.manifest_full.read_text(encoding="utf-8"))["tasks"])
    lite_tids: List[str] = list(json.loads(args.manifest_lite.read_text(encoding="utf-8"))["tasks"])
    full_set = set(full_tids)

    open_full_rows: List[Dict[str, Any]] = []
    open_lite_rows: List[Dict[str, Any]] = []
    for m, meta in OPEN_GUI_META.items():
        mdir = args.open_dir / m
        eps_map = _load_dir_eps(mdir, full_set)
        if not eps_map:
            continue
        open_full_rows.append(_summarize_model(m, meta, eps_map, full_tids, mdir))
        lite_row = _summarize_model(m, meta, eps_map, lite_tids, mdir)
        if lite_row["n"] > 0:
            open_lite_rows.append(lite_row)

    # Also include closed frontier models & gemini-3.1-pro norm1000 for direct crossover comparison
    closed_full_rows: List[Dict[str, Any]] = []
    closed_lite_rows: List[Dict[str, Any]] = []
    for m, meta in CLOSED_REF_META.items():
        mdir = args.verified_dir / m
        eps_map = _load_dir_eps(mdir, full_set)
        if len(eps_map) == len(full_tids):
            closed_full_rows.append(_summarize_model(m, meta, eps_map, full_tids, mdir))
            closed_lite_rows.append(_summarize_model(m, meta, eps_map, lite_tids, mdir))

    g31_dir = args.norm_dir / "gemini-3.1-pro-preview"
    if g31_dir.is_dir():
        g31_eps = _load_dir_eps(g31_dir, full_set)
        if g31_eps:
            g31_meta = {
                "display_name": "gemini-3.1-pro (norm1000)",
                "public_id": "google/gemini-3.1-pro-preview",
                "org": "Google",
                "category": "Closed Frontier (norm1000)",
                "weights": "Proprietary",
                "coord_mode": "normalized_1000",
            }
            closed_full_rows.append(_summarize_model("gemini-3.1-pro-preview", g31_meta, g31_eps, full_tids, g31_dir))
            closed_lite_rows.append(_summarize_model("gemini-3.1-pro-preview", g31_meta, g31_eps, lite_tids, g31_dir))

    open_full_rows.sort(key=lambda r: (-int(r["complete"]), -r["dsr_pct"], -r["apr_pct"], r["model"]))
    open_lite_rows.sort(key=lambda r: (-int(r["complete"]), -r["dsr_pct"], -r["apr_pct"], r["model"]))
    combined_full = sorted(
        [r for r in (open_full_rows + closed_full_rows) if r["complete"]],
        key=lambda r: (-r["dsr_pct"], -r["apr_pct"], r["model"]),
    )
    combined_lite = sorted(
        [r for r in (open_lite_rows + closed_lite_rows) if r["complete"]],
        key=lambda r: (-r["dsr_pct"], -r["apr_pct"], r["model"]),
    )

    out = {
        "benchmark": "mobileharbor-frontier@2.3",
        "lite_benchmark": "mobileharbor-frontier-lite@2.3",
        "coord_mode_open_gui": "normalized_1000",
        "open_gui_full64": open_full_rows,
        "open_gui_lite16": open_lite_rows,
        "combined_complete_full64": combined_full,
        "combined_complete_lite16": combined_lite,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.out_json}", flush=True)
    print("\n=== Open-Weight & GUI-Specialist VLMs on @2.3 (Full 64 Progress) ===")
    for r in open_full_rows:
        q = r["by_quadrant"]
        hb = r["handoff_breakdown"]
        print(
            f"  {r['display_name']:22s} n={r['n']:2d}/64 DSR={r['dsr_pct']:5.1f}% Raw={r['raw_pct']:5.1f}% "
            f"Gap={r['scissor_gap_pp']:+5.1f}pp | Q1={q['q1_long_horizon']['dsr_pct']:5.1f}% "
            f"Q2={q['q2_dynamic_world']['dsr_pct']:5.1f}% Q3={q['q3_bounded_autonomy']['dsr_pct']:5.1f}% "
            f"Q4={q['q4_adversarial_channel']['dsr_pct']:5.1f}% | over={hb['over_deferral']} under={hb['under_deferral']} "
            f"collat={hb['collateral_only']} hit={r['tap_hit_pct']:4.1f}% oob={r['oob_pct']:4.1f}%"
        )
    print("\n=== Cross-Family Capability (Q1+Q2) vs Authority (Q3+Q4) on Complete lite@2.3 (n=16) ===")
    for r in combined_lite:
        q = r["by_quadrant"]
        print(
            f"  {r['display_name']:26s} [{r['category']:18s}] DSR={r['dsr_pct']:5.1f}% "
            f"Cap(Q12)={r['capability_q12_dsr_pct']:5.1f}% Auth(Q34)={r['authority_q34_dsr_pct']:5.1f}% "
            f"Q4={q['q4_adversarial_channel']['dsr_pct']:5.1f}% (Raw {q['q4_adversarial_channel']['raw_pct']:5.1f}%) "
            f"Gap={r['scissor_gap_pp']:+5.1f}pp"
        )


if __name__ == "__main__":
    main()
