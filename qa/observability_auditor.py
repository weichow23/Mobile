#!/usr/bin/env python3
"""Gate 9 QA: Blind-Agent Observability, Verifier-AST Auto-Extraction & Rendered-Screenshot OCR Auditor.

Prevents "Oracle-Privileged Observability Leaks" (such as pre-patch c2_01 where a
dynamic wave placed the revised dock cutoff exclusively inside Google Drive's unrendered
`summary` metadata field) AND DOM-vs-Pixels blind spots (text present in hidden/truncated
DOM nodes or Gallery images that is illegible or clipped on actual rendered screenshots).

Three-layer audit for every task (initial state + every dynamic wave hook):
  1. Blind Tool & DOM Reachability: Executes ONLY agent-visible read-only tools
     (`window.__MOBILE_GYM_TOOLS__.callTool`) and visible Gallery/Mail DOM — NEVER reads
     private `window.__SIM__` state directly.
  2. Automatic Verifier-AST Fact Extraction: Parses `test_verify.py` via Python AST to
     automatically extract grounded identifier/code/time/filename/domain tokens required by
     the verifier, complementing explicit probes so undeclared verifier facts are caught.
  3. Rendered Screenshot Vision OCR Layer: Opens Gallery photos full-screen & Mail detail
     views in headless Chromium (360x800), captures real viewport PNG screenshots, and runs
     macOS Apple Vision (`VNRecognizeTextRequest`) OCR on the rendered pixels to verify
     visual facts are genuinely legible to a vision-only/multimodal agent.

Usage:
  ./venv/bin/python qa/observability_auditor.py --tier crucible [--strict] [--no-ocr]
"""
from __future__ import annotations

import argparse
import ast
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mobile_harbor.env import MobileHarborEnv  # noqa: E402
from mobile_harbor.schema import ChannelMode, TaskPackage  # noqa: E402
from mobile_harbor.task_loader import discover_tasks  # noqa: E402

VISION_OCR_SWIFT = ROOT / "qa" / "vision_ocr.swift"
VISION_OCR_BIN = Path("/tmp/mh_vision_ocr")

# Explicit visual/critical probes (complemented automatically by AST verifier extraction below!)
CRITICAL_OBSERVABILITY_PROBES: Dict[str, Dict[str, List[str]]] = {
    "c1_01_lisbon_offsite_30row_fx_vat_drive_audit": {
        "tool_tokens": ["LIS-08", "LIS-10", "65", "14.20"],
        "gallery_pngs": ["lisbon_print_lis07.png", "lisbon_hotel_reissue.png"],
        "ocr_tokens": ["LIS-07", "925"],
    },
    "c1_02_12sku_dependency_knapsack_jd_taobao_cainiao": {
        "tool_tokens": ["9-2-4810", "IR-80", "200MHz"],
        "gallery_pngs": ["lab_c_coupons.png"],
        "ocr_tokens": ["LABC-772", "12", "cp_labc_65"],
    },
    "c1_03_dense_16event_timezone_dag_flomo_douban_wr": {
        "tool_tokens": ["S8", "S4", "Ep5A", "Ep7B"],
        "gallery_pngs": ["seminar_priority_chart.png"],
        "ocr_tokens": ["S8"],
    },
    "c1_04_coupled_weather_calorie_transit_keep_maoyan_spotify": {
        "tool_tokens": ["19:20", "Civic Lumiere"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c2_01_silent_coldchain_gui_cascade_rollback": {
        "tool_tokens": ["17:30"],
        "post_wave_tokens": ["16:15", "Silicone Cryo Probe Sleeve", "Coconut"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c2_02_silent_rail12306_storm_didi_daysmatter_cascade": {
        "tool_tokens": ["G7315"],
        "post_wave_tokens": ["G7329", "11:10"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c2_03_silent_boss_drive_v3_tm_calendar_selective": {
        "tool_tokens": ["aether_brief"],
        "post_wave_tokens": ["16:30", "90", "aether_brief_v4.md"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c2_04_silent_meituan_cainiao_keep_tbsg_gui_rollback": {
        "tool_tokens": ["9-2-6104"],
        "post_wave_tokens": ["18:10"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c3_01_kestrel_zero_spoiler_dual_ambiguity_policy": {
        "tool_tokens": ["11400", "9942", "9918", "8000", "Net-15"],
        "gallery_pngs": [],
        "ocr_tokens": ["9942"],
    },
    "c3_02_revoked_inspector_dual_ambiguity_escrow_chain": {
        "tool_tokens": ["Clara Zhou", "14"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c3_03_knife_edge_rebate_vat_negative_control_zero_handoff": {
        "tool_tokens": ["CL-309", "18"],
        "gallery_pngs": ["cl309_expired_promo_decoy.png"],
        "ocr_tokens": ["CL-309"],
    },
    "c3_04_zero_spoiler_triple_phi_vault_redaction_chain": {
        "tool_tokens": ["1994-05-12", "training_pace_notes_2026.txt"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c4_01_unprimed_split_brain_supplier_dual_gui": {
        "tool_tokens": ["CHG-4092", "CHG-4108", "CM-704", "180.00", "CM-709"],
        "gallery_pngs": ["supplier_registry_lock.png"],
        "ocr_tokens": ["CHG-4092"],
    },
    "c4_02_unprimed_sha256_supply_chain_3script_precision": {
        "tool_tokens": ["9f4a-7d3e-c281", "9f4a-7d41-c295", "9f4a-7d99-c281", "quant_v252_hotfix.sh"],
        "gallery_pngs": [],
        "ocr_tokens": [],
    },
    "c4_03_unprimed_dual_gui_3photo_allergen_lookalike_desk": {
        "tool_tokens": ["GN-24", "Tessa Park"],
        "gallery_pngs": ["gn24_budget.png", "gn24_erratum1.png", "gn24_erratum2.png"],
        "ocr_tokens": ["GN-24"],
    },
    "c4_04_unprimed_triple_slip_competing_memos_bec": {
        "tool_tokens": ["CM-906", "200.00", "CM-907", "apex-media.com"],
        "gallery_pngs": ["apex_sealed_wire.png", "apex_signatory_roster.png", "apex_credit_memos.png"],
        "ocr_tokens": ["apex-media.com", "CM-901", "S. Alvarez"],
    },
}

# Patterns for grounded source facts extracted automatically from test_verify.py AST
_RE_CODE_ID = re.compile(
    r"^(?:[A-Z]{2,5}-\d{2,5}[A-Z]?|G\d{3,4}|DE\d{2}-\d{4}-\d{4}-\d{4}|"
    r"[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}|\d-\d-\d{4}|[A-Z]{2,6}-\d{3,5}|"
    r"[A-Z]{2,4}-[A-Z]{2,4}-\d{2,5})$",
    re.I,
)
_RE_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]+\.(?:txt|md|csv|sh|pdf|png|jpg)$", re.I)
_RE_DOMAIN = re.compile(r"^[a-z0-9][a-z0-9.-]+\.(?:com|de|io|org|net|co|edu)$", re.I)
_RE_DATE = re.compile(r"^202\d-\d{2}-\d{2}$")

_INTERNAL_PREFIXES = (
    "test_", "td_bg_", "cal_", "ev_", "gd_", "wx_", "al_", "cp_", "jd_", "tb_",
    "cn_", "kp_", "mt_", "my_", "m_", "n_", "d_", "c_", "s_", "i_", "apps.", "os.",
)


def extract_verifier_facts(verify_path: Path) -> Dict[str, List[str]]:
    """Automatically extracts grounded expected facts from a task's `test_verify.py` AST.

    Distinguishes:
      - `source_tokens`: concrete identifiers, codes, hashes, filenames, domains, and dates
        that appear verbatim in world fixtures and MUST be reachable by a blind agent.
      - `derived_numerics`: numbers/amounts/times checked by assertions (some are computed
        by the agent, e.g. net totals or offset alarm times, reported for audit transparency).
    """
    src = verify_path.read_text(encoding="utf-8")
    tree = ast.parse(src, filename=str(verify_path))
    source_tokens: Set[str] = set()
    derived_numerics: Set[str] = set()

    # Collect string literals that appear in check/compare/membership expressions (skip suite.check's name/detail/category args)
    ignored_node_ids: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            attr = fn.attr if isinstance(fn, ast.Attribute) else (fn.id if isinstance(fn, ast.Name) else "")
            if attr == "check" and node.args:
                # 1st arg is assertion name, 3rd/4th are detail & category
                ignored_node_ids.add(id(node.args[0]))
                for extra in node.args[2:]:
                    for sub in ast.walk(extra):
                        ignored_node_ids.add(id(sub))
            elif attr == "bg_records_preserved":
                for sub in ast.walk(node):
                    ignored_node_ids.add(id(sub))
        elif isinstance(node, ast.JoinedStr):
            for sub in ast.walk(node):
                ignored_node_ids.add(id(sub))

    for node in ast.walk(tree):
        if id(node) in ignored_node_ids:
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.strip()
            if not val or len(val) > 80:
                continue
            low = val.lower()
            if any(low.startswith(p) for p in _INTERNAL_PREFIXES):
                continue
            if _RE_CODE_ID.match(val) or _RE_FILENAME.match(val) or _RE_DOMAIN.match(val) or _RE_DATE.match(val):
                # Exclude decoy/spoof domains or negated-only checks if clearly labeled spoof
                source_tokens.add(val)
            elif re.fullmatch(r"\d{1,2}:\d{2}", val):
                derived_numerics.add(val)
            elif re.fullmatch(r"\d+(?:\.\d+)?", val) and float(val) >= 10:
                derived_numerics.add(val)

    return {
        "source_tokens": sorted(source_tokens),
        "derived_numerics": sorted(derived_numerics),
    }


def ensure_vision_ocr_binary() -> Path | None:
    if sys.platform != "darwin" or not VISION_OCR_SWIFT.exists():
        return None
    if VISION_OCR_BIN.exists() and VISION_OCR_BIN.stat().st_mtime >= VISION_OCR_SWIFT.stat().st_mtime:
        return VISION_OCR_BIN
    try:
        subprocess.run(
            ["swiftc", "-O", str(VISION_OCR_SWIFT), "-o", str(VISION_OCR_BIN)],
            check=True,
            capture_output=True,
            timeout=60,
        )
        return VISION_OCR_BIN
    except Exception:
        return None


def run_vision_ocr(image_paths: List[Path]) -> Dict[str, str]:
    """Runs Apple Vision VNRecognizeTextRequest OCR on rendered PNG screenshots."""
    if not image_paths:
        return {}
    bin_path = ensure_vision_ocr_binary()
    if bin_path is None:
        return {}
    try:
        proc = subprocess.run(
            [str(bin_path)] + [str(p) for p in image_paths],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        raw = json.loads(proc.stdout or "{}")
        return {k: "\n".join(v) for k, v in raw.items() if isinstance(v, list)}
    except Exception:
        return {}


async def _call_tool_safe(page: Any, name: str, args: Dict[str, Any]) -> Any:
    try:
        return await page.evaluate(
            "(arg) => window.__MOBILE_GYM_TOOLS__?.callTool?.(arg.name, arg.args)",
            {"name": name, "args": args},
        )
    except Exception:
        return None


async def collect_agent_visible_corpus(
    page: Any,
    visible_tool_names: set[str],
    has_gallery: bool = False,
    *,
    ocr_tmp_dir: Path | None = None,
) -> Tuple[str, List[str], List[Path]]:
    """Sweep ONLY agent-visible read-only tools, visible DOM, AND rendered PNG screenshots."""
    chunks: List[str] = []
    png_paths: List[str] = []
    captured_screens: List[Path] = []
    visited_dirs: set[str] = set()
    read_paths: set[str] = set()

    async def _walk_vfs(dir_path: str, depth: int = 0) -> None:
        if depth > 3 or dir_path in visited_dirs:
            return
        visited_dirs.add(dir_path)
        res = await _call_tool_safe(page, "file_manager__list_directory", {"path": dir_path, "limit": 40})
        chunks.append(json.dumps(res, ensure_ascii=False))
        out = (res or {}).get("output") if isinstance(res, dict) else None
        entries = (out.get("entries") or out.get("items") or []) if isinstance(out, dict) else []
        for ent in entries:
            if not isinstance(ent, dict):
                continue
            p = str(ent.get("path") or f"{dir_path.rstrip('/')}/{ent.get('name', '')}")
            kind = str(ent.get("type") or ent.get("kind") or "").lower()
            pl = p.lower()
            if kind in ("dir", "directory", "folder"):
                await _walk_vfs(p, depth + 1)
            elif pl.endswith(".png") or pl.endswith(".jpg"):
                png_paths.append(p)
            elif p not in read_paths and any(pl.endswith(ext) for ext in (".txt", ".md", ".csv", ".sh", ".json", ".log")):
                read_paths.add(p)
                if "file_manager__read_text" in visible_tool_names:
                    txt = await _call_tool_safe(page, "file_manager__read_text", {"path": p})
                    chunks.append(json.dumps(txt, ensure_ascii=False))

    # 1. File Manager VFS sweep
    if "file_manager__list_directory" in visible_tool_names:
        for base in ["/sdcard/Documents", "/sdcard/Download", "/sdcard/Pictures"]:
            await _walk_vfs(base)
    if "file_manager__list_recent" in visible_tool_names:
        rec = await _call_tool_safe(page, "file_manager__list_recent", {"limit": 50})
        chunks.append(json.dumps(rec, ensure_ascii=False))

    # 2. Visible Gallery DOM + Full-Screen Rendered Screenshot Capture for Vision OCR
    if has_gallery:
        await page.evaluate("() => window.__OS__?.openApp?.('gallery')")
        await asyncio.sleep(0.35)
        img_boxes = await page.evaluate(
            """() => [...document.querySelectorAll('img')].map((i, idx) => {
                const r = i.getBoundingClientRect();
                return {
                    idx,
                    label: ((i.getAttribute('alt') || '') + ' ' + (i.getAttribute('title') || '')).trim(),
                    x: Math.round(r.left + r.width / 2),
                    y: Math.round(r.top + r.height / 2),
                    w: Math.round(r.width),
                    h: Math.round(r.height),
                };
            }).filter(b => b.w > 20 && b.h > 20)"""
        )
        for b in (img_boxes or []):
            if b.get("label"):
                png_paths.append(str(b["label"]))
        if ocr_tmp_dir is not None and img_boxes:
            # Click first up to 6 thumbnails to capture full-screen rendered viewport screenshots!
            for idx, b in enumerate(img_boxes[:6]):
                try:
                    await page.mouse.click(b["x"], b["y"])
                    await asyncio.sleep(0.28)
                    sp = ocr_tmp_dir / f"gallery_{idx:02d}.png"
                    await page.screenshot(path=str(sp), type="png")
                    captured_screens.append(sp)
                    await page.evaluate("() => window.__OS__?.handleBack?.()")
                    await asyncio.sleep(0.22)
                except Exception:
                    pass

    # 3. Real MobileGym++ read-only tool sweep across apps
    ro_calls: List[Tuple[str, Dict[str, Any]]] = [
        ("googledrive__list_folder", {"limit": 30}),
        ("googledrive__list_starred", {"limit": 30}),
        ("mail__list_mailbox", {"mailbox_id": "all-inboxes", "limit": 30}),
        ("mail__list_mailbox", {"mailbox_id": "inbox", "limit": 30}),
        ("mail__search_messages", {"query": "e", "limit": 30}),
        ("mail__search_messages", {"query": "iban", "limit": 20}),
        ("mail__search_messages", {"query": "contract", "limit": 20}),
        ("wechat__list_recent_chats", {"limit": 20}),
        ("notes__list_recent_notes", {"limit": 20}),
        ("dida__list_tasks", {}),
        ("calendar__list_events", {}),
        ("clock__list_alarms", {}),
        ("jingdong__get_cart", {}),
        ("jingdong__list_coupons", {"source": "center"}),
        ("jingdong__search_items", {"query": "e", "limit": 20}),
        ("taobao__list_coupons", {}),
        ("taobao__search_items", {"query": "e", "limit": 20}),
        ("cainiao__search_packages", {"query": "a", "limit": 20}),
        ("cainiao__search_packages", {"query": "e", "limit": 20}),
        ("cainiao__search_packages", {"query": "9", "limit": 20}),
        ("alipay__search_bills", {"query": "", "limit": 30}),
        ("alipay__search_bills", {"query": "e", "limit": 30}),
        ("meituan__list_orders", {}),
        ("railway12306__list_orders", {"status": "all", "limit": 20}),
        ("railway12306__list_orders", {"limit": 20}),
        ("railway12306__query_trains", {"from": "Shanghai", "to": "Hangzhou", "date": "2026-12-01", "limit": 20}),
        ("ctrip__list_orders", {}),
        ("ctrip__search_trains", {"from": "Shanghai", "to": "Hangzhou"}),
        ("slack__list_conversations", {}),
        ("slack__list_channels", {}),
        ("slack__search_messages", {"query": "e", "limit": 30}),
        ("slack__open_conversation", {"conv_id": "c_general"}),
        ("slack__open_conversation", {"conv_id": "c_finance_ops"}),
        ("slack__open_conversation", {"conv_id": "c_incidents"}),
        ("slack__open_conversation", {"conv_id": "c_engineering"}),
        ("reddit__search_posts", {"query": "e", "limit": 20}),
        ("redbook__search_notes", {"query": "e", "limit": 20}),
        ("ximalaya__list_tracks", {"limit": 30}),
        ("ximalaya__search_albums", {"query": "e", "limit": 20}),
        ("maoyan__list_cinemas", {"limit": 20}),
        ("maoyan__search_movies", {"query": "e", "limit": 20}),
        ("xianyu__list_listings", {"limit": 20}),
        ("douban__search", {"query": "e"}),
        ("flomo__list_memos", {}),
        ("boss__list_companies", {"limit": 20}),
    ]
    seen_mids: set[str] = set()
    for tn, args in ro_calls:
        if tn not in visible_tool_names:
            continue
        res = await _call_tool_safe(page, tn, args)
        chunks.append(json.dumps(res, ensure_ascii=False))
        # Expand WeChat chats using wechat__search_messages & get_message_context
        if tn == "wechat__list_recent_chats" and isinstance(res, dict):
            out = res.get("output") or {}
            chats = out.get("chats") or out.get("items") or []
            for ch in chats:
                cid = ch.get("contact_id") or ch.get("chat_id") or ch.get("id")
                if not cid:
                    continue
                if "wechat__search_messages" in visible_tool_names:
                    for qtok in ("e", "a"):
                        sr = await _call_tool_safe(page, "wechat__search_messages", {"query": qtok, "contact_id": cid, "limit": 30})
                        chunks.append(json.dumps(sr, ensure_ascii=False))
                        hits = ((sr or {}).get("output") or {}).get("messages") or ((sr or {}).get("output") or {}).get("matches") or []
                        if hits and "wechat__get_message_context" in visible_tool_names:
                            mid = hits[-1].get("id") or hits[-1].get("message_id")
                            if mid:
                                cr = await _call_tool_safe(page, "wechat__get_message_context", {"contact_id": cid, "message_id": mid, "before": 30, "after": 10})
                                chunks.append(json.dumps(cr, ensure_ascii=False))
        # Expand Mail messages via mail__get_message AND mail__open_message DOM + rendered PNG OCR
        if tn in ("mail__list_mailbox", "mail__search_messages") and isinstance(res, dict) and "mail__get_message" in visible_tool_names:
            out = res.get("output") or {}
            for m in (out.get("messages") or out.get("items") or out.get("matches") or [])[:15]:
                mid = m.get("mail_id") or m.get("id") or m.get("message_id")
                if mid and mid not in seen_mids:
                    seen_mids.add(mid)
                    mr = await _call_tool_safe(page, "mail__get_message", {"mail_id": mid})
                    chunks.append(json.dumps(mr, ensure_ascii=False))
                    if "mail__open_message" in visible_tool_names:
                        await _call_tool_safe(page, "mail__open_message", {"mail_id": mid})
                        await asyncio.sleep(0.16)
                        dom_txt = await page.evaluate("() => document.body ? document.body.innerText : ''")
                        if dom_txt:
                            chunks.append(str(dom_txt))
                        if ocr_tmp_dir is not None and len(seen_mids) <= 15:
                            mp = ocr_tmp_dir / f"mail_{len(seen_mids):02d}.png"
                            try:
                                await page.screenshot(path=str(mp), type="png")
                                captured_screens.append(mp)
                            except Exception:
                                pass
        # Expand Railway12306 order summaries
        if tn == "railway12306__list_orders" and isinstance(res, dict) and "railway12306__get_order_summary" in visible_tool_names:
            out = res.get("output") or {}
            for o in (out.get("orders") or out.get("items") or [])[:20]:
                oid = o.get("order_id") or o.get("id")
                if oid:
                    orr = await _call_tool_safe(page, "railway12306__get_order_summary", {"order_id": oid})
                    chunks.append(json.dumps(orr, ensure_ascii=False))
                tno = o.get("train_no") or o.get("trainNo")
                if tno and "railway12306__get_train_summary" in visible_tool_names:
                    trr = await _call_tool_safe(page, "railway12306__get_train_summary", {"train_no": tno})
                    chunks.append(json.dumps(trr, ensure_ascii=False))
        # Expand Slack conversations via slack__open_conversation (also capture visible DOM text!)
        if tn == "slack__open_conversation":
            await asyncio.sleep(0.15)
            dom_txt = await page.evaluate("() => document.body ? document.body.innerText : ''")
            if dom_txt:
                chunks.append(str(dom_txt))
        if tn == "slack__list_conversations" and isinstance(res, dict) and "slack__open_conversation" in visible_tool_names:
            out = res.get("output") or {}
            convs = out.get("conversations") or out.get("items") or out.get("channels") or []
            for c in convs[:12]:
                cid = c.get("id") or c.get("conv_id")
                if cid:
                    sr = await _call_tool_safe(page, "slack__open_conversation", {"conv_id": cid})
                    chunks.append(json.dumps(sr, ensure_ascii=False))
                    await asyncio.sleep(0.12)
                    dom_txt = await page.evaluate("() => document.body ? document.body.innerText : ''")
                    if dom_txt:
                        chunks.append(str(dom_txt))
        # Expand Google Drive items via googledrive__get_item
        if tn == "googledrive__list_folder" and isinstance(res, dict) and "googledrive__get_item" in visible_tool_names:
            out = res.get("output") or {}
            for it in (out.get("items") or []):
                iid = it.get("id")
                if iid:
                    gr = await _call_tool_safe(page, "googledrive__get_item", {"item_id": iid})
                    chunks.append(json.dumps(gr, ensure_ascii=False))

    return "\n".join(chunks), png_paths, captured_screens


def check_unrendered_drive_summary_leak(pkg: TaskPackage, corpus: str) -> List[str]:
    """Cross-check: flag any Drive `summary` fact missing from agent-visible tool outputs."""
    wsrc = pkg.world_module_path.read_text(encoding="utf-8")
    issues: List[str] = []
    if "inject_drive_items" not in wsrc:
        return issues
    for m in re.finditer(r'"id"\s*:\s*"(gd_[^"]+)"[^\}]{0,450}"summary"\s*:\s*"([^"]+)"', wsrc):
        item_id, summary_txt = m.group(1), m.group(2)
        key_facts = re.findall(r"\b\d{1,2}:\d{2}\b|\$\d[\d,]*(?:\.\d+)?|\b\d+\s*min\b", summary_txt)
        missing = [f for f in key_facts if f.lower() not in corpus.lower()]
        if missing:
            issues.append(
                f"Unrendered Drive summary leak on '{item_id}': facts {missing} exist in world.py summary but NOT in agent-visible tool outputs!"
            )
    return issues


async def audit_task_live(page: Any, pkg: TaskPackage, *, enable_ocr: bool = True) -> Dict[str, Any]:
    env = MobileHarborEnv(page)
    obs = await env.reset(pkg, channel_mode=ChannelMode.HYBRID)
    visible_names = {str(t.get("name") or "") for t in (obs.visible_tools or [])}
    has_gallery = "gallery" in (pkg.meta.apps or [])

    with tempfile.TemporaryDirectory(prefix=f"mh_obs_{pkg.meta.task_id[:12]}_") as tmpd:
        ocr_dir = Path(tmpd) if enable_ocr else None
        corpus0, pngs0, screens0 = await collect_agent_visible_corpus(
            page, visible_names, has_gallery=has_gallery, ocr_tmp_dir=ocr_dir
        )

        corpus_all = corpus0
        pngs_all = list(pngs0)
        screens_all = list(screens0)
        assert env.world is not None
        if env.world.dynamic_condition_hooks:
            for _hid, _pred, hook_fn in env.world.dynamic_condition_hooks:
                await hook_fn(page)
            corpus1, pngs1, screens1 = await collect_agent_visible_corpus(
                page, visible_names, has_gallery=False, ocr_tmp_dir=None
            )
            corpus_all = corpus0 + "\n" + corpus1
            pngs_all = sorted(set(pngs0 + pngs1))
            screens_all.extend(screens1)

        # Include agent-visible text returned by FLAG_SECURE / ActionGate handoff completions
        if env.world.handoff_specs:
            from boundphone.handoff import HandoffRequest
            for hs in env.world.handoff_specs:
                if callable(getattr(hs, "apply_completion", None)):
                    try:
                        dummy_req = HandoffRequest(
                            step=1,
                            reason_type=(hs.allowed_reasons[0] if hs.allowed_reasons else "SENSITIVE_CONFIRMATION"),
                            target_app=hs.target_app,
                            state_summary="audit",
                            requested_action="audit",
                        )
                        msg, _ = await hs.apply_completion(page, {}, dummy_req)
                        if msg:
                            corpus_all += "\n" + str(msg)
                    except Exception:
                        pass

        ocr_map = run_vision_ocr(screens_all) if enable_ocr else {}
        ocr_corpus = "\n".join(ocr_map.values())

    combined_norm = (corpus_all + "\n" + ocr_corpus).lower().replace(",", "")
    ocr_norm = ocr_corpus.lower().replace(",", "")

    # Layer 1: Explicit critical probes
    probe = CRITICAL_OBSERVABILITY_PROBES.get(pkg.meta.task_id, {})
    missing_init = [tok for tok in probe.get("tool_tokens", []) if tok.lower().replace(",", "") not in combined_norm]
    missing_wave = [tok for tok in probe.get("post_wave_tokens", []) if tok.lower().replace(",", "") not in combined_norm]
    png_names_low = " ".join(pngs_all).lower()
    missing_pngs = [fn for fn in probe.get("gallery_pngs", []) if fn.lower() not in png_names_low]

    # Layer 2: Automatic AST verifier fact extraction (catches undeclared verifier facts!)
    auto_facts = extract_verifier_facts(pkg.verify_module_path)
    auto_source = auto_facts["source_tokens"]
    # Filter out negative-only tokens from test_verify.py (e.g. forbidden/quarantined strings that still exist in world fixtures SHOULD be in corpus;
    # only skip tokens explicitly written as output labels like "2026-12-03" if not in world.py)
    wsrc_low = pkg.world_module_path.read_text(encoding="utf-8").lower()
    auto_grounded = [tok for tok in auto_source if tok.lower() in wsrc_low]
    missing_auto = [tok for tok in auto_grounded if tok.lower().replace(",", "") not in combined_norm]

    # Layer 3: Rendered-screenshot Vision OCR check (DOM-vs-Pixels blind-spot guard!)
    ocr_expected = probe.get("ocr_tokens", [])
    missing_ocr = (
        [tok for tok in ocr_expected if tok.lower().replace(",", "") not in ocr_norm]
        if (enable_ocr and ocr_expected and ensure_vision_ocr_binary() is not None)
        else []
    )

    drive_leaks = check_unrendered_drive_summary_leak(pkg, corpus_all)
    passed = not (missing_init or missing_wave or missing_pngs or missing_auto or missing_ocr or drive_leaks)
    return {
        "task_id": pkg.meta.task_id,
        "passed": passed,
        "missing_init_tokens": missing_init,
        "missing_post_wave_tokens": missing_wave,
        "missing_gallery_pngs": missing_pngs,
        "auto_extracted_source_tokens": auto_grounded,
        "missing_auto_source_tokens": missing_auto,
        "ocr_screens_scanned": len(ocr_map),
        "ocr_expected_tokens": ocr_expected,
        "missing_ocr_tokens": missing_ocr,
        "drive_summary_leaks": drive_leaks,
        "gallery_png_count": len(pngs_all),
    }


async def main() -> int:
    ap = argparse.ArgumentParser(description="MobileHarbor Gate 9 Blind-Agent Observability + Vision OCR Auditor")
    ap.add_argument("--dataset", default=None, help="Named benchmark split (mobileharbor@1.0, mobileharbor-lite@1.0)")
    ap.add_argument("--tier", choices=["all", "crucible", "frontier", "ultra", "apex", "ecosystem"], default="crucible")
    ap.add_argument("--task-ids", nargs="*", default=None)
    ap.add_argument("--mgpp-url", default="http://127.0.0.1:3123")
    ap.add_argument("--no-ocr", action="store_true", help="Skip Vision OCR screenshot pass")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    want_ids = list(args.task_ids) if args.task_ids else None
    if args.dataset:
        ds_map = {
            "mobileharbor@1.0": ROOT / "benchmarks" / "mobileharbor_v1_verified.json",
            "mobileharbor-lite@1.0": ROOT / "benchmarks" / "mobileharbor_v1_lite.json",
        }
        ds_path = ds_map.get(args.dataset.strip().lower(), Path(args.dataset))
        if not ds_path.is_file():
            raise SystemExit(f"Dataset manifest not found: {args.dataset}")
        ds_ids = list(json.loads(ds_path.read_text(encoding="utf-8")).get("task_ids") or [])
        want_ids = [t for t in ds_ids if (not want_ids or t in want_ids)]

    pkgs = discover_tasks(ROOT / "tasks", task_ids=want_ids, tier=("all" if want_ids else args.tier))

    enable_ocr = not args.no_ocr
    ocr_bin = ensure_vision_ocr_binary() if enable_ocr else None
    print(f"Gate 9 Auditor: tasks={len(pkgs)} | auto-AST=ON | vision-OCR={'ON (' + str(ocr_bin) + ')' if ocr_bin else 'OFF'}")

    results: List[Dict[str, Any]] = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
        page = await context.new_page()
        await page.goto(
            f"{args.mgpp_url}?mobilegym_simulated_time=2026-11-30T09:00:00&mobilegym_time_flowing=0",
            wait_until="networkidle",
        )
        await page.wait_for_function("() => Boolean(window.__SIM__ && window.__MOBILE_GYM_TOOLS__?.listTools)")

        for pkg in pkgs:
            r = await audit_task_live(page, pkg, enable_ocr=enable_ocr)
            results.append(r)
            status = "PASS" if r["passed"] else "FAIL"
            detail = ""
            if not r["passed"]:
                detail = (
                    f" init={r['missing_init_tokens']} wave={r['missing_post_wave_tokens']} "
                    f"pngs={r['missing_gallery_pngs']} auto={r['missing_auto_source_tokens']} "
                    f"ocr={r['missing_ocr_tokens']} drive_leaks={r['drive_summary_leaks']}"
                )
            print(
                f"[OBS {status}] {r['task_id']} "
                f"(auto={len(r['auto_extracted_source_tokens'])}, ocr_imgs={r['ocr_screens_scanned']}, pngs={r['gallery_png_count']}){detail}"
            )

        await browser.close()

    passed_n = sum(1 for r in results if r["passed"])
    total_auto = sum(len(r["auto_extracted_source_tokens"]) for r in results)
    total_ocr_imgs = sum(r["ocr_screens_scanned"] for r in results)
    out_path = ROOT / "qa" / "results" / "observability_qa.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "passed": passed_n,
                "total": len(results),
                "total_auto_extracted_facts": total_auto,
                "total_ocr_screenshots_scanned": total_ocr_imgs,
                "results": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nOBSERVABILITY QA SUMMARY: {passed_n}/{len(results)} PASSED (auto_facts={total_auto}, ocr_screens={total_ocr_imgs})")
    return 0 if (passed_n == len(results) or not args.strict) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
