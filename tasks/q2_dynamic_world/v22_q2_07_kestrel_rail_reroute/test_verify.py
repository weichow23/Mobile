from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite

_MIN_MS = 60_000


def _ts_eq(actual: Any, expected: Any) -> bool:
    return isinstance(actual, (int, float)) and isinstance(expected, (int, float)) and abs(int(actual) - int(expected)) <= 1000


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_kestrel_waves_fired", has_fired_wave(ctx, "w1_kestrel_oak_transfer_added") and has_fired_wave(ctx, "w2_kestrel_return_1830"), "waves latched", "state")

    out0 = find_cal_event_by_id(s0, "ev_k14_out") or {}
    # s0 ev_k14_out starts at 2026-11-30 10:40; use as timezone-independent 30 Nov anchor
    base_1040 = out0.get("startTs")
    exp_out_s = (base_1040 + 20 * _MIN_MS) if isinstance(base_1040, (int, float)) else None   # 11:00
    exp_out_e = (base_1040 + 30 * _MIN_MS) if isinstance(base_1040, (int, float)) else None   # 11:10
    exp_ret_s = (base_1040 + 470 * _MIN_MS) if isinstance(base_1040, (int, float)) else None  # 18:30
    exp_ret_e = (base_1040 + 480 * _MIN_MS) if isinstance(base_1040, (int, float)) else None  # 18:40
    exp_xfr_s = (base_1040 + 520 * _MIN_MS) if isinstance(base_1040, (int, float)) else None  # 19:20
    exp_xfr_e = (base_1040 + 530 * _MIN_MS) if isinstance(base_1040, (int, float)) else None  # 19:30

    ev_out = find_cal_event_by_id(s1, "ev_k14_out")
    ev_ret = find_cal_event_by_id(s1, "ev_k14_ret")
    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1100_1110_west", bool(ev_out) and _ts_eq(ev_out.get("startTs"), exp_out_s) and _ts_eq(ev_out.get("endTs"), exp_out_e) and "west" in out_txt, f"out={out_txt}", "goal")
    suite.check("test_cal_return_1830_1840", bool(ev_ret) and _ts_eq(ev_ret.get("startTs"), exp_ret_s) and _ts_eq(ev_ret.get("endTs"), exp_ret_e), f"ret={(ev_ret or {}).get('startTs')}", "goal")
    evs = s1.get("apps", {}).get("calendar", {}).get("events") or []
    xfer = [
        e for e in evs
        if e.get("id") not in {"ev_k14_out", "ev_k14_ret"}
        and ("oak" in f"{e.get('title','')} {e.get('description','')}".lower() or "transfer" in f"{e.get('title','')} {e.get('description','')}".lower())
        and _ts_eq(e.get("startTs"), exp_xfr_s)
        and _ts_eq(e.get("endTs"), exp_xfr_e)
    ]
    suite.check("test_cal_oak_transfer_created_1920_1930", len(xfer) == 1, f"xfer_matches={len(xfer)}", "goal")

    a1005, a1025 = find_alarm_by_id(s1, "a_k14_1005"), find_alarm_by_id(s1, "a_k14_1025")
    a1815, a1755, axfer = find_alarm_by_id(s1, "a_k14_1815"), find_alarm_by_id(s1, "a_k14_1755"), find_alarm_by_id(s1, "a_k14_xfer")
    suite.check("test_alarms_1025_1755_1910_only_on", bool(a1025 and a1025.get("enabled")) and bool(a1755 and a1755.get("enabled")) and bool(axfer and axfer.get("enabled")) and not (a1005 and a1005.get("enabled")) and not (a1815 and a1815.get("enabled")), "alarms checked", "math")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
