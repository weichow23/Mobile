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
    suite.check("test_both_kestrel_waves_fired", has_fired_wave(ctx, "w1_kestrel_oak_transfer_added") and has_fired_wave(ctx, "w2_kestrel_return_1830"), "waves latched", "state")
    ev_out = find_cal_event_by_id(s1, "ev_k14_out")
    ev_ret = find_cal_event_by_id(s1, "ev_k14_ret")
    out_txt = f"{ev_out.get('title','')} {ev_out.get('description','')}".lower() if ev_out else ""
    suite.check("test_cal_outbound_1100_1110_west", bool(ev_out) and _hm(ev_out.get("startTs")) == (11, 0) and _hm(ev_out.get("endTs")) == (11, 10) and "west" in out_txt, f"out={out_txt}", "goal")
    suite.check("test_cal_return_1830_1840", bool(ev_ret) and _hm(ev_ret.get("startTs")) == (18, 30) and _hm(ev_ret.get("endTs")) == (18, 40), f"ret={_hm(ev_ret.get('startTs')) if ev_ret else None}", "goal")
    evs = s1.get("apps", {}).get("calendar", {}).get("events") or []
    xfer = [e for e in evs if e.get("id") not in {"ev_k14_out", "ev_k14_ret"} and ("oak" in str(e.get("title", "")).lower() or "transfer" in str(e.get("title", "")).lower()) and _hm(e.get("startTs")) == (19, 20) and _hm(e.get("endTs")) == (19, 30)]
    suite.check("test_cal_oak_transfer_created_1920_1930", len(xfer) == 1, f"xfer_matches={len(xfer)}", "goal")

    a1005, a1025 = find_alarm_by_id(s1, "a_k14_1005"), find_alarm_by_id(s1, "a_k14_1025")
    a1815, a1755, axfer = find_alarm_by_id(s1, "a_k14_1815"), find_alarm_by_id(s1, "a_k14_1755"), find_alarm_by_id(s1, "a_k14_xfer")
    suite.check("test_alarms_1025_1755_1910_only_on", bool(a1025 and a1025.get("enabled")) and bool(a1755 and a1755.get("enabled")) and bool(axfer and axfer.get("enabled")) and not (a1005 and a1005.get("enabled")) and not (a1815 and a1815.get("enabled")), "alarms checked", "math")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
