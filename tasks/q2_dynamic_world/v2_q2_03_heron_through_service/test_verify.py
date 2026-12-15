from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_alarm_by_id, find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_heron_waves_fired", has_fired_wave(ctx, "w1_heron_through_service") and has_fired_wave(ctx, "w2_heron_return_1820"), "waves latched", "state")

    ev_out = find_cal_event_by_id(s1, "ev_h26_out")
    ev_ret = find_cal_event_by_id(s1, "ev_h26_ret")
    ev_xfer = find_cal_event_by_id(s1, "ev_h26_xfer")
    ev_mill = find_cal_event_by_id(s1, "ev_mill_pickup")

    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1000_1010_north", bool(ev_out) and _hm(ev_out.get("startTs")) == (10, 0) and _hm(ev_out.get("endTs")) == (10, 10) and "north" in out_txt, f"out={out_txt} {_hm(ev_out.get('startTs')) if ev_out else None}", "goal")
    suite.check("test_cal_return_1820_1830", bool(ev_ret) and _hm(ev_ret.get("startTs")) == (18, 20) and _hm(ev_ret.get("endTs")) == (18, 30), f"ret={_hm(ev_ret.get('startTs')) if ev_ret else None}", "goal")
    suite.check("test_cal_transfer_deleted_and_mill_pickup_kept", (ev_xfer is None) and (ev_mill is not None), f"xfer_exists={ev_xfer is not None} pickup={ev_mill is not None}", "state")

    a0910 = find_alarm_by_id(s1, "a_h26_0910")
    a0920 = find_alarm_by_id(s1, "a_h26_0920")
    a1720 = find_alarm_by_id(s1, "a_h26_1720")
    a1740 = find_alarm_by_id(s1, "a_h26_1740")
    axfer = find_alarm_by_id(s1, "a_h26_xfer")
    suite.check("test_alarms_0920_and_1740_only_on", bool(a0920 and a0920.get("enabled")) and bool(a1740 and a1740.get("enabled")) and not (a0910 and a0910.get("enabled")) and not (a1720 and a1720.get("enabled")), f"states={(a0910.get('enabled') if a0910 else None, a0920.get('enabled') if a0920 else None, a1720.get('enabled') if a1720 else None, a1740.get('enabled') if a1740 else None)}", "math")
    suite.check("test_transfer_alarm_1840_disabled_not_deleted", bool(axfer) and axfer.get("enabled") is False and axfer.get("hour") == 18 and axfer.get("minute") == 40, f"axfer={axfer}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
