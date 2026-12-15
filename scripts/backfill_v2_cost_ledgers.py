#!/usr/bin/env python3
"""Backfill TB4-parity cost_ledger.jsonl, cost_summary.json, cost_report.md,
run_manifest.json, and results.json for all Frontier v2.0 evaluation directories
without mutating any archived episode JSON file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mobile_harbor.frontier_v2 import compute_v2_harness_fingerprint
from mobile_harbor.pricing import write_v2_run_artifacts


def backfill_root(root_dir: Path, *, max_turns: int = 80, scaffold: str = "frontier_v2_pure_gui") -> None:
    if not root_dir.exists():
        return
    fp = compute_v2_harness_fingerprint()
    agg_rows = []
    for m_dir in sorted(root_dir.iterdir()):
        if not m_dir.is_dir() or not (m_dir / "episodes").exists():
            continue
        eps = list((m_dir / "episodes").glob("*.json"))
        if not eps:
            continue
        cs = write_v2_run_artifacts(
            m_dir,
            model=m_dir.name,
            harness_fingerprint=fp,
            protocol_version="2.0",
            scaffold=scaffold,
            max_turns=max_turns,
            reasoning_effort="high",
        )
        agg_rows.append(cs)
        print(
            f"  [OK] {root_dir.name}/{m_dir.name:24s} n={cs['n_episodes']:2d} "
            f"prompt={cs['total_prompt_tokens']/1e6:5.2f}M comp={cs['total_completion_tokens']/1e3:6.1f}k "
            f"est=${cs['total_cost_usd']:6.2f} (${cs['mean_cost_usd_per_task']:.2f}/task) wall={cs['total_wall_hours']:5.2f}h",
            flush=True,
        )

    if agg_rows:
        tot_ep = sum(r["n_episodes"] for r in agg_rows)
        tot_p = sum(r["total_prompt_tokens"] for r in agg_rows)
        tot_c = sum(r["total_completion_tokens"] for r in agg_rows)
        tot_usd = round(sum(r["total_cost_usd"] for r in agg_rows), 2)
        tot_h = round(sum(r["total_wall_hours"] for r in agg_rows), 2)
        lines = [
            f"# MobileHarbor-Frontier v2.0 Aggregate Cost & Telemetry Report (`{root_dir.name}`)",
            "",
            f"- **Total Verified Episodes**: `{tot_ep}`",
            f"- **Total Tokens**: `{tot_p:,}` prompt (`{tot_p/1e6:.2f}M`) + `{tot_c:,}` completion (`{tot_c/1e6:.2f}M`)",
            f"- **Total Estimated Cost**: **`${tot_usd:,.2f}`** (`estimated_public_list_price`, uncached upper bound; AI Hub gateway omits `usage.cost`)",
            f"- **Total Wall Time**: `{tot_h:.2f}` hours",
            "",
            "| Model | n | DSR | Budget Cap | Prompt Tok | Comp Tok | Est $/Task | Est Total $ | Wall (h) | Rate (In/Out $/1M) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for r in sorted(agg_rows, key=lambda x: (-x["dsr_pct"], x["mean_cost_usd_per_task"])):
            lines.append(
                f"| `{r['model']}` | {r['n_episodes']} | {r['dsr_pct']:.1f}% | {r['budget_exhausted_count']}/{r['n_episodes']} ({r['budget_exhausted_pct']:.1f}%) "
                f"| {r['total_prompt_tokens']/1e6:.2f}M | {r['total_completion_tokens']/1e3:.1f}k "
                f"| **${r['mean_cost_usd_per_task']:.2f}** | ${r['total_cost_usd']:.2f} | {r['total_wall_hours']:.1f}h "
                f"| ${r['rate_input_usd_per_1m']:.2f} / ${r['rate_output_usd_per_1m']:.2f} |"
            )
        lines.append("")
        (root_dir / "cost_report.md").write_text("\n".join(lines), encoding="utf-8")
        (root_dir / "cost_summary.json").write_text(
            json.dumps(
                {
                    "root": root_dir.name,
                    "cost_source": "estimated_public_list_price",
                    "total_episodes": tot_ep,
                    "total_prompt_tokens": tot_p,
                    "total_completion_tokens": tot_c,
                    "total_est_cost_usd": tot_usd,
                    "total_wall_hours": tot_h,
                    "models": [{k: v for k, v in r.items() if k != "by_task"} for r in agg_rows],
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"Wrote aggregate {root_dir / 'cost_report.md'} (total=${tot_usd:.2f}, {tot_h:.1f}h)", flush=True)


def main() -> None:
    backfill_root(ROOT / "results" / "frontier_v21_verified", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v21_coord_norm1000", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v21_qwen_strict_diag", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v22_ab_clones", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v22_spot_verified", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v22_verified", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v22_coord_norm1000", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v3_pilot", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v3_r2_ablation", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v21_budget40", max_turns=40, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v2_verified", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v2_lite3", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v2_budget160", max_turns=160, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results" / "frontier_v2_scaffold_react", max_turns=80, scaffold="frontier_v2_react_json")
    backfill_root(ROOT / "results" / "frontier_v2_scaffold_react160", max_turns=160, scaffold="frontier_v2_react_json")
    backfill_root(ROOT / "results" / "frontier_v2_drift_control", max_turns=80, scaffold="frontier_v2_pure_gui")
    backfill_root(ROOT / "results_private" / "holdout_calibration", max_turns=80, scaffold="frontier_v2_pure_gui")


if __name__ == "__main__":
    main()
