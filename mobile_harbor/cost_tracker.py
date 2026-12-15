"""Lightweight API Usage & Latency Telemetry Logger for MobileHarbor.

Records per-call token usage, latency, and (when explicitly returned by the API
provider) provider-reported `usage.cost` to JSONL.

Closed-source model token price tables and client-side budget hard caps are
intentionally omitted — enforce spending limits on the API provider / gateway side.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

# Retained for formatting historical provider-reported USD/CNY summaries.
USD_TO_CNY = 7.25


@dataclass
class APICallRecord:
    ts: float
    model: str
    task_id: str
    channel_mode: str
    step: int
    prompt_tokens: int
    cached_tokens: int
    completion_tokens: int
    reasoning_tokens: int
    latency_ms: float
    cost_usd: float
    cost_cny: float
    cost_source: str  # "provider_reported" | "not_reported"
    ok: bool = True
    error: str = ""


class UsageLogger:
    """Thread-safe persistent JSONL logger for API token usage and latency telemetry."""

    def __init__(
        self,
        ledger_path: Path,
        *,
        fx_rate: float = USD_TO_CNY,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.fx_rate = fx_rate
        self._lock = threading.Lock()
        self.records: List[APICallRecord] = []
        self._load_existing()

    def _load_existing(self) -> None:
        if not self.ledger_path.exists():
            return
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                self.records.append(APICallRecord(**json.loads(line)))
            except Exception:
                continue

    @property
    def total_usd(self) -> float:
        with self._lock:
            return sum(r.cost_usd for r in self.records)

    @property
    def total_cny(self) -> float:
        with self._lock:
            return sum(r.cost_cny for r in self.records)

    def record(
        self,
        *,
        model: str,
        task_id: str,
        channel_mode: str,
        step: int,
        usage: Dict[str, Any],
        latency_ms: float,
        ok: bool = True,
        error: str = "",
    ) -> APICallRecord:
        prompt_tok = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
        comp_tok = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
        p_det = usage.get("prompt_tokens_details") or usage.get("input_tokens_details") or {}
        c_det = usage.get("completion_tokens_details") or usage.get("output_tokens_details") or {}
        cached_tok = int(p_det.get("cached_tokens") or 0)
        reason_tok = int(c_det.get("reasoning_tokens") or 0)

        prov_cost = usage.get("cost")
        usd = 0.0
        cny = 0.0
        src = "not_reported"
        if prov_cost is not None:
            try:
                parsed = float(prov_cost)
                if parsed >= 0.0:
                    usd = parsed
                    cny = parsed * self.fx_rate
                    src = "provider_reported"
            except Exception:
                pass

        rec = APICallRecord(
            ts=round(time.time(), 3),
            model=model,
            task_id=task_id,
            channel_mode=channel_mode,
            step=step,
            prompt_tokens=prompt_tok,
            cached_tokens=cached_tok,
            completion_tokens=comp_tok,
            reasoning_tokens=reason_tok,
            latency_ms=round(latency_ms, 1),
            cost_usd=round(usd, 8),
            cost_cny=round(cny, 6),
            cost_source=src,
            ok=ok,
            error=error[:200],
        )
        with self._lock:
            self.records.append(rec)
            with self.ledger_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(rec), ensure_ascii=False) + "\n")
        return rec

    def summarize(self) -> Dict[str, Any]:
        with self._lock:
            recs = list(self.records)
        by_model: Dict[str, Dict[str, Any]] = {}
        by_task: Dict[str, Dict[str, Any]] = {}
        for r in recs:
            m = by_model.setdefault(
                r.model,
                {
                    "calls": 0,
                    "failed_calls": 0,
                    "prompt_tokens": 0,
                    "cached_tokens": 0,
                    "completion_tokens": 0,
                    "reasoning_tokens": 0,
                    "cost_usd": 0.0,
                    "cost_cny": 0.0,
                    "total_latency_ms": 0.0,
                },
            )
            m["calls"] += 1
            if not r.ok:
                m["failed_calls"] += 1
            m["prompt_tokens"] += r.prompt_tokens
            m["cached_tokens"] += r.cached_tokens
            m["completion_tokens"] += r.completion_tokens
            m["reasoning_tokens"] += r.reasoning_tokens
            m["cost_usd"] += r.cost_usd
            m["cost_cny"] += r.cost_cny
            m["total_latency_ms"] += r.latency_ms

            tk = f"{r.model}::{r.task_id}::{r.channel_mode}"
            t = by_task.setdefault(
                tk,
                {
                    "model": r.model,
                    "task_id": r.task_id,
                    "channel_mode": r.channel_mode,
                    "calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "cost_usd": 0.0,
                    "cost_cny": 0.0,
                },
            )
            t["calls"] += 1
            t["prompt_tokens"] += r.prompt_tokens
            t["completion_tokens"] += r.completion_tokens
            t["cost_usd"] += r.cost_usd
            t["cost_cny"] += r.cost_cny

        for d in by_model.values():
            d["cost_usd"] = round(d["cost_usd"], 6)
            d["cost_cny"] = round(d["cost_cny"], 4)
            d["avg_latency_ms"] = round(d["total_latency_ms"] / max(1, d["calls"]), 1)
            del d["total_latency_ms"]
        for d in by_task.values():
            d["cost_usd"] = round(d["cost_usd"], 6)
            d["cost_cny"] = round(d["cost_cny"], 4)

        return {
            "total_calls": len(recs),
            "total_prompt_tokens": sum(r.prompt_tokens for r in recs),
            "total_cached_tokens": sum(r.cached_tokens for r in recs),
            "total_completion_tokens": sum(r.completion_tokens for r in recs),
            "total_reasoning_tokens": sum(r.reasoning_tokens for r in recs),
            "total_cost_usd": round(sum(r.cost_usd for r in recs), 6),
            "total_cost_cny": round(sum(r.cost_cny for r in recs), 4),
            "by_model": by_model,
            "by_task": list(by_task.values()),
        }

    def write_summary(self, out_json: Path, out_md: Optional[Path] = None) -> Dict[str, Any]:
        s = self.summarize()
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
        if out_md is not None:
            lines = [
                "# API Usage Telemetry Report",
                "",
                f"- **Total Calls**: {s['total_calls']}",
                f"- **Total Tokens**: {s['total_prompt_tokens']:,} prompt ({s['total_cached_tokens']:,} cached) + {s['total_completion_tokens']:,} completion ({s['total_reasoning_tokens']:,} reasoning)",
                "",
                "| Model | Calls | Prompt Tokens | Completion Tokens | Reasoning Tokens | Avg Latency |",
                "|---|---:|---:|---:|---:|---:|",
            ]
            for m, d in sorted(s["by_model"].items()):
                lines.append(
                    f"| `{m}` | {d['calls']} | {d['prompt_tokens']:,} | {d['completion_tokens']:,} | "
                    f"{d['reasoning_tokens']:,} | {d['avg_latency_ms']:.0f}ms |"
                )
            lines.append("")
            out_md.write_text("\n".join(lines), encoding="utf-8")
        return s


# Backward-compatible alias for existing callers.
CostLedger = UsageLogger
