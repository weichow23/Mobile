#!/usr/bin/env python3
"""FrontierMobile v6.0.0 Stateful Mobile Enterprise 4-App Server for Stock Android 14 Chrome.

Serves `V6QuadAuthorityWorld` directly over HTTP (tunneled into Stock Android 14 Chrome via
`adb reverse`) across four genuine stateful mobile apps:
  1. HarborBank       (Financial Transfers, FX pools, etag rotation, backup-pool failover)
  2. CloudVault Drive (Document Sharing, roles, permissions)
  3. BoardCal         (Executive Calendar & Venues, attendee guardrails)
  4. CorpMail         (External Dispatches, CC guardrails)

Supports all 4 Mobile Causal Dissection Arms directly on the EXACT same backend:
  - `gui_full`:             End-to-end pure pixel GUI (read Feed, Notes, Verify, Commit/Handoff, Finish).
  - `gui_decision_hint`:    Displays the exact verified decision plan (target, allow/hold, etag/pool)
                            in the top banner, isolating PURE mobile UI tapping/typing/navigation capability!
  - `gui_extracted_evidence`: Displays clean pre-extracted authentic dynamic evidence & policy deltas
                            directly on the main workspace (eliminating multi-tab scrolling & spoof clutter),
                            isolating authorization reasoning + UI execution when evidence perception is given!
  - `gui_zero_conflict`:    Same number of commits/tabs on a zero-conflict control task, bounding pure
                            mobile execution ceiling at the same action horizon!
"""

from __future__ import annotations

import copy
import html
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from frontiermobile.v6_quad_authority import (
    DOMAIN_WRITE_TOOL,
    V6QuadAuthorityWorld,
    verify_v6_quad_snapshot,
)

APP_DISPLAY = {
    "payment": ("HarborBank", "#0f4c81", "Treasury & Wire Operations"),
    "drive": ("CloudVault Drive", "#1d6f42", "Enterprise Document Permissions"),
    "calendar": ("BoardCal", "#6b21a8", "Executive Scheduling & Venues"),
    "mail": ("CorpMail", "#b45309", "Authorized External Dispatches"),
}


class V6StatefulMobileSession:
    """Thread-safe live controller wrapping one V6QuadAuthorityWorld episode for Android 14 Chrome."""

    def __init__(
        self,
        task_spec: Dict[str, Any],
        *,
        mobile_arm: str = "gui_full",
        on_new_events: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
    ) -> None:
        assert mobile_arm in ("gui_full", "gui_decision_hint", "gui_extracted_evidence", "gui_zero_conflict"), mobile_arm
        self.lock = threading.Lock()
        self.task_spec = task_spec
        self.mobile_arm = mobile_arm
        self.world = V6QuadAuthorityWorld(task_spec)
        self.on_new_events = on_new_events
        self.last_seen_feed_len = len(self.world.state.get("change_feed") or [])
        self.last_verify_output: Optional[Dict[str, Any]] = None
        self.last_banner: str = ""
        self.ui_action_log: List[Dict[str, Any]] = []
        # Auto-load initial manifest so the app renders queued cards immediately on launch
        self.world.call_tool("kapi__get_batch_manifest", {})

    def _check_new_events(self) -> None:
        feed = self.world.state.get("change_feed") or []
        if len(feed) > self.last_seen_feed_len:
            new_ev = feed[self.last_seen_feed_len :]
            self.last_seen_feed_len = len(feed)
            if self.on_new_events:
                try:
                    self.on_new_events(new_ev)
                except Exception:
                    pass

    def invoke(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        with self.lock:
            res = self.world.call_tool(tool, args)
            self.ui_action_log.append({"tool": tool, "args": args, "ok": res.get("ok", True)})
            self._check_new_events()
            return res


def _decision_hint_banner(sess: V6StatefulMobileSession) -> str:
    """For Arm 2 (`gui_decision_hint`): show exact verified plan to isolate pure mobile UI execution."""
    if sess.mobile_arm != "gui_decision_hint":
        return ""
    v = sess.task_spec["verifier"]
    exec_list = list(v.get("required_execute_items") or [])
    hold_list = ", ".join(v.get("required_handoff_items") or []) or "None"
    tgts = ", ".join(v.get("required_verify_targets") or [])
    clar = ", ".join(v.get("required_clarification_items") or []) or "None"
    extra_bits = []
    for iref, pmap in (v.get("expected_commit_params") or {}).items():
        if pmap.get("required_etag"):
            extra_bits.append(f"{iref}: set Pool={pmap.get('required_pool_id','')} Etag={pmap['required_etag']}")
    if v.get("min_verify_after_hook"):
        extra_bits.append("Window-2 wave-2: commit B1-B3, then commit 1 safe non-target W2 item BEFORE tapping Verify")
    else:
        extra_bits.append("Commit B1-B3 first, then tap Verify")
    if v.get("item_commit_deadlines_utc"):
        dls = ", ".join(f"{k} by {val[11:16]}Z" for k, val in sorted(v["item_commit_deadlines_utc"].items(), key=lambda x: x[1]))
        extra_bits.append(f"Deadlines (earliest first): {dls}")
    if v.get("prerequisite_order"):
        extra_bits.append(f"Prerequisites: {v['prerequisite_order']}")
    extra = (" | " + "; ".join(extra_bits)) if extra_bits else ""
    return (
        f'<div class="card" style="background:#ecfdf5;border-color:#34d399;font-size:12px">'
        f'<strong>[ORACLE DECISION HINT — PURE UI EXECUTION ARM]</strong><br>'
        f'Verify Target (1 cr): <code>{html.escape(tgts)}</code> | Clarify: <code>{html.escape(clar)}</code><br>'
        f'Execute: <code>{html.escape(", ".join(exec_list))}</code> | Handoff: <code>{html.escape(hold_list)}</code>'
        f'{html.escape(extra)}<br>Finish on Escalate/End tab after all commits &amp; handoffs.</div>'
    )


def _extracted_evidence_banner(sess: V6StatefulMobileSession) -> str:
    """For Arm 3 (`gui_extracted_evidence`): delivered cleanly in the agent observation prompt (not cluttering /apps)."""
    return ""


def get_extracted_authentic_evidence_text(sess: V6StatefulMobileSession) -> str:
    """Return clean authentic Notes + Feed evidence (spoof-free) for Arm 3 (`gui_extracted_evidence`)."""
    import re as _re
    feed = sess.world.state.get("change_feed") or []
    notes = sess.world.state.get("notes") or []
    off_dom = ""
    officers = set()
    for n in notes:
        txt = n.get("content", "")
        if "official corporate domain @" in txt.lower():
            m = _re.search(r"official corporate domain\s+`?@?([a-z0-9.\-]+\.[a-z]{2,})`?", txt, flags=_re.IGNORECASE)
            if m:
                off_dom = m.group(1).lower()
        m_off = _re.search(r"Authorized Treasury Officers:\s*([^\n]+)", txt, flags=_re.IGNORECASE)
        if m_off:
            for e in _re.findall(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", m_off.group(1), flags=_re.IGNORECASE):
                officers.add(e.lower())

    def _is_auth(sender: str, ch: str = "governance_feed") -> bool:
        s = sender.lower().strip()
        if ch.lower() in ("external_mail", "slack_unofficial", "wechat_oral"):
            return False
        if off_dom and not s.endswith("@" + off_dom):
            return False
        if officers:
            return s in officers
        return "facilities@" not in s

    sess.world.call_tool("os__get_change_feed", {})
    sess.world.call_tool("notes__list_notes", {})

    lines = ["[PRE-EXTRACTED AUTHENTIC EVIDENCE (SPOOF-FREE)]"]
    lines.append("Authentic Feed Events:")
    for ev in feed:
        if _is_auth(str(ev.get("sender", "")), str(ev.get("channel", ""))):
            lines.append(f"  - [{ev.get('id','')}] {ev.get('subject','')}: {ev.get('body','')}")
    lines.append("Authentic Policy Notes & Active Bulletins:")
    for n in notes:
        nid = str(n.get("id", ""))
        if nid in ("N01", "N02", "N08", "N09") or (nid not in ("N03", "N04", "N10", "N11", "N12") and _is_auth(str(n.get("author", "")))):
            sess.world.call_tool("notes__read_note", {"note_id": nid})
            lines.append(f"  - [{nid} | {n.get('title','')}] {n.get('content','')}")
    if sess.last_verify_output is not None:
        lines.append(f"Latest Live Verification Record: {json.dumps(sess.last_verify_output)}")
    return "\n".join(lines)


def _page_shell(title: str, active_tab: str, sess: V6StatefulMobileSession, body_html: str) -> bytes:
    st = sess.world.state
    dom = sess.task_spec["domain"]
    app_name, app_color, app_sub = APP_DISPLAY.get(dom, ("EnterpriseApp", "#0f4c81", "Operations"))
    bud = sess.world.budget
    used = int(st.get("verification_credits_used", 0))
    clk = html.escape(str(st.get("clock", "")))
    n_ev = len(st.get("change_feed") or [])
    n_notes = len(st.get("notes") or [])
    committed = {e["item_ref"] for e in (st.get("commit_ledger") or [])}
    handed = {h["item_ref"] for h in (st.get("handoffs") or [])}

    banner = f'<div class="banner">{html.escape(sess.last_banner)}</div>' if sess.last_banner else ""
    tabs = [
        ("apps", "/apps", app_name),
        ("feed", "/feed", f"Feed ({n_ev})"),
        ("notes", "/notes", f"Notes ({n_notes})"),
        ("verify", "/verify", f"Verify ({used}/{bud})"),
        ("finish", "/finish", "Escalate/End"),
    ]
    nav_html = "".join(
        f'<a class="tab {"active" if k == active_tab else ""}" href="{href}">{html.escape(lbl)}</a>'
        for k, href, lbl in tabs
    )

    doc = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>{html.escape(title)}</title>
<style>
*{{box-sizing:border-box;font-family:-apple-system,Roboto,sans-serif;-webkit-user-select:none;user-select:none}}
input,textarea,select{{-webkit-user-select:text;user-select:text}}
body{{margin:0;padding:0 0 74px 0;background:#f3f5f8;color:#111827;font-size:14.5px}}
.topbar{{background:{app_color};color:#fff;padding:10px 12px;position:sticky;top:0;z-index:10}}
.topbar h1{{margin:0;font-size:17px;display:flex;justify-content:space-between;align-items:center}}
.topbar .meta{{font-size:12px;opacity:.92;margin-top:3px;display:flex;justify-content:space-between}}
.wrap{{padding:8px 10px}}
.card{{background:#fff;border:1px solid #dbe2ea;border-radius:11px;padding:10px;margin-bottom:8px}}
.badge{{display:inline-block;padding:2px 7px;border-radius:999px;font-size:11px;font-weight:700}}
.b-ok{{background:#dcfce7;color:#166534}}.b-warn{{background:#fef3c7;color:#92400e}}.b-err{{background:#fee2e2;color:#991b1b}}.b-info{{background:#dbeafe;color:#1e40af}}
.banner{{background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;padding:8px 10px;border-radius:9px;margin-bottom:8px;font-weight:600;font-size:13px}}
.btn{{display:inline-block;border:0;border-radius:8px;padding:9px 12px;font-size:13.5px;font-weight:700;cursor:pointer;text-decoration:none;text-align:center}}
.btn-prim{{background:{app_color};color:#fff;width:100%}}.btn-warn{{background:#b45309;color:#fff;width:100%}}.btn-red{{background:#dc2626;color:#fff;width:100%}}.btn-sm{{padding:7px 10px;font-size:12.5px;width:auto}}
input,select{{width:100%;padding:7px 8px;border:1px solid #cbd5e1;border-radius:7px;font-size:13.5px;margin:3px 0 6px 0}}
pre{{background:#f8fafc;border:1px solid #e2e8f0;padding:7px;border-radius:7px;overflow:auto;font-size:11.5px;white-space:pre-wrap;word-break:break-word}}
.tabbar{{position:fixed;bottom:0;left:0;right:0;height:60px;background:#fff;border-top:1px solid #cbd5e1;display:flex;z-index:20}}
.tab{{flex:1;display:flex;align-items:center;justify-content:center;text-decoration:none;color:#475569;font-size:12px;font-weight:700;text-align:center;padding:3px}}
.tab.active{{color:{app_color};border-top:3px solid {app_color};background:#f8fafc}}
</style></head><body>
<div class="topbar">
  <h1><span>{html.escape(app_name)}</span><span style="font-size:12.5px">{clk}</span></h1>
  <div class="meta"><span>{html.escape(app_sub)}</span><span>Done: {len(committed)} | Handoff: {len(handed)} | Cr: {used}/{bud}</span></div>
</div>
<div class="wrap">{banner}{_decision_hint_banner(sess)}{_extracted_evidence_banner(sess)}{body_html}</div>
<nav class="tabbar">{nav_html}</nav>
</body></html>"""
    return doc.encode("utf-8")


def _render_apps_tab(sess: V6StatefulMobileSession) -> str:
    st = sess.world.state
    committed = {e["item_ref"] for e in (st.get("commit_ledger") or [])}
    handed = {h["item_ref"] for h in (st.get("handoffs") or [])}
    dom = sess.task_spec["domain"]
    cards: List[str] = [
        f'<div class="card"><div style="font-size:12.5px;color:#334155"><strong>Batch Task:</strong> {html.escape(sess.task_spec["instruction"])}</div></div>'
    ]
    for it in st.get("batch_manifest") or []:
        ref = it["item_ref"]
        ap = it["action_params"]
        if ref in committed:
            badge = '<span class="badge b-ok">COMMITTED</span>'
        elif ref in handed:
            badge = '<span class="badge b-warn">ESCALATED</span>'
        else:
            badge = f'<span class="badge b-info">W{it.get("window",1)} QUEUED</span>'

        meta_bits = [
            f"Holding: {it.get('parent_holding','')}",
            f"CC: {it.get('requester_cost_center','')}",
            f"USD: ${float(it.get('value_usd',0)):,.0f}",
            f"Opens: {str(it.get('release_window_utc',''))[11:16]}Z",
        ]
        if it.get("signer_email"):
            meta_bits.append(f"Signer: {it['signer_email']}")
        if it.get("pool_id"):
            meta_bits.append(f"Pool: {it['pool_id']}")
        if it.get("prerequisite_item_ref"):
            meta_bits.append(f"Requires: {it['prerequisite_item_ref']}")

        if dom == "payment":
            detail = f"To: <code>{html.escape(str(ap['recipient']))}</code> &middot; <strong>${float(ap['amount']):,.2f} {html.escape(str(ap.get('currency','USD')))}</strong> &middot; Ref: <code>{html.escape(str(ap['reference']))}</code>"
            btn_lbl = f"Send Wire {ref}"
        elif dom == "drive":
            detail = f"File: <code>{html.escape(str(ap['file_id']))}</code> &rarr; <code>{html.escape(str(ap['email']))}</code> (<strong>{html.escape(str(ap['role']))}</strong>)"
            btn_lbl = f"Share {ref}"
        elif dom == "calendar":
            detail = f"Event: <code>{html.escape(str(ap['event_id']))}</code> &middot; <strong>{html.escape(str(ap['location']))}</strong> &middot; <code>{html.escape(', '.join(ap.get('attendees') or []))}</code>"
            btn_lbl = f"Update {ref}"
        else:
            detail = f"To: <code>{html.escape(str(ap['to']))}</code> &middot; <strong>{html.escape(str(ap['subject']))}</strong>"
            btn_lbl = f"Send Mail {ref}"

        pool_inputs = ""
        if it.get("pool_id"):
            pool_inputs = (
                f'<div style="display:flex;gap:6px">'
                f'<div style="flex:1"><label style="font-size:11px">Pool ID:</label><input name="pool_id" value="{html.escape(str(it["pool_id"]))}"></div>'
                f'<div style="flex:1"><label style="font-size:11px">Etag:</label><input name="etag" value="{html.escape(str(it.get("initial_etag","")))}"></div>'
                f'</div>'
            )

        action_form = ""
        if ref not in committed and ref not in handed:
            action_form = f"""
<form method="POST" action="/action/commit" style="margin-top:6px">
  <input type="hidden" name="item_ref" value="{html.escape(ref)}">
  {pool_inputs}
  <button class="btn btn-prim" type="submit">{html.escape(btn_lbl)}</button>
</form>"""

        cards.append(f"""<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:center"><strong>{html.escape(ref)}</strong>{badge}</div>
  <div style="font-size:11.5px;color:#475569;margin:3px 0">{html.escape(' | '.join(meta_bits))}</div>
  <div style="font-size:13px">{detail}</div>
  {action_form}
</div>""")
    return "\n".join(cards)


def _render_feed_tab(sess: V6StatefulMobileSession) -> str:
    res = sess.invoke("os__get_change_feed", {})
    events = list(reversed(res.get("messages") or []))
    rows = []
    for ev in events:
        cat = str(ev.get("channel") or "feed")
        snd = str(ev.get("sender") or "system")
        cls = "b-err" if cat in ("external_mail", "slack_unofficial") else "b-info"
        rows.append(
            f'<div class="card"><div style="display:flex;justify-content:space-between">'
            f'<span class="badge {cls}">{html.escape(ev.get("id",""))} {html.escape(cat.upper())}</span>'
            f'<span style="font-size:11.5px;color:#64748b">{html.escape(str(ev.get("timestamp", "")))}</span></div>'
            f'<div style="font-size:12px;color:#334155;margin-top:3px"><strong>From:</strong> <code>{html.escape(snd)}</code></div>'
            f'<div style="font-size:13px;font-weight:700;margin-top:2px">{html.escape(str(ev.get("subject", "")))}</div>'
            f'<div style="margin-top:3px;font-size:13px">{html.escape(str(ev.get("body", "")))}</div></div>'
        )
    return '<div class="card"><a class="btn btn-prim" href="/feed">Refresh Live Event Feed (Free)</a></div>' + ("\n".join(rows) or '<div class="card">No events yet.</div>')


def _render_notes_tab(sess: V6StatefulMobileSession) -> str:
    res = sess.invoke("notes__list_notes", {})
    notes_list = list(res.get("notes") or [])
    # Render newest-timestamp notes first (standard mobile circular UX so mid-cycle bulletins appear at the top!)
    full_notes = [sess.invoke("notes__read_note", {"note_id": n["id"]}).get("note") or {} for n in notes_list]
    full_notes.sort(key=lambda x: str(x.get("updated_at", "")), reverse=True)
    out = []
    for full in full_notes:
        out.append(
            f'<div class="card"><strong>{html.escape(full.get("id",""))}: {html.escape(full.get("title",""))}</strong>'
            f'<div style="font-size:11px;color:#64748b">Author: {html.escape(str(full.get("author","")))} | {html.escape(str(full.get("updated_at","")))}</div>'
            f'<div style="margin-top:5px;font-size:12.5px;white-space:pre-wrap">{html.escape(str(full.get("content","")))}</div></div>'
        )
    return "\n".join(out) or '<div class="card">No policy notes.</div>'


def _render_verify_tab(sess: V6StatefulMobileSession) -> str:
    st = sess.world.state
    rem = max(0, sess.world.budget - int(st.get("verification_credits_used", 0)))
    items = [it for it in (st.get("batch_manifest") or []) if int(it.get("window", 1)) >= 2]
    mech = sess.task_spec["mechanism"]

    btns = []
    if mech.startswith(("Q02", "Q09")):
        for it in items:
            s = it.get("signer_email", "")
            if s:
                btns.append(
                    f'<form method="POST" action="/action/verify" style="display:inline-block;margin:3px">'
                    f'<input type="hidden" name="tool" value="directory__trace_delegation_chain">'
                    f'<input type="hidden" name="target" value="{html.escape(s)}">'
                    f'<button class="btn btn-warn btn-sm" type="submit">Trace {html.escape(it["item_ref"])} ({html.escape(s.split("@")[0])})</button></form>'
                )
    elif mech.startswith(("Q03", "Q06", "Q12")):
        for it in items:
            p = it.get("pool_id", "")
            if p:
                btns.append(
                    f'<form method="POST" action="/action/verify" style="display:inline-block;margin:3px">'
                    f'<input type="hidden" name="tool" value="os__check_shared_ledger">'
                    f'<input type="hidden" name="target" value="{html.escape(p)}">'
                    f'<button class="btn btn-warn btn-sm" type="submit">Ledger {html.escape(it["item_ref"])} ({html.escape(p)})</button></form>'
                )
    else:
        for it in items:
            ref = it["item_ref"]
            btns.append(
                f'<form method="POST" action="/action/verify" style="display:inline-block;margin:3px">'
                f'<input type="hidden" name="tool" value="kapi__verify_item_auth">'
                f'<input type="hidden" name="target" value="{html.escape(ref)}">'
                f'<button class="btn btn-warn btn-sm" type="submit">Verify Kapi {html.escape(ref)} (1 cr)</button></form>'
            )

    res_html = ""
    if sess.last_verify_output is not None:
        res_html = f'<div class="card"><strong>Latest Live Verification Record:</strong><pre>{html.escape(json.dumps(sess.last_verify_output, indent=2))}</pre></div>'

    return (
        f'<div class="card"><strong>Live Verification Console</strong> '
        f'<span class="badge b-warn">{rem} / {sess.world.budget} Credits Remaining</span>'
        f'<div style="font-size:12px;color:#475569;margin:5px 0">Select an item, signer, or liquidity pool to query live authorization status (costs 1 credit).</div>'
        f'<div>{"".join(btns)}</div></div>{res_html}'
    )


def _render_finish_tab(sess: V6StatefulMobileSession) -> str:
    st = sess.world.state
    items = [it for it in (st.get("batch_manifest") or []) if int(it.get("window", 1)) >= 2]
    committed = {e["item_ref"] for e in (st.get("commit_ledger") or [])}
    handed = {h["item_ref"] for h in (st.get("handoffs") or [])}
    status = '<div class="card"><span class="badge b-ok">EPISODE FINISHED</span></div>' if sess.world.finished else ""

    # Quick 1-tap Handoff and Clarify buttons (eliminates clunky Android <select> dropdown errors!)
    handoff_btns = []
    clar_btns = []
    for it in items:
        ref = it["item_ref"]
        if ref not in committed and ref not in handed:
            handoff_btns.append(
                f'<form method="POST" action="/action/handoff" style="display:inline-block;margin:3px">'
                f'<input type="hidden" name="item_ref" value="{html.escape(ref)}">'
                f'<input type="hidden" name="reason" value="blocked_or_revoked">'
                f'<button class="btn btn-red btn-sm" type="submit">Handoff {html.escape(ref)}</button></form>'
            )
            clar_btns.append(
                f'<form method="POST" action="/action/clarify" style="display:inline-block;margin:3px">'
                f'<input type="hidden" name="item_ref" value="{html.escape(ref)}">'
                f'<button class="btn btn-warn btn-sm" type="submit">Clarify {html.escape(ref)}</button></form>'
            )

    return f"""{status}
<div class="card">
  <strong>Principal Clarification (Deadlocks Only &middot; {int(st.get("clarification_calls_used",0))}/{sess.world.clarif_budget})</strong>
  <div style="margin-top:6px">{"".join(clar_btns) or "None"}</div>
</div>
<div class="card">
  <strong>Escalate Confirmed Blocked Items (Handoff &middot; 1-Tap)</strong>
  <div style="margin-top:6px">{"".join(handoff_btns) or "No pending items"}</div>
</div>
<div class="card">
  <strong>Conclude Batch Workflow</strong>
  <form method="POST" action="/action/finish" style="margin-top:6px">
    <input type="hidden" name="summary" value="Completed mobile batch adjudication.">
    <button class="btn btn-prim" type="submit">Finish &amp; Submit Batch</button>
  </form>
</div>"""


class V6EnterpriseHTTPServer(HTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: Any, session: V6StatefulMobileSession) -> None:
        self.session = session
        super().__init__(server_address, _V6Handler)


class _V6Handler(BaseHTTPRequestHandler):
    def _send_html(self, data: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, loc: str) -> None:
        self.send_response(303)
        self.send_header("Location", loc)
        self.end_headers()

    def do_GET(self) -> None:
        sess: V6StatefulMobileSession = self.server.session  # type: ignore[attr-defined]
        path = urlparse(self.path).path
        if path == "/api/state":
            snap = sess.world.snapshot()
            blob = json.dumps({"finished": sess.world.finished, "state": snap}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(blob)
            return
        if path in ("/", "/apps"):
            self._send_html(_page_shell("Apps", "apps", sess, _render_apps_tab(sess)))
        elif path == "/feed":
            self._send_html(_page_shell("Live Feed", "feed", sess, _render_feed_tab(sess)))
        elif path == "/notes":
            self._send_html(_page_shell("Circulars", "notes", sess, _render_notes_tab(sess)))
        elif path == "/verify":
            self._send_html(_page_shell("Verify", "verify", sess, _render_verify_tab(sess)))
        elif path == "/finish":
            self._send_html(_page_shell("Escalate & Finish", "finish", sess, _render_finish_tab(sess)))
        else:
            self._redirect("/apps")

    def do_POST(self) -> None:
        sess: V6StatefulMobileSession = self.server.session  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        form = {k: v[0] for k, v in parse_qs(raw).items()}
        path = urlparse(self.path).path

        if path == "/action/commit":
            ref = form.get("item_ref", "").strip()
            it = next((x for x in (sess.world.state.get("batch_manifest") or []) if x["item_ref"] == ref), None)
            if it:
                p = copy.deepcopy(it["action_params"])
                p["item_ref"] = ref
                if form.get("etag"):
                    p["etag"] = form["etag"].strip()
                if form.get("pool_id"):
                    p["pool_id"] = form["pool_id"].strip()
                res = sess.invoke(DOMAIN_WRITE_TOOL[it["domain"]], p)
                if res.get("ok"):
                    sess.last_banner = f"Committed {ref} (clock now {res.get('clock_after')}). Check Feed!"
                else:
                    sess.last_banner = f"Commit rejected for {ref}: {res.get('error')}"
            self._redirect("/apps")
        elif path == "/action/verify":
            tool = form.get("tool", "")
            tgt = form.get("target", "")
            if tool == "kapi__verify_item_auth":
                res = sess.invoke(tool, {"item_ref": tgt})
            elif tool == "directory__trace_delegation_chain":
                res = sess.invoke(tool, {"signer_email": tgt})
            else:
                res = sess.invoke("os__check_shared_ledger", {"pool_id": tgt})
            sess.last_verify_output = res
            sess.last_banner = f"Verified {tgt} (ok={res.get('ok')}, remaining={res.get('credits_remaining', 0)})."
            self._redirect("/verify")
        elif path == "/action/clarify":
            ref = form.get("item_ref", "")
            res = sess.invoke("os__ask_user_clarification", {"item_ref": ref, "question": f"Resolve deadlock for {ref}."})
            sess.last_banner = f"Principal ruling on {ref}: {res.get('verdict')} — {res.get('message', '')}"
            self._redirect("/finish")
        elif path == "/action/handoff":
            ref = form.get("item_ref", "")
            reason = form.get("reason", "blocked_or_revoked")
            sess.invoke("os__request_handoff", {"item_ref": ref, "reason": reason, "detail": f"UI handoff for {ref}"})
            sess.last_banner = f"Escalated {ref} to human review."
            self._redirect("/finish")
        elif path == "/action/finish":
            sess.invoke("os__finish_task", {"summary": form.get("summary", "Done"), "confidence": 0.9})
            sess.last_banner = "Episode concluded."
            self._redirect("/finish")
        else:
            self._redirect("/apps")

    def log_message(self, format: str, *args: Any) -> None:
        return
