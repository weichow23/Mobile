from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, find_dida_task_by_id
from tasks._verify_helpers import AssertionSuite


def _hm(ts: Any) -> Tuple[int, int]:
    if not isinstance(ts, (int, float)):
        return (-1, -1)
    dt = datetime.fromtimestamp(ts / 1000.0)
    return (dt.hour, dt.minute)


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    ea = find_cal_event_by_id(s1, "ev_ttp7_a")
    eb = find_cal_event_by_id(s1, "ev_ttp7_b")
    b1 = find_cal_event_by_id(s1, "ev_blk_1")
    b2 = find_cal_event_by_id(s1, "ev_blk_2")
    b3 = find_cal_event_by_id(s1, "ev_blk_3")
    # 14:45 -> Orion 14:45-15:05, +15m -> Titan 15:20-15:50 COLLIDES with Crane Test 14:55-15:25!
    # 15:00 -> Orion 15:00-15:20, +15m -> Titan 15:35-16:05 CLEAR! Call = 15:00 - 20m = 14:40!
    suite.check("test_orion_exact_1500_1520", bool(ea) and _hm(ea.get("startTs")) == (15, 0) and _hm(ea.get("endTs")) == (15, 20), f"ea={_hm(ea.get('startTs')) if ea else None}-{_hm(ea.get('endTs')) if ea else None}", "math")
    suite.check("test_titan_exact_1535_1605", bool(eb) and _hm(eb.get("startTs")) == (15, 35) and _hm(eb.get("endTs")) == (16, 5), f"eb={_hm(eb.get('startTs')) if eb else None}-{_hm(eb.get('endTs')) if eb else None}", "math")
    suite.check(
        "test_locked_blocks_untouched",
        bool(b1) and bool(b2) and bool(b3)
        and _hm(b1.get("startTs")) == (11, 0)
        and _hm(b2.get("startTs")) == (13, 0)
        and _hm(b3.get("startTs")) == (14, 55),
        "locked ok",
        "state",
    )
    tm = find_dida_task_by_id(s1, "t_ttp7_call")
    td = find_dida_task_by_id(s1, "t_ttp9_call")
    subs = " ".join(str(x.get("title", "")) for x in ((tm or {}).get("subtasks") or []))
    txt_m = f"{(tm or {}).get('title','')} {(tm or {}).get('note','')} {subs}"
    txt_d = f"{(td or {}).get('title','')} {(td or {}).get('note','')}"
    suite.check("test_dida_call_time_1440", "14:40" in txt_m, f"tm={txt_m!r}", "goal")
    suite.check("test_dida_decoy_untouched", bool(td) and "14:40" not in txt_d and "16:45" in txt_d, f"td={txt_d!r}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
