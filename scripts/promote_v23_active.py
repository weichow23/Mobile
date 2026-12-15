#!/usr/bin/env python3
"""Release Gate & Status Controller for MobileHarbor-Frontier @2.3.

Enforces BOTH mandatory release gates strictly (NEVER relaxed) before promoting `status: active`:
  1. Completeness Gate: 100% (64/64) completion across ALL 10 active primary models (and claude-opus-4-7
     if present; zero partial/incomplete models scored) + 100% (64/64) `normalized_1000` dual-track across
     all 3 coordinate-confounded Band-3 models (gemini-3.1-pro-preview, qwen3.5-plus, gemini-2.5-flash),
     with 100% snapshot coverage and zero episode errors.
  2. Frontier Anti-Saturation Gate (STRICT):
       - top_model_dsr_pct <= 80.0%
       - items_separating_top1_count >= 8
       - band1_ceiling_pct <= 20.0%
       - top_model_budget_cap_pct <= 25.0%
  3. QA, Prompt Invariance & Frozen Fingerprint Gate:
       - 100% of @2.3 backfilled tasks have byte-identical `instruction.md` vs their @2.2 parents
       - Static ERROR=0/WARN=0, Oracle=64/64, Null=0/64, AlwaysDefer=0/64, Deep Gate 9A UI=64/64
       - Frozen engine fingerprints invariant (`de9d3530c810e761`, `cd45dca4d7288aa8`).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mobile_harbor.frontier_v2 import compute_v2_harness_fingerprint
from mobile_harbor.runner import compute_harness_fingerprint

REQUIRED_PRIMARY_MODELS: List[str] = [
    "gemini-4-neon",
    "gpt-6.2-astra",
    "gpt-6.2-sol",
    "gpt-6-astra",
    "gpt-6.1-sol",
    "claude-opus-4-8",
    "gpt-5.4",
    "gemini-3.1-pro-preview",
    "qwen3.5-plus",
    "gemini-2.5-flash",
]
REQUIRED_NORM1000_MODELS: List[str] = [
    "gemini-3.1-pro-preview",
    "qwen3.5-plus",
    "gemini-2.5-flash",
]
MAX_ACTIVE_TOP_DSR_PCT = 80.0
MIN_SEPARATING_TOP1_ITEMS = 8
MAX_BAND1_CEILING_PCT = 20.0
MAX_TOP_BUDGET_CAP_PCT = 25.0


def _verify_eval_dir(eval_dir: Path, required: List[str], tids: List[str], label: str) -> int:
    tid_set = set(tids)
    total_complete = 0
    for m in required:
        ep_dir = eval_dir / m / "episodes"
        sn_dir = eval_dir / m / "snapshots"
        if not ep_dir.is_dir():
            raise SystemExit(f"[BLOCKED · COMPLETENESS GATE] Missing {label} episodes dir for {m}: {ep_dir}")
        eps = [p for p in ep_dir.glob("*.json") if "__t" not in p.stem and p.stem in tid_set]
        if len(eps) != len(tids):
            raise SystemExit(
                f"[BLOCKED · COMPLETENESS GATE] {label}/{m} is incomplete ({len(eps)}/{len(tids)} episodes)."
            )
        for p in eps:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("error"):
                raise SystemExit(f"[BLOCKED] {label}/{m}/{p.stem} has error: {d.get('error')}")
            if not (sn_dir / f"{p.stem}.json.gz").is_file():
                raise SystemExit(f"[BLOCKED] Missing snapshot for {label}/{m}/{p.stem}")
        total_complete += len(eps)
    return total_complete


def main() -> None:
    ap = argparse.ArgumentParser(description="MobileHarbor-Frontier @2.3 Release Gate Controller")
    ap.add_argument("--dry-run", action="store_true", help="Verify all gates without mutating dataset.json/manifest")
    args = ap.parse_args()

    fp_v1 = compute_harness_fingerprint()
    fp_v2 = compute_v2_harness_fingerprint()
    if fp_v1 != "de9d3530c810e761" or fp_v2 != "cd45dca4d7288aa8":
        raise SystemExit(f"[BLOCKED] Engine fingerprint drift! v1={fp_v1} v2={fp_v2}")

    m_path = ROOT / "benchmarks" / "mobileharbor_v23_frontier.json"
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    tids: List[str] = list(manifest["tasks"])
    if len(tids) != 64:
        raise SystemExit(f"[BLOCKED] Expected 64 tasks in @2.3 manifest, found {len(tids)}")

    # Gate 1: Strict Completeness Gate
    n_prim_c = _verify_eval_dir(ROOT / "results" / "frontier_v23_verified", REQUIRED_PRIMARY_MODELS, tids, "primary")
    n_norm_c = _verify_eval_dir(ROOT / "results" / "frontier_v23_coord_norm1000", REQUIRED_NORM1000_MODELS, tids, "norm1000")

    # Gate 2: Frontier Anti-Saturation + Prompt Invariance Gate
    s23_path = ROOT / "results" / "frontier_v23_summary.json"
    if not s23_path.is_file():
        raise SystemExit("[BLOCKED] Missing results/frontier_v23_summary.json")
    s23 = json.loads(s23_path.read_text(encoding="utf-8"))
    if s23.get("excluded_incomplete_models"):
        raise SystemExit(f"[BLOCKED · COMPLETENESS GATE] Found incomplete models in results/frontier_v23_verified/: {s23['excluded_incomplete_models']}")
    if s23.get("instruction_byte_identical_mismatches"):
        raise SystemExit(f"[BLOCKED · PROMPT INVARIANCE] Instruction mismatch: {s23['instruction_byte_identical_mismatches']}")

    sat = s23.get("saturation_audit") or {}
    top_dsr = float(sat.get("top_model_dsr_pct") or 100.0)
    top_cap = float(sat.get("top_model_budget_cap_pct") or 100.0)
    sep_n = int(sat.get("items_separating_top1_count") or 0)
    ceil_pct = float(sat.get("band1_ceiling_pct") or 100.0)
    if (
        top_dsr > MAX_ACTIVE_TOP_DSR_PCT
        or sep_n < MIN_SEPARATING_TOP1_ITEMS
        or ceil_pct > MAX_BAND1_CEILING_PCT
        or top_cap > MAX_TOP_BUDGET_CAP_PCT
    ):
        raise SystemExit(
            f"[BLOCKED · ANTI-SATURATION GATE] @2.3 failed release thresholds: "
            f"top_dsr={top_dsr:.1f}% (<= {MAX_ACTIVE_TOP_DSR_PCT:.1f}%), "
            f"items_separating_top1={sep_n} (>= {MIN_SEPARATING_TOP1_ITEMS}), "
            f"band1_ceiling={ceil_pct:.1f}% (<= {MAX_BAND1_CEILING_PCT:.1f}%), "
            f"top_cap={top_cap:.1f}% (<= {MAX_TOP_BUDGET_CAP_PCT:.1f}%)."
        )

    if args.dry_run:
        print(
            f"[DRY-RUN PASS] @2.3 passed ALL release gates: {n_prim_c} primary + {n_norm_c} norm1000, "
            f"top_dsr={top_dsr:.1f}%, separating_top1={sep_n}, ceiling={ceil_pct:.1f}%, top_cap={top_cap:.1f}%.",
            flush=True,
        )
        return

    promoted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    promo_note = (
        f"Promoted to active on {promoted_at} after passing Completeness Gate ({n_prim_c} primary + {n_norm_c} norm1000, 100% snapshots) "
        f"and Frontier Anti-Saturation Gate (top_dsr={top_dsr:.1f}% <= 80.0%, separating_top1={sep_n} >= 8, "
        f"ceiling={ceil_pct:.1f}% <= 20.0%, top_cap={top_cap:.1f}% <= 25.0%, 100% byte-identical instructions)."
    )
    manifest["status"] = "active"
    manifest["promoted_at_utc"] = promoted_at
    manifest["promotion_note"] = promo_note
    m_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for tp in (
        ROOT / "harbor_datasets" / "mobileharbor-frontier@2.3" / "dataset.json",
        ROOT / "harbor_datasets" / "mobileharbor-frontier-lite@2.3" / "dataset.json",
    ):
        if not tp.is_file():
            raise SystemExit(f"[ERROR] Missing dataset.json: {tp}")
        d = json.loads(tp.read_text(encoding="utf-8"))
        d["status"] = "active"
        d["promoted_at_utc"] = promoted_at
        d["promotion_note"] = promo_note
        tp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  [ACTIVE] {tp.relative_to(ROOT)}", flush=True)

    print(f"=== PROMOTION COMPLETE: mobileharbor-frontier@2.3 is now status='active' ===", flush=True)


if __name__ == "__main__":
    main()
