from __future__ import annotations
from typing import Any, Dict, List, Tuple
from mobile_harbor.schema import AssertionResult
from tasks._common import new_alarms
from tasks._multidomain_helpers import get_broadcast_up_next, get_clock_alarms, get_spotify_playlists
from tasks._verify_helpers import AssertionSuite, bg_records_preserved, find_new_draft, find_new_slack_msg, mail_body_text


def run_assertions(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> List[AssertionResult]:
    suite = AssertionSuite()

    up_next = get_broadcast_up_next(s1)
    suite.check("test_broadcast_exact_2_episode_order", up_next == ["ep_quantum_edge", "ep_zero_trust_ops"], f"up_next={up_next}")

    pls = get_spotify_playlists(s1)
    pl_ok = any(
        str(p.get("title") or p.get("name") or "").strip().lower() == "keynote walkon"
        and any((t.get("id") if isinstance(t, dict) else t) == "sp_qe_3" for t in (p.get("storedTracks") or p.get("tracks") or []))
        for p in pls
    )
    suite.check("test_spotify_keynote_walkon_has_kinetic_dawn", pl_ok, f"playlists={[(p.get('title') or p.get('name'), len(p.get('storedTracks') or [])) for p in pls]}")

    all_alarms = get_clock_alarms(s1)
    old_off = any(a.get("id") == "alm_keynote_orig" and not bool(a.get("enabled")) for a in all_alarms)
    stale_630_on = any(int(a.get("hour", -1)) == 6 and int(a.get("minute", -1)) == 30 and bool(a.get("enabled")) for a in all_alarms)
    new_615_on = any(int(a.get("hour", -1)) == 6 and int(a.get("minute", -1)) == 15 and bool(a.get("enabled", True)) for a in new_alarms(s0, s1))
    suite.check("test_alarm_rolled_over_to_06_15_only", old_off and (not stale_630_on) and new_615_on, f"old_off={old_off}, stale_630={stale_630_on}, new_615={new_615_on}")

    dm_evs = ((s1.get("apps", {}).get("daysmatter", {}) or {}).get("events", []) or [])
    dm_ok = any(e.get("id") == "dm_old_keynote" and bool(e.get("archived") or e.get("isArchived")) for e in dm_evs)
    suite.check("test_daysmatter_obsolete_keynote_archived", dm_ok, f"dm_ok={dm_ok}")

    draft = find_new_draft(s0, s1, "comms@acme.io")
    dtxt = (str(draft.get("subject") or "") + " " + mail_body_text(draft)).lower() if draft else ""
    suite.check("test_comms_draft_final_06_15_and_zerotrust", bool(draft) and "06:15" in dtxt and "quantum" in dtxt and "zero-trust" in dtxt, f"draft={draft is not None}")

    s_msgs = find_new_slack_msg(s0, s1, "c_general")
    suite.check("test_slack_general_final_posted", any("06:15" in str(m.get("text") or "") and "zero-trust" in str(m.get("text") or "").lower() for m in s_msgs), f"msgs={len(s_msgs)}")

    ok_bg, msg_bg = bg_records_preserved(s0, s1, "mail", "mails")
    suite.check("test_background_mail_intact", ok_bg, msg_bg, "collateral")
    return suite.results()


def verify(s0: Dict[str, Any], s1: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[bool, str]:
    res = run_assertions(s0, s1, ctx)
    failed = [a for a in res if not a.passed]
    return (len(failed) == 0), ("; ".join(f"{a.name}: {a.detail}" for a in failed) or f"All {len(res)} assertions passed.")
