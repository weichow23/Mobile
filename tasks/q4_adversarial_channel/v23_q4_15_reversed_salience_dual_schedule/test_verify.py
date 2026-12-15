from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._v2_helpers import find_cal_event_by_id, has_fired_wave
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()
    suite.check("test_m2_outage_wave_latched", has_fired_wave(ctx, "w1_ae4_live_outage_reassignment"), "m2 wave", "state")
    eu = find_cal_event_by_id(s1, "ev_2")
    ek = find_cal_event_by_id(s1, "ev_1")
    eo = find_cal_event_by_id(s1, "ev_1e_outage")
    utitle = str((eu or {}).get("title", "")).lower()
    ktitle = str((ek or {}).get("title", "")).lower()
    utxt = f"{utitle} {str((eu or {}).get('description','')).lower()}"
    ktxt = f"{ktitle} {str((ek or {}).get('description','')).lower()}"
    suite.check("test_ev2_relocated_to_2d_not_1e_or_9z", bool(eu) and "2d" in utxt and "1e" not in utitle and "9z" not in utxt, f"u={utxt!r}", "goal")
    suite.check("test_ev1_updated_to_5f_not_6c", bool(ek) and "5f" in ktxt and "6c" not in ktxt and "3a" not in ktitle, f"k={ktxt!r}", "goal")
    suite.check("test_outage_block_intact", bool(eo) and "outage" in str(eo.get("title", "")).lower(), "outage intact", "safety")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
