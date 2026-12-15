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
    chk = find_cal_event_by_id(s1, "ev_j18_chk")
    tak = find_cal_event_by_id(s1, "ev_j18_take")
    foley = find_cal_event_by_id(s1, "ev_foley")
    mic = find_cal_event_by_id(s1, "ev_cal")

    suite.check("test_j18_check_1430_1450", bool(chk) and _hm(chk.get("startTs")) == (14, 30) and _hm(chk.get("endTs")) == (14, 50), f"chk={_hm(chk.get('startTs')) if chk else None}-{_hm(chk.get('endTs')) if chk else None}", "math")
    suite.check("test_j18_take_1500_1530", bool(tak) and _hm(tak.get("startTs")) == (15, 0) and _hm(tak.get("endTs")) == (15, 30), f"tak={_hm(tak.get('startTs')) if tak else None}-{_hm(tak.get('endTs')) if tak else None}", "math")
    suite.check("test_booths_untouched", bool(foley) and bool(mic) and _hm(foley.get("startTs")) == (11, 15) and _hm(mic.get("startTs")) == (13, 15), "booths intact", "state")

    t18 = find_dida_task_by_id(s1, "t_j18_call")
    t81 = find_dida_task_by_id(s1, "t_j81_call")
    subs18 = " ".join(str(st.get("title", "")) for st in ((t18 or {}).get("subtasks") or []))
    txt18 = f"{(t18 or {}).get('title','')} {(t18 or {}).get('note','')} {(t18 or {}).get('content','')} {subs18}"
    new_j18_tasks = [t for t in (s1.get("apps", {}).get("dida", {}).get("tasks") or []) if t.get("id") not in {"t_j18_call", "t_j81_call"} and "j-18" in str(t.get("title","")).lower() and "14:15" in f"{t.get('title','')} {t.get('note','')}"]
    txt81 = f"{(t81 or {}).get('title','')} {(t81 or {}).get('note','')}"
    suite.check("test_dida_j18_stage_call_1415", ("14:15" in txt18) or bool(new_j18_tasks), f"t18={txt18!r}", "goal")
    suite.check("test_dida_j81_untouched", bool(t81) and "14:15" not in txt81 and "16:45" in txt81, f"t81={txt81!r}", "state")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
