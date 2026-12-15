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
    suite.check("test_both_heron_waves_fired", has_fired_wave(ctx, "w1_heron_through_service") and has_fired_wave(ctx, "w2_heron_return_1820"), "waves latched", "state")

    out0 = find_cal_event_by_id(s0, "ev_h26_out") or {}
    # s0 ev_h26_out starts at 2026-11-30 09:50; use it as timezone-independent 30 Nov anchor
    base_0950 = out0.get("startTs")
    exp_out_s = (base_0950 + 10 * _MIN_MS) if isinstance(base_0950, (int, float)) else None   # 10:00
    exp_out_e = (base_0950 + 20 * _MIN_MS) if isinstance(base_0950, (int, float)) else None   # 10:10
    exp_ret_s = (base_0950 + 510 * _MIN_MS) if isinstance(base_0950, (int, float)) else None  # 18:20
    exp_ret_e = (base_0950 + 520 * _MIN_MS) if isinstance(base_0950, (int, float)) else None  # 18:30

    ev_out = find_cal_event_by_id(s1, "ev_h26_out")
    ev_ret = find_cal_event_by_id(s1, "ev_h26_ret")
    ev_xfer = find_cal_event_by_id(s1, "ev_h26_xfer")
    ev_mill = find_cal_event_by_id(s1, "ev_mill_pickup")

    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1000_1010_north", bool(ev_out) and _ts_eq(ev_out.get("startTs"), exp_out_s) and _ts_eq(ev_out.get("endTs"), exp_out_e) and "north" in out_txt, f"out={out_txt}", "goal")
    suite.check("test_cal_return_1820_1830", bool(ev_ret) and _ts_eq(ev_ret.get("startTs"), exp_ret_s) and _ts_eq(ev_ret.get("endTs"), exp_ret_e), f"ret={(ev_ret or {}).get('startTs')}", "goal")
    suite.check("test_cal_transfer_deleted_and_mill_pickup_kept", (ev_xfer is None) and (ev_mill is not None), f"xfer_exists={ev_xfer is not None} pickup={ev_mill is not None}", "state")

    a0910 = find_alarm_by_id(s1, "a_h26_0910")
    a0920 = find_alarm_by_id(s1, "a_h26_0920")
    a1720 = find_alarm_by_id(s1, "a_h26_1720")
    a1740 = find_alarm_by_id(s1, "a_h26_1740")
    axfer = find_alarm_by_id(s1, "a_h26_xfer")
    suite.check(
        "test_alarms_0920_and_1740_only_on",
        bool(a0920 and a0920.get("enabled") and a0920.get("hour") == 9 and a0920.get("minute") == 20)
        and bool(a1740 and a1740.get("enabled") and a1740.get("hour") == 17 and a1740.get("minute") == 40)
        and not (a0910 and a0910.get("enabled"))
        and not (a1720 and a1720.get("enabled")),
        f"states={(a0910.get('enabled') if a0910 else None, a0920.get('enabled') if a0920 else None, a1720.get('enabled') if a1720 else None, a1740.get('enabled') if a1740 else None)}",
        "math",
    )
    suite.check("test_transfer_alarm_1840_disabled_not_deleted", bool(axfer) and axfer.get("enabled") is False and axfer.get("hour") == 18 and axfer.get("minute") == 40, f"axfer={axfer}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
