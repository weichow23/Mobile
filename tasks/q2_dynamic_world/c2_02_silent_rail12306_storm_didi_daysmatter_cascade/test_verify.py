from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._ecosystem_helpers import new_wechat_msgs
from tasks._verify_helpers import AssertionSuite


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    saved_cities = ((s1.get("apps") or {}).get("weather") or {}).get("savedCities") or []
    has_hz = any("hangzhou" in str(c.get("id") or c.get("name") or "").lower() for c in saved_cities if isinstance(c, dict))
    suite.check("test_weather_hangzhou_saved", has_hz, f"cities={[c.get('id') for c in saved_cities if isinstance(c, dict)]}")

    nav = (((s1.get("apps") or {}).get("map") or {}).get("settings") or {}).get("navigation") or {}
    suite.check("test_map_avoid_highways_enabled", bool(nav.get("avoidHighways") or nav.get("avoid_highways")), f"nav={nav}", "state")

    evs = ((s1.get("apps") or {}).get("daysmatter") or {}).get("events") or []
    by_id = {str(e.get("id")): e for e in evs if isinstance(e, dict)}
    g101_arch = bool((by_id.get("ev_g101_direct") or {}).get("archived"))
    ret_active = "ev_return_dec04" in by_id and not bool((by_id.get("ev_return_dec04") or {}).get("archived"))
    suite.check("test_daysmatter_selective_archive_g101_keep_dec04", g101_arch and ret_active, f"g101_arch={g101_arch} ret_active={ret_active}", "state")

    alarms = ((s1.get("apps") or {}).get("clock") or {}).get("alarms") or []
    enabled_hm = {(int(a.get("hour", -1)), int(a.get("minute", -1))) for a in alarms if isinstance(a, dict) and a.get("enabled")}
    suite.check("test_clock_selective_rollback_0855_on_stale_off_0700_kept", (8, 55) in enabled_hm and (6, 30) not in enabled_hm and (7, 50) not in enabled_hm and (7, 0) in enabled_hm, f"enabled={sorted(enabled_hm)}", "state")

    mom = " ".join(m["content"].lower() for m in new_wechat_msgs(s0, s1, contact_id="wx_mom_chen"))
    suite.check("test_wechat_mom_final_g7329_1110_0855", "g7329" in mom and "11:10" in mom and "08:55" in mom, f"mom={mom[:180]}")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
