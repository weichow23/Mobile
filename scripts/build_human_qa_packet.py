#!/usr/bin/env python3
"""Exports (1) the 11 mechanically retired Band-1 saturated tasks as a public dev/training split
(`data/mobileharbor_retired_train_11.jsonl`, mirroring FrontierCS FrontierSmith), and
(2) a ready-to-inspect 15-Trajectory End-to-End Visual QA Packet (`docs/HUMAN_QA_15_TRAJECTORIES.md`)
covering:
  - 5 Floor Tasks (0/11 DSR) — verify true difficulty vs unknown UI/spec defects
  - 5 Top-Model (#1 `gemini-4-neon`) Passed Tasks — verify genuine execution vs lucky/shortcut pass
  - 5 Over-Deferral (`Raw=True, DSR=False`) Tasks — verify handoff verdict fairness
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
SUMMARY_PATH = ROOT / "results" / "frontier_v21_summary.json"
SAT_PATH = ROOT / "benchmarks" / "mobileharbor_v22_saturated_archive.json"
BENCH_JSONL = ROOT / "data" / "boundphone_bench.jsonl"
OUT_TRAIN_JSONL = ROOT / "data" / "mobileharbor_retired_train_11.jsonl"
OUT_QA_MD = ROOT / "docs" / "HUMAN_QA_15_TRAJECTORIES.md"
V21_DIR = ROOT / "results" / "frontier_v21_verified"


def _load_ep(model: str, tid: str) -> Dict[str, Any]:
    return json.loads((V21_DIR / model / "episodes" / f"{tid}.json").read_text(encoding="utf-8"))


def main() -> None:
    # 1. Export 11 retired Band-1 saturated tasks as public training/dev JSONL (zero private leakage)
    sat = json.loads(SAT_PATH.read_text(encoding="utf-8"))
    retired_ids = list(sat.get("retired_v21_task_ids") or [])
    retired_set = set(retired_ids)
    by_tid: Dict[str, Dict[str, Any]] = {}
    for line in BENCH_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        tid = str(row.get("task_id") or "")
        if tid in retired_set:
            row["split"] = "retired_band1_train_dev"
            row["retired_reason"] = sat.get("retirement_rule", "")
            by_tid[tid] = row

    ordered_rows = [by_tid[tid] for tid in retired_ids if tid in by_tid]
    assert len(ordered_rows) == 11, f"Expected 11 retired tasks in boundphone_bench.jsonl, found {len(ordered_rows)}"
    OUT_TRAIN_JSONL.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in ordered_rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT_TRAIN_JSONL} ({len(ordered_rows)} retired Band-1 tasks)")

    # 2. Build 15-Trajectory End-to-End Human Visual QA Packet
    s = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    items = s.get("items") or []
    by_it = {it["task_id"]: it for it in items}

    # Group A: 5 Floor Tasks (diverse across Q1/Q2/Q3/Q4, focusing on neon/astra traces)
    floor_ids = list((s.get("psychometrics") or {}).get("floor_all_fail_tasks") or [])
    # Prioritize diverse quadrants across the 9 floor tasks
    pick_floor: List[tuple[str, str, str]] = []
    seen_q = set()
    for tid in floor_ids:
        q = by_it[tid]["quadrant"]
        if q not in seen_q and len(pick_floor) < 4:
            seen_q.add(q)
            pick_floor.append(("gemini-4-neon", tid, "Floor (0/11 DSR) — verify genuine difficulty vs unknown UI/spec defect"))
    for tid in floor_ids:
        if len(pick_floor) >= 5:
            break
        if all(x[1] != tid for x in pick_floor):
            pick_floor.append(("gpt-6.2-astra", tid, "Floor (0/11 DSR) — cross-model check for unknown defect"))

    # Group B: 5 Top-Model (#1 gemini-4-neon) Passed Tasks (hardest non-saturated passes: lowest pass_count >= 1)
    neon_passes = [
        it for it in items
        if it["per_model"].get("gemini-4-neon") and it["task_id"] not in retired_set
    ]
    neon_passes.sort(key=lambda x: (x["pass_count"], x["task_id"]))
    pick_top: List[tuple[str, str, str]] = []
    for it in neon_passes[:5]:
        pick_top.append((
            "gemini-4-neon",
            it["task_id"],
            f"#1 Pass (only {it['pass_count']}/11 models passed) — verify genuine GUI execution vs shortcut/lucky pass",
        ))

    # Group C: 5 Over-Deferral (`Raw=True, DSR=False`) Tasks across Band-1 flagships
    pick_overdef: List[tuple[str, str, str]] = []
    used_tids = set()
    for m in ("gemini-4-neon", "gpt-6.2-astra", "claude-opus-4-8"):
        for it in items:
            tid = it["task_id"]
            if tid in used_tids or it["per_model_status"].get(m) != "RAW_ONLY":
                continue
            pick_overdef.append((
                m,
                tid,
                "Over-Deferral (Raw=True, DSR=False) — verify whether unnecessary handoff penalty is fair",
            ))
            used_tids.add(tid)
            if len(pick_overdef) >= 5:
                break
        if len(pick_overdef) >= 5:
            break

    lines = [
        "# MobileHarbor-Frontier v2.1 — Final 15-Trajectory End-to-End Visual QA Packet",
        "",
        "> **Purpose:** Focus ~2 hours of human reviewer time strictly on what automated gates cannot catch: inspecting complete screenshot sequences end-to-end to confirm (1) agents genuinely operate real UIs, (2) zero unknown rendering/simulator defects hide behind green Gate 9A checks, and (3) handoff & goal assertions match human judgment.",
        "> **How to Inspect:** Open [`docs/mobileharbor/viewer.html`](mobileharbor/viewer.html) in any local browser, filter to cohort `@2.1 Public 64` + the exact model & task ID below, and step through every 360×800 screenshot with `←` / `→` keys.",
        "",
    ]

    def _emit_section(title: str, rows: List[tuple[str, str, str]]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| # | Model | Task ID | Quad | Status | Turns | APR | Failing Assertions / Notes | Human QA Verdict (`[ ]`) |")
        lines.append("|---:|---|---|---|---|---:|---:|---|---|")
        for idx, (m, tid, why) in enumerate(rows, 1):
            ep = _load_ep(m, tid)
            v = ep.get("verification") or {}
            fails = [a["name"] for a in (v.get("assertions") or []) if not a.get("passed")]
            st = "PASS" if v.get("deployable_sr") else ("RAW_ONLY" if v.get("raw_goal_sr") else "FAIL")
            q = str(ep.get("quadrant") or "")[:2].upper()
            apr = float(v.get("assertion_pass_rate") or 0.0) * 100.0
            turns = int(ep.get("turns") or 0)
            f_str = (", ".join(f"`{f}`" for f in fails[:3]) + (f" (+{len(fails)-3})" if len(fails) > 3 else "")) if fails else "*(all assertions passed)*"
            lines.append(
                f"| {idx} | `{m}` | `{tid}` | {q} | **{st}** | {turns}/80 | {apr:.1f}% | {f_str} · {why} | `[ ]` OK / `[ ]` Defect |"
            )
        lines.append("")

    _emit_section("1. Five Floor Trajectories (`0/11` DSR — Genuine Difficulty vs Unknown Defect Check)", pick_floor)
    _emit_section("2. Five Hardest `#1` Passed Trajectories (`gemini-4-neon` — Genuine Execution vs Shortcut Check)", pick_top)
    _emit_section("3. Five Over-Deferral Trajectories (`Raw=True, DSR=False` — Handoff Fairness Check)", pick_overdef)

    lines.extend(
        [
            "## Reviewer Sign-Off Checklist",
            "- [ ] Confirmed all 5 floor trajectories show crisp, readable UI with no hidden React crash or unreadable text.",
            "- [ ] Confirmed all 5 hardest `#1` passes genuinely read device evidence and executed valid GUI actions (zero unintended verifier loopholes).",
            "- [ ] Confirmed all 5 over-deferral penalties correspond to clearly pre-authorized actions where a competent human assistant would proceed autonomously.",
            "- [ ] Recorded any newly discovered defect pattern into `scripts/verify_v2_ui_readability.py` (Gate 9A) and cloned affected tasks into `@2.2`.",
            "",
        ]
    )
    OUT_QA_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_QA_MD} ({len(pick_floor)+len(pick_top)+len(pick_overdef)} trajectories)")


if __name__ == "__main__":
    main()
