from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_both_waves_fired", has_fired_wave(ctx, "w1_ia3_express") and has_fired_wave(ctx, "w2_ia3_ret_shift"), "waves", "state")
    eo = find_cal_event_by_id(s1, "ev_out")
    er = find_cal_event_by_id(s1, "ev_ret")
    suite.check("test_outbound_updated", bool(eo) and "east terminal" in str(eo.get("title", "")).lower() and _hm(eo.get("startTs")) == (10, 25), "out", "goal")
    suite.check("test_return_retimed_post_wave2", bool(er) and _hm(er.get("startTs")) == (18, 20), "ret", "math")
    alarms = s1.get("apps", {}).get("clock", {}).get("alarms") or []
    en = sorted((a.get("hour"), a.get("minute")) for a in alarms if a.get("enabled"))
    suite.check("test_exact_two_boarding_alarms", en == sorted([(9, 45), (17, 40)]), f"en={en}", "math")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
