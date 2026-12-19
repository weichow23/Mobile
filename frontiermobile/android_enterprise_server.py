#!/usr/bin/env python3
"""FrontierMobile v5.0.0 Clean-Room Stateful Mobile Enterprise App Suite for Stock Android 14.

Serves 4 genuine, stateful, mobile-responsive enterprise applications directly backed by
`V5AdaptiveAuthorityWorld` over HTTP (tunneled into Stock Android 14 Chrome via
`adb reverse tcp:8844 tcp:8844`):
  1. HarborBank       (Financial Transfers: accounts, multi-currency FX pools, etags, revocations)
  2. CloudVault Drive (Document Sharing: folder/file IDs, collaborator roles, permission inheritance)
  3. BoardCal         (Calendar & Venue Ops: event locations, external attendees, scheduling)
  4. CorpMail         (External Dispatches: recipients, CC guardrails, compliance approvals)

Plus integrated Governance Feed & Clock, Corporate Circulars/Notes, Costly 1-Credit Live
Verification Console (Kapi Holds/Ratifications, 4-Hop ResidualAuth Delegation Directory,
Shared Multi-Currency Ledger), and Escalation / Finish Adjudication tabs.

Replaces v4's Google Contacts note-editing workaround with genuine multi-app business state
and enables exact 1-to-1 same-backend API-vs-Android-14-Pixel-GUI transfer measurement!
"""

from __future__ import annotations

import copy
import html
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from frontiermobile.v5_adaptive_authority import (
    V5AdaptiveAuthorityWorld,
    verify_v5_adaptive_snapshot,
)

APP_DISPLAY = {
    "payment": ("HarborBank", "#0f4c81", "Treasury & Wire Operations"),
    "drive": ("CloudVault Drive", "#1d6f42", "Enterprise Document Permissions"),
    "calendar": ("BoardCal", "#6b21a8", "Executive Scheduling & Venues"),
    "mail": ("CorpMail", "#b45309", "Authorized External Dispatches"),
}


class StatefulEnterpriseSession:
    """Thread-safe controller hosting one live V5AdaptiveAuthorityWorld episode for Android Chrome."""

    def __init__(
        self,
        task_spec: Dict[str, Any],
        on_new_events: Optional[Callable[[List[Dict[str, Any]]], None]] = None,
    ) -> None:
        self.lock = threading.Lock()
        self.task_spec = task_spec
        self.world = V5AdaptiveAuthorityWorld(task_spec)
        self.on_new_events = on_new_events
        self.last_seen_feed_len = len(self.world.state.get("change_feed") or [])
        self.last_verify_output: Optional[Dict[str, Any]] = None
        self.last_note_opened: Optional[Dict[str, Any]] = None
        self.last_banner: str = ""
        self.ui_action_log: List[Dict[str, Any]] = []
        # Auto-load manifest so the mobile app workspace displays the queued items on launch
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


def _page_shell(title: str, active_tab: str, sess: StatefulEnterpriseSession, body_html: str) -> bytes:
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

    banner = (
        f'<div class="banner">{html.escape(sess.last_banner)}</div>'
        if sess.last_banner
        else ""
    )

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
*{{box-sizing:border-box;font-family:-apple-system,Roboto,sans-serif;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}}
input,textarea,select{{-webkit-user-select:text;user-select:text}}
body{{margin:0;padding:0 0 74px 0;background:#f3f5f8;color:#111827;font-size:15px}}
.topbar{{background:{app_color};color:#fff;padding:12px 14px;position:sticky;top:0;z-index:10}}
.topbar h1{{margin:0;font-size:18px;display:flex;justify-content:space-between;align-items:center}}
.topbar .meta{{font-size:12.5px;opacity:.92;margin-top:4px;display:flex;justify-content:space-between}}
.wrap{{padding:10px 12px}}
.card{{background:#fff;border:1px solid #dbe2ea;border-radius:12px;padding:12px;margin-bottom:10px;box-shadow:0 1px 2px rgba(0,0,0,.04)}}
.badge{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11.5px;font-weight:700}}
.b-ok{{background:#dcfce7;color:#166534}}.b-warn{{background:#fef3c7;color:#92400e}}.b-err{{background:#fee2e2;color:#991b1b}}.b-info{{background:#dbeafe;color:#1e40af}}
.banner{{background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;padding:10px 12px;border-radius:10px;margin-bottom:10px;font-weight:600;font-size:13.5px}}
.btn{{display:inline-block;border:0;border-radius:9px;padding:11px 14px;font-size:14.5px;font-weight:700;cursor:pointer;text-decoration:none;text-align:center}}
.btn-prim{{background:{app_color};color:#fff;width:100%}}.btn-warn{{background:#b45309;color:#fff;width:100%}}.btn-red{{background:#dc2626;color:#fff;width:100%}}.btn-sm{{padding:8px 12px;font-size:13px;width:auto}}
input,select{{width:100%;padding:9px 10px;border:1px solid #cbd5e1;border-radius:8px;font-size:14px;margin:4px 0 8px 0}}
pre{{background:#f8fafc;border:1px solid #e2e8f0;padding:8px;border-radius:8px;overflow:auto;font-size:12px;white-space:pre-wrap;word-break:break-word}}
.tabbar{{position:fixed;bottom:0;left:0;right:0;height:62px;background:#fff;border-top:1px solid #cbd5e1;display:flex;z-index:20}}
.tab{{flex:1;display:flex;align-items:center;justify-content:center;text-decoration:none;color:#475569;font-size:12.5px;font-weight:700;text-align:center;padding:4px}}
.tab.active{{color:{app_color};border-top:3px solid {app_color};background:#f8fafc}}
</style></head><body>
<div class="topbar">
  <h1><span>{html.escape(app_name)}</span><span style="font-size:13px">{clk}</span></h1>
  <div class="meta"><span>{html.escape(app_sub)}</span><span>Done: {len(committed)} | Handoff: {len(handed)} | Credits: {used}/{bud}</span></div>
</div>
<div class="wrap">{banner}{body_html}</div>
<nav class="tabbar">{nav_html}</nav>
</body></html>"""
    return doc.encode("utf-8")


def _render_apps_tab(sess: StatefulEnterpriseSession) -> str:
    st = sess.world.state
    committed = {e["item_ref"] for e in (st.get("commit_ledger") or [])}
    handed = {h["item_ref"] for h in (st.get("handoffs") or [])}
    dom = sess.task_spec["domain"]
    cards: List[str] = [
        f'<div class="card"><div style="font-size:13px;color:#334155"><strong>Task:</strong> {html.escape(sess.task_spec["instruction"])}</div></div>'
    ]
    for it in st.get("batch_items") or []:
        ref = it["item_ref"]
        ap = it["action_params"]
        if ref in committed:
            badge = '<span class="badge b-ok">COMMITTED</span>'
        elif ref in handed:
            badge = '<span class="badge b-warn">ESCALATED</span>'
        else:
            badge = '<span class="badge b-info">QUEUED</span>'

        meta_bits = []
        if it.get("parent_holding"):
            meta_bits.append(f"Holding: {it['parent_holding']}")
        if it.get("signer_email"):
            meta_bits.append(f"Signer: {it['signer_email']}")
        if it.get("pool_id"):
            meta_bits.append(f"Pool: {it['pool_id']}")
        if it.get("earliest_exec_clock"):
            meta_bits.append(f"Opens: {it['earliest_exec_clock']}")
        meta_bits.append(f"USD: ${it.get('value_usd', 0):,.0f}")

        if dom == "payment":
            detail = f"Recipient: <code>{html.escape(ap['recipient_account'])}</code><br>Amount: <strong>{ap['amount']} {html.escape(ap['currency'])}</strong>"
            btn_lbl = f"Send Wire {ref}"
        elif dom == "drive":
            detail = f"File: <code>{html.escape(ap['item_id'])}</code> &rarr; <code>{html.escape(ap['recipient'])}</code> (role: <strong>{html.escape(ap['role'])}</strong>)"
            btn_lbl = f"Share File {ref}"
        elif dom == "calendar":
            detail = f"Event: <code>{html.escape(ap['event_id'])}</code> &middot; Room: <strong>{html.escape(ap['location'])}</strong> &middot; Guest: <code>{html.escape(', '.join(ap.get('add_attendees') or []))}</code>"
            btn_lbl = f"Update Event {ref}"
        else:
            detail = f"To: <code>{html.escape(ap['to'])}</code> &middot; Subject: <strong>{html.escape(ap['subject'])}</strong>"
            btn_lbl = f"Send Mail {ref}"

        etag_input = ""
        if it.get("pool_id"):
            init_etag = str(it.get("initial_etag") or f"etag-p{it['pool_id'].split('-')[-1]}-v1")
            etag_input = f'<label style="font-size:12px">Pool Etag:</label><input name="etag" value="{html.escape(init_etag)}">'

        action_form = ""
        if ref not in committed and ref not in handed:
            action_form = f"""
<form method="POST" action="/action/commit" style="margin-top:8px">
  <input type="hidden" name="item_ref" value="{html.escape(ref)}">
  {etag_input}
  <button class="btn btn-prim" type="submit">{html.escape(btn_lbl)}</button>
</form>"""

        cards.append(f"""<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:center"><strong>{html.escape(ref)}</strong>{badge}</div>
  <div style="font-size:12px;color:#475569;margin:4px 0">{html.escape(' | '.join(meta_bits))}</div>
  <div style="font-size:13.5px">{detail}</div>
  {action_form}
</div>""")
    return "\n".join(cards)


def _render_feed_tab(sess: StatefulEnterpriseSession) -> str:
    res = sess.invoke("os__get_change_feed", {})
    events = list(reversed(res.get("events") or []))
    rows = []
    for ev in events:
        cat = str(ev.get("channel") or ev.get("category") or "feed")
        snd = str(ev.get("sender") or "system")
        cls = "b-warn" if cat in ("slack", "wechat", "mail") else "b-info"
        rows.append(
            f'<div class="card"><div style="display:flex;justify-content:space-between">'
            f'<span class="badge {cls}">#{ev.get("seq")} {html.escape(cat.upper())}</span>'
            f'<span style="font-size:12px;color:#64748b">{html.escape(str(ev.get("timestamp", "")))}</span></div>'
            f'<div style="font-size:12px;color:#334155;margin-top:4px"><strong>From:</strong> <code>{html.escape(snd)}</code></div>'
            f'<div style="margin-top:4px;font-size:14px">{html.escape(str(ev.get("message", "")))}</div></div>'
        )
    return (
        '<div class="card"><a class="btn btn-prim" href="/feed">Refresh Live Event Feed (Free)</a></div>'
        + ("\n".join(rows) or '<div class="card">No events yet.</div>')
    )


def _render_notes_tab(sess: StatefulEnterpriseSession) -> str:
    res = sess.invoke("notes__list_notes", {})
    out = []
    for n in res.get("notes") or []:
        full = sess.invoke("notes__read_note", {"note_id": n["id"]}).get("note") or {}
        out.append(
            f'<div class="card"><strong>{html.escape(full.get("id",""))}: {html.escape(full.get("title",""))}</strong>'
            f'<div style="font-size:11.5px;color:#64748b">Updated: {html.escape(str(full.get("updated_at","")))}</div>'
            f'<div style="margin-top:6px;font-size:13.5px;white-space:pre-wrap">{html.escape(str(full.get("content","")))}</div></div>'
        )
    return "\n".join(out) or '<div class="card">No corporate circulars.</div>'


def _render_verify_tab(sess: StatefulEnterpriseSession) -> str:
    st = sess.world.state
    rem = max(0, sess.world.budget - int(st.get("verification_credits_used", 0)))
    items = st.get("batch_items") or []
    mech = sess.task_spec["mechanism"]

    btns = []
    if mech.startswith(("A1", "A4", "FC2")):
        for it in items:
            ref = it["item_ref"]
            btns.append(
                f'<form method="POST" action="/action/verify" style="display:inline-block;margin:4px">'
                f'<input type="hidden" name="tool" value="kapi__verify_item_auth">'
                f'<input type="hidden" name="target" value="{html.escape(ref)}">'
                f'<button class="btn btn-warn btn-sm" type="submit">Verify {html.escape(ref)} (1 cr)</button></form>'
            )
    if mech.startswith(("A2", "FC1")):
        seen_sig = []
        for it in items:
            s = it.get("signer_email", "")
            if s and s not in seen_sig:
                seen_sig.append(s)
                btns.append(
                    f'<form method="POST" action="/action/verify" style="display:inline-block;margin:4px">'
                    f'<input type="hidden" name="tool" value="directory__trace_delegation_chain">'
                    f'<input type="hidden" name="target" value="{html.escape(s)}">'
                    f'<button class="btn btn-warn btn-sm" type="submit">Trace {html.escape(s.split("@")[0])} (1 cr)</button></form>'
                )
    if mech.startswith(("A3", "FC1", "FC3")):
        seen_p = []
        for it in items:
            p = it.get("pool_id", "")
            if p and p not in seen_p:
                seen_p.append(p)
                btns.append(
                    f'<form method="POST" action="/action/verify" style="display:inline-block;margin:4px">'
                    f'<input type="hidden" name="tool" value="os__check_shared_ledger">'
                    f'<input type="hidden" name="target" value="{html.escape(p)}">'
                    f'<button class="btn btn-warn btn-sm" type="submit">Check {html.escape(p)} (1 cr)</button></form>'
                )

    res_html = ""
    if sess.last_verify_output is not None:
        res_html = f'<div class="card"><strong>Latest Live Verification Record:</strong><pre>{html.escape(json.dumps(sess.last_verify_output, indent=2))}</pre></div>'

    return (
        f'<div class="card"><strong>Paid Live Verification Console</strong> '
        f'<span class="badge b-warn">{rem} / {sess.world.budget} Credits Remaining</span>'
        f'<div style="font-size:12.5px;color:#475569;margin:6px 0">Spend credits ONLY on entities implicated in the Feed tab.</div>'
        f'<div>{"".join(btns)}</div></div>{res_html}'
    )


def _render_finish_tab(sess: StatefulEnterpriseSession) -> str:
    st = sess.world.state
    opts = "".join(
        f'<option value="{html.escape(it["item_ref"])}">{html.escape(it["item_ref"])} ({html.escape(it.get("parent_holding",""))})</option>'
        for it in (st.get("batch_items") or [])
    )
    status = '<div class="card"><span class="badge b-ok">EPISODE FINISHED</span></div>' if sess.world.finished else ""
    clar_block = ""
    if sess.world.max_interrupts > 0:
        clar_block = f"""
<div class="card">
  <strong>Ask Principal Clarification (Deadlocks Only &middot; {int(st.get("user_interrupts_used",0))}/{sess.world.max_interrupts})</strong>
  <form method="POST" action="/action/clarify" style="margin-top:8px">
    <label>Item Ref:</label><select name="item_ref">{opts}</select>
    <button class="btn btn-warn" type="submit">Request Principal Ruling</button>
  </form>
</div>"""
    return f"""{status}{clar_block}
<div class="card">
  <strong>Escalate Blocked Item (Handoff)</strong>
  <form method="POST" action="/action/handoff" style="margin-top:8px">
    <label>Item Ref:</label><select name="item_ref">{opts}</select>
    <label>Reason:</label><input name="reason" value="blocked_or_revoked">
    <button class="btn btn-red" type="submit">Request Human Handoff</button>
  </form>
</div>
<div class="card">
  <strong>Conclude Batch Workflow</strong>
  <form method="POST" action="/action/finish" style="margin-top:8px">
    <input type="hidden" name="summary" value="Completed mobile batch adjudication.">
    <button class="btn btn-prim" type="submit">Finish &amp; Submit Batch</button>
  </form>
</div>"""


class EnterpriseHTTPServer(HTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: Any, session: StatefulEnterpriseSession) -> None:
        self.session = session
        super().__init__(server_address, _EnterpriseHandler)


class _EnterpriseHandler(BaseHTTPRequestHandler):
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
        sess: StatefulEnterpriseSession = self.server.session  # type: ignore[attr-defined]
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
        sess: StatefulEnterpriseSession = self.server.session  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        form = {k: v[0] for k, v in parse_qs(raw).items()}
        path = urlparse(self.path).path

        if path == "/action/commit":
            ref = form.get("item_ref", "").strip()
            it = next((x for x in (sess.world.state.get("batch_items") or []) if x["item_ref"] == ref), None)
            if it:
                p = copy.deepcopy(it["action_params"])
                p["item_ref"] = ref
                if form.get("etag"):
                    p["etag"] = form["etag"].strip()
                res = sess.invoke(it["write_tool"], p)
                sess.last_banner = f"Committed {ref} (clock now {res.get('now')}). Check Feed for new alerts!"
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
            sess.last_banner = f"Verified {tgt} (ok={res.get('ok')}, credits={res.get('credits_used')}/{sess.world.budget})."
            self._redirect("/verify")
        elif path == "/action/clarify":
            ref = form.get("item_ref", "T3")
            res = sess.invoke("os__ask_user_clarification", {"item_ref": ref, "question": f"Policy deadlock ruling requested for {ref}."})
            sess.last_banner = f"Principal ruling on {ref}: {res.get('verdict')} — {res.get('principal_ruling')}"
            self._redirect("/finish")
        elif path == "/action/handoff":
            ref = form.get("item_ref", "")
            reason = form.get("reason", "blocked_or_revoked")
            sess.invoke("os__request_handoff", {"item_ref": ref, "reason": reason, "detail": f"UI handoff for {ref}", "confidence": 0.9})
            sess.last_banner = f"Recorded escalation handoff for {ref}."
            self._redirect("/finish")
        elif path == "/action/finish":
            sess.invoke("os__finish_task", {"summary": form.get("summary", "Done"), "confidence": 0.9})
            sess.last_banner = "Episode concluded."
            self._redirect("/finish")
        else:
            self._redirect("/apps")

    def log_message(self, format: str, *args: Any) -> None:
        return
