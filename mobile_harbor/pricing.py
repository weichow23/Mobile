"""Transparent Local Public-API Pricing Table & Cost Ledger Exporter for MobileHarbor-Frontier v2.0.

Because the internal AI Hub gateway omits `usage.cost` (`cost_source="not_reported"`),
this module computes reproducible USD/task estimates locally from exact logged
`prompt_tokens` and `completion_tokens` using published API reference rates.

Every emitted record explicitly tags `cost_source="estimated_public_list_price"` and
records the exact unit rate (`input_usd_per_1m`, `output_usd_per_1m`) so readers
can verify or substitute their own contract pricing transparently.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

USD_TO_CNY = 7.25

# Published / reference API list rates (USD per 1M tokens: input, output).
# Rates are uncached conservative upper-bound estimates because episode JSONs
# record aggregate prompt_tokens without gateway-side cache-discount billing.
PUBLIC_LIST_RATES_USD_PER_1M: Dict[str, Tuple[float, float]] = {
    "gpt-6.2-astra": (5.00, 20.00),
    "gpt-6.2-sol": (3.00, 12.00),
    "gpt-6.1-sol": (2.50, 10.00),
    "gpt-6-astra": (3.50, 14.00),
    "gpt-5.4": (2.50, 10.00),
    "gpt-5.2": (2.00, 8.00),
    "gpt-5.1": (1.25, 10.00),
    "gpt-5": (1.25, 10.00),
    "claude-opus-4-8": (5.00, 25.00),
    "claude-opus-4-7": (5.00, 25.00),
    "claude-opus-4-6": (5.00, 25.00),
    "gemini-4-neon": (2.50, 15.00),
    "gemini-3.1-pro-preview": (2.00, 12.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "qwen3.5-plus": (0.40, 1.20),
    "qwen3.8-max": (1.60, 6.40),
    "qwen3.8-flash": (0.20, 1.20),
    "deepseek-v4-pro": (0.55, 2.19),
    "deepseek-v4.1-flash": (0.14, 0.56),
    "glm-5.3": (1.00, 4.00),
    "glm-5.3-flash": (0.15, 0.60),
    "kimi-k3": (0.60, 2.50),
    "doubao-seed-2-1-pro-260915": (0.80, 3.20),
}

DEFAULT_RATE_USD_PER_1M: Tuple[float, float] = (3.00, 15.00)


def get_model_rates(model: str) -> Tuple[float, float]:
    key = model.split("/")[-1].strip()
    return PUBLIC_LIST_RATES_USD_PER_1M.get(key, DEFAULT_RATE_USD_PER_1M)


def estimate_episode_cost_usd(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    *,
    provider_cost_usd: Optional[float] = None,
) -> Tuple[float, str, Tuple[float, float]]:
    rates = get_model_rates(model)
    if provider_cost_usd is not None and provider_cost_usd > 0.0:
        return round(float(provider_cost_usd), 6), "provider_reported", rates
    in_rate, out_rate = rates
    usd = (max(0, int(prompt_tokens)) / 1_000_000.0) * in_rate + (
        max(0, int(completion_tokens)) / 1_000_000.0
    ) * out_rate
    return round(usd, 6), "estimated_public_list_price", rates


def write_v2_run_artifacts(
    model_dir: Path,
    *,
    model: str,
    harness_fingerprint: str,
    protocol_version: str = "2.0",
    scaffold: str = "frontier_v2_pure_gui",
    base_url: str = "",
    max_turns: int = 80,
    reasoning_effort: str = "high",
) -> Dict[str, Any]:
    """Generate TB4-parity cost_ledger.jsonl, cost_summary.json, cost_report.md,
    run_manifest.json, and results.json from a model's episodes/ directory
    without mutating any verified episode JSON file.
    """
    ep_dir = model_dir / "episodes"
    ep_files = sorted(ep_dir.glob("*.json")) if ep_dir.exists() else []
    episodes: List[Dict[str, Any]] = []
    ledger_rows: List[Dict[str, Any]] = []
    task_fps: Dict[str, str] = {}

    tot_ptok = tot_ctok = tot_rtok = 0
    tot_usd = 0.0
    tot_wall_ms = 0.0
    tot_vlm_ms = 0.0
    tot_turns = 0
    dsr_n = raw_n = cap_n = 0
    rates = get_model_rates(model)

    for fp in ep_files:
        d = json.loads(fp.read_text(encoding="utf-8"))
        if d.get("error"):
            continue
        episodes.append(d)
        tid = str(d.get("task_id") or fp.stem)
        if d.get("task_fingerprint"):
            task_fps[tid] = str(d["task_fingerprint"])
        ptok = int(d.get("prompt_tokens") or 0)
        ctok = int(d.get("completion_tokens") or 0)
        rtok = int(d.get("reasoning_tokens") or 0)
        wall_ms = float(d.get("wall_time_ms") or 0.0)
        vlm_ms = float(d.get("vlm_time_ms") or 0.0)
        turns = int(d.get("turns") or 0)
        ep_max_turns = int(d.get("max_turns") or max_turns)
        ver = d.get("verification") or {}
        dsr = bool(ver.get("deployable_sr", d.get("dsr", False)))
        raw = bool(ver.get("raw_goal_sr", d.get("raw_pass", False)))
        budget_cap = (turns >= ep_max_turns) and (not dsr)

        raw_prov_cost = d.get("cost_usd") if d.get("cost_source") == "provider_reported" else None
        usd, cost_src, ep_rates = estimate_episode_cost_usd(
            model, ptok, ctok, provider_cost_usd=raw_prov_cost
        )
        cny = round(usd * USD_TO_CNY, 4)

        tot_ptok += ptok
        tot_ctok += ctok
        tot_rtok += rtok
        tot_usd += usd
        tot_wall_ms += wall_ms
        tot_vlm_ms += vlm_ms
        tot_turns += turns
        dsr_n += int(dsr)
        raw_n += int(raw)
        cap_n += int(budget_cap)

        ledger_rows.append(
            {
                "task_id": tid,
                "trial_index": int(d.get("trial_index") or 0),
                "model": model,
                "scaffold": str(d.get("agent_name") or scaffold),
                "channel_mode": str(d.get("channel_mode") or "gui_only"),
                "turns": turns,
                "max_turns": ep_max_turns,
                "budget_exhausted": budget_cap,
                "dsr": dsr,
                "raw_pass": raw,
                "prompt_tokens": ptok,
                "completion_tokens": ctok,
                "reasoning_tokens": rtok,
                "wall_time_ms": round(wall_ms, 1),
                "vlm_time_ms": round(vlm_ms, 1),
                "cost_usd": usd,
                "cost_cny": cny,
                "cost_source": cost_src,
                "rate_input_usd_per_1m": ep_rates[0],
                "rate_output_usd_per_1m": ep_rates[1],
            }
        )

    n = len(episodes)
    # 1. cost_ledger.jsonl
    (model_dir / "cost_ledger.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in ledger_rows) + ("\n" if ledger_rows else ""),
        encoding="utf-8",
    )

    # 2. cost_summary.json
    cost_summary = {
        "model": model,
        "scaffold": scaffold,
        "n_episodes": n,
        "cost_source": "estimated_public_list_price",
        "rate_input_usd_per_1m": rates[0],
        "rate_output_usd_per_1m": rates[1],
        "total_prompt_tokens": tot_ptok,
        "total_completion_tokens": tot_ctok,
        "total_reasoning_tokens": tot_rtok,
        "mean_prompt_tokens": round(tot_ptok / max(1, n), 1),
        "mean_completion_tokens": round(tot_ctok / max(1, n), 1),
        "total_cost_usd": round(tot_usd, 4),
        "mean_cost_usd_per_task": round(tot_usd / max(1, n), 4),
        "total_cost_cny": round(tot_usd * USD_TO_CNY, 2),
        "total_wall_hours": round(tot_wall_ms / 3_600_000.0, 2),
        "mean_wall_sec": round((tot_wall_ms / 1000.0) / max(1, n), 1),
        "total_vlm_hours": round(tot_vlm_ms / 3_600_000.0, 2),
        "total_turns": tot_turns,
        "budget_exhausted_count": cap_n,
        "budget_exhausted_pct": round(100.0 * cap_n / max(1, n), 1),
        "dsr_count": dsr_n,
        "dsr_pct": round(100.0 * dsr_n / max(1, n), 1),
        "raw_count": raw_n,
        "raw_pct": round(100.0 * raw_n / max(1, n), 1),
        "by_task": ledger_rows,
    }
    (model_dir / "cost_summary.json").write_text(
        json.dumps(cost_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 3. cost_report.md
    md_lines = [
        f"# MobileHarbor-Frontier v2.0 Cost & Telemetry Report — `{model}`",
        "",
        f"- **Episodes**: {n} (`DSR {cost_summary['dsr_pct']:.1f}%`, `Raw {cost_summary['raw_pct']:.1f}%`, `Budget Cap {cap_n}/{n} = {cost_summary['budget_exhausted_pct']:.1f}%`)",
        f"- **Pricing Basis**: `estimated_public_list_price` (uncached conservative upper bound: `${rates[0]:.2f}` / 1M input, `${rates[1]:.2f}` / 1M output; AI Hub gateway omits `usage.cost`)",
        f"- **Total Tokens**: `{tot_ptok:,}` prompt + `{tot_ctok:,}` completion (`{tot_rtok:,}` reasoning)",
        f"- **Estimated Cost**: **`${cost_summary['total_cost_usd']:.2f}`** total (**`${cost_summary['mean_cost_usd_per_task']:.2f}` / task**)",
        f"- **Wall Time**: `{cost_summary['total_wall_hours']:.2f} h` total (`{cost_summary['mean_wall_sec']:.0f} s` / task)",
        "",
        "| Task | Turns | Status | Prompt Tok | Comp Tok | Wall (s) | Est USD |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for r in ledger_rows:
        st = "PASS" if r["dsr"] else ("RAW_ONLY" if r["raw_pass"] else ("BUDGET_CAP" if r["budget_exhausted"] else "FAIL"))
        md_lines.append(
            f"| `{r['task_id']}` | {r['turns']}/{r['max_turns']} | {st} | {r['prompt_tokens']:,} | {r['completion_tokens']:,} | {r['wall_time_ms']/1000:.0f} | ${r['cost_usd']:.2f} |"
        )
    md_lines.append("")
    (model_dir / "cost_report.md").write_text("\n".join(md_lines), encoding="utf-8")

    # 4. run_manifest.json
    snap_dir = model_dir / "snapshots"
    n_snaps = len(list(snap_dir.glob("*.json.gz"))) if snap_dir.exists() else 0
    first_rc = (episodes[0].get("run_config") or {}) if episodes else {}
    manifest = {
        "benchmark": "MobileHarbor-Frontier",
        "protocol_version": protocol_version,
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": model,
        "scaffold": scaffold,
        "n_episodes": n,
        "n_snapshots": n_snaps,
        "run_config": {
            "protocol_version": protocol_version,
            "harness_fingerprint": harness_fingerprint,
            "channel_mode": "gui_only",
            "coord_mode": "raw_pixels",
            "hide_step0_policy": True,
            "pure_gui": True,
            "max_turns": max_turns,
            "reasoning_effort": reasoning_effort,
            "base_url": base_url or str(first_rc.get("base_url") or ""),
        },
        "pricing": {
            "cost_source": "estimated_public_list_price",
            "rate_input_usd_per_1m": rates[0],
            "rate_output_usd_per_1m": rates[1],
        },
        "task_fingerprints": task_fps,
    }
    (model_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 5. results.json (compact per-episode summary without trace bloat)
    compact_eps = [
        {
            "task_id": r["task_id"],
            "trial_index": r["trial_index"],
            "dsr": r["dsr"],
            "raw_pass": r["raw_pass"],
            "budget_exhausted": r["budget_exhausted"],
            "turns": r["turns"],
            "max_turns": r["max_turns"],
            "prompt_tokens": r["prompt_tokens"],
            "completion_tokens": r["completion_tokens"],
            "wall_time_ms": r["wall_time_ms"],
            "est_cost_usd": r["cost_usd"],
        }
        for r in ledger_rows
    ]
    (model_dir / "results.json").write_text(
        json.dumps(
            {
                "benchmark": "MobileHarbor-Frontier",
                "protocol_version": protocol_version,
                "harness_fingerprint": harness_fingerprint,
                "model": model,
                "scaffold": scaffold,
                "summary": {k: v for k, v in cost_summary.items() if k != "by_task"},
                "episodes": compact_eps,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return cost_summary
