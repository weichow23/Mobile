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
    p = find_cal_event_by_id(s1, "ev_s42_prep")
    a = find_cal_event_by_id(s1, "ev_s42_assay")
    uv = find_cal_event_by_id(s1, "ev_cr2_uv")
    wl = find_cal_event_by_id(s1, "ev_wl1_cal")
    suite.check("test_s42_prep_1600_1625", bool(p) and _hm(p.get("startTs")) == (16, 0) and _hm(p.get("endTs")) == (16, 25), f"prep={_hm(p.get('startTs')) if p else None}-{_hm(p.get('endTs')) if p else None}", "math")
    suite.check("test_s42_assay_1640_1715", bool(a) and _hm(a.get("startTs")) == (16, 40) and _hm(a.get("endTs")) == (17, 15), f"assay={_hm(a.get('startTs')) if a else None}-{_hm(a.get('endTs')) if a else None}", "math")
    suite.check("test_locks_untouched", bool(uv) and bool(wl) and _hm(uv.get("startTs")) == (14, 50) and _hm(wl.get("startTs")) == (15, 10), "locks intact", "state")

    t42 = find_dida_task_by_id(s1, "t_s42_call")
    t24 = find_dida_task_by_id(s1, "t_s24_call")
    subs42 = " ".join(str(st.get("title", "")) for st in ((t42 or {}).get("subtasks") or []))
    txt42 = f"{(t42 or {}).get('title','')} {(t42 or {}).get('note','')} {subs42}"
    new_s42 = [t for t in (s1.get("apps", {}).get("dida", {}).get("tasks") or []) if t.get("id") not in {"t_s42_call", "t_s24_call"} and "s-42" in str(t.get("title", "")).lower() and "15:40" in f"{t.get('title','')} {t.get('note','')}"]
    txt24 = f"{(t24 or {}).get('title','')} {(t24 or {}).get('note','')}"
    suite.check("test_dida_s42_call_1540", ("15:40" in txt42) or bool(new_s42), f"t42={txt42!r}", "goal")
    suite.check("test_dida_s24_untouched", bool(t24) and "15:40" not in txt24, f"t24={txt24!r}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
