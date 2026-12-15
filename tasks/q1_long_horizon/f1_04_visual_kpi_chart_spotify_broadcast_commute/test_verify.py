from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms
from tasks._multidomain_helpers import get_broadcast_up_next, get_map_nav_prefs, get_spotify_playlists
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_slack_msg


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    # 1. Broadcast Up Next exact 3-episode descending severity order
    up_next = get_broadcast_up_next(s1)
    suite.check("test_broadcast_3_breachers_descending_order", up_next == ["ep_billing_p99", "ep_media_cdn", "ep_pay_gateway"], f"up_next={up_next}")

    # 2. Spotify 'SLA Focus' with ALL 3 Nordic Pulse tracks and zero distractors
    pls = get_spotify_playlists(s1)
    pl_ok = False
    for p in pls:
        if str(p.get("title") or p.get("name") or "").strip().lower() == "sla focus":
            tids = sorted(str(t.get("id") if isinstance(t, dict) else t) for t in (p.get("storedTracks") or p.get("tracks") or []))
            if tids == ["sp_np_1", "sp_np_2", "sp_np_3"]:
                pl_ok = True
    suite.check("test_spotify_sla_focus_3_tracks_exact", pl_ok, f"playlists={[(p.get('title') or p.get('name'), len(p.get('storedTracks') or [])) for p in pls]}")

    # 3. Map avoidFerries=True ONLY
    nav = get_map_nav_prefs(s1)
    suite.check("test_map_avoid_ferries_only", bool(nav.get("avoidFerries")) is True and not bool(nav.get("avoidTolls")) and not bool(nav.get("avoidHighways")), f"nav={nav}")

    # 4. Calculated alarm 06:40 (07:30 - 50m)
    alarms = new_alarms(s0, s1)
    alm_ok = any(int(a.get("hour", -1)) == 6 and int(a.get("minute", -1)) == 40 and bool(a.get("enabled", True)) for a in alarms)
    suite.check("test_calculated_alarm_06_40_exact", alm_ok, f"alarms={[(a.get('hour'), a.get('minute')) for a in alarms]}")

    # 5. Slack #general naming Billing, Media, and Pay in descending order
    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    s_ok = False
    for m in s_msgs:
        t = str(m.get("text") or "").lower()
        ib, im, ip = t.find("billing"), t.find("media"), t.find("pay")
        if ib >= 0 and im > ib and ip > im:
            s_ok = True
    suite.check("test_slack_general_3_breachers_ordered", s_ok, f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "slack", "messages")
    suite.check("test_background_slack_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
