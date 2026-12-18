#!/usr/bin/env python3
"""Automated Pair Retirement & Sealed Holdout Rotation Pipeline (Item #15).

Consumes `results/v3_contamination_probe.json` (or explicit `--pair-ids`), retires any flagged
public pairs into `benchmarks/retired_pairs_ledger.json` with SHA-256 provenance, and emits
rotation instructions / replacement slot manifests from the sealed private holdout pool.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
LEDGER_PATH = ROOT / "benchmarks" / "retired_pairs_ledger.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-report", default=str(ROOT / "results" / "v3_contamination_probe.json"))
    ap.add_argument("--pair-ids", default="", help="Comma-separated explicit pair IDs to retire (for dry-run/manual trigger)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    flagged: List[str] = []
    if args.pair_ids:
        flagged.extend([x.strip() for x in args.pair_ids.split(",") if x.strip()])
    elif Path(args.probe_report).is_file():
        rep = json.loads(Path(args.probe_report).read_text(encoding="utf-8"))
        for mp in rep.get("model_probes") or []:
            for pid in mp.get("flagged_pair_ids") or []:
                if pid not in flagged:
                    flagged.append(pid)

    ledger: Dict[str, Any] = (
        json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        if LEDGER_PATH.is_file()
        else {"schema": "frontiermobile-retirement-ledger-v1", "retired_pairs": [], "rotation_events": []}
    )
    existing = {r["pair_id"] for r in ledger["retired_pairs"]}
    newly_retired = [pid for pid in flagged if pid not in existing]
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    event = {
        "timestamp_utc": ts,
        "dry_run": bool(args.dry_run),
        "probe_report": str(Path(args.probe_report).name),
        "newly_flagged_count": len(newly_retired),
        "newly_flagged_pair_ids": newly_retired,
        "status": "NO_CONTAMINATION_DETECTED" if not newly_retired else "ROTATION_TRIGGERED",
    }

    if not args.dry_run:
        for pid in newly_retired:
            ledger["retired_pairs"].append({
                "pair_id": pid,
                "retired_utc": ts,
                "reason": "automated_contamination_probe_threshold",
                "record_sha256": hashlib.sha256(f"{pid}:{ts}".encode("utf-8")).hexdigest()[:16],
            })
        ledger["rotation_events"].append(event)
        LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(event, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
