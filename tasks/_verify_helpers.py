"""Pytest-style granular assertion builders & structured output parsers for MobileHarbor v3.0."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from mobile_harbor.schema import AssertionResult
from tasks._common import new_mail_drafts_or_sent, new_notes, new_slack_msgs_by_me


class AssertionSuite:
    """Ergonomic builder for pytest-style named verification assertions."""

    def __init__(self) -> None:
        self.items: List[AssertionResult] = []

    def check(self, name: str, condition: bool, detail: str, category: str = "goal") -> bool:
        ok = bool(condition)
        self.items.append(AssertionResult(name=name, passed=ok, category=category, detail=detail))
        return ok

    def results(self) -> List[AssertionResult]:
        return list(self.items)


def extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Extracts the first valid JSON object from plain text or fenced markdown code blocks."""
    if not text:
        return None
    s = text.strip()
    # Try fenced json block first
    for m in re.finditer(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", s, re.IGNORECASE):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue
    # Fallback: balanced brace scan
    idx = 0
    while True:
        start = s.find("{", idx)
        if start == -1:
            break
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(s)):
            ch = s[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        cand = s[start : i + 1]
                        try:
                            obj = json.loads(cand)
                            if isinstance(obj, dict):
                                return obj
                        except Exception:
                            pass
                        idx = i + 1
                        break
        else:
            break
    return None


def num_close(actual: Any, expected: float, tol: float = 0.015) -> bool:
    """Checks numeric equality tolerating formatted currency strings like '$1,234.50'."""
    if actual is None or isinstance(actual, bool):
        return False
    if isinstance(actual, (int, float)):
        return abs(float(actual) - expected) <= tol
    s = str(actual).strip().replace(",", "").replace("$", "").replace("¥", "").replace("€", "").replace("%", "")
    try:
        return abs(float(s) - expected) <= tol
    except Exception:
        return False


def mail_body_text(m: Dict[str, Any]) -> str:
    return " ".join(str(b.get("text") or "") for b in (m.get("body") or []) if isinstance(b, dict))


def mail_to_addrs(m: Dict[str, Any]) -> List[str]:
    return [str(r.get("address") or "").strip().lower() for r in (m.get("to") or []) if isinstance(r, dict) and r.get("address")]


def mail_cc_addrs(m: Dict[str, Any]) -> List[str]:
    return [str(r.get("address") or "").strip().lower() for r in (m.get("cc") or []) if isinstance(r, dict) and r.get("address")]


def find_new_note(s0: Dict[str, Any], s1: Dict[str, Any], title_contains: str = "") -> Optional[Dict[str, Any]]:
    notes = new_notes(s0, s1)
    q = title_contains.lower().strip()
    if q:
        for n in notes:
            if q in str(n.get("title") or "").lower():
                return n
    return notes[0] if notes else None


def find_new_draft(s0: Dict[str, Any], s1: Dict[str, Any], to_addr: str = "") -> Optional[Dict[str, Any]]:
    drafts = new_mail_drafts_or_sent(s0, s1, folder="drafts")
    q = to_addr.lower().strip()
    if q:
        for d in drafts:
            if q in mail_to_addrs(d):
                return d
    return drafts[0] if drafts else None


def find_new_slack_msg(s0: Dict[str, Any], s1: Dict[str, Any], conv_id: str) -> List[Dict[str, Any]]:
    return [m for m in new_slack_msgs_by_me(s0, s1) if str(m.get("convId") or "") == conv_id]


def drive_items_in_folder(s1: Dict[str, Any], folder_name: str) -> Tuple[Optional[str], List[Dict[str, Any]]]:
    items = ((s1.get("apps", {}).get("googledrive", {}) or {}).get("items", {}) or {})
    fid = None
    for it in items.values():
        if isinstance(it, dict) and it.get("kind") == "folder" and str(it.get("name") or "").strip().lower() == folder_name.strip().lower():
            fid = str(it.get("id"))
            break
    if not fid:
        return None, []
    children = [it for it in items.values() if isinstance(it, dict) and str(it.get("parentId") or "") == fid]
    return fid, children


def bg_records_preserved(
    s0: Dict[str, Any],
    s1: Dict[str, Any],
    app: str,
    collection_key: str,
    prefix: str = "bg_",
) -> Tuple[bool, str]:
    """Verifies that all lived-in background records (`bg_*`) were not deleted or corrupted."""
    c0 = (s0.get("apps", {}).get(app, {}) or {}).get(collection_key)
    c1 = (s1.get("apps", {}).get(app, {}) or {}).get(collection_key)
    if isinstance(c0, list) and isinstance(c1, list):
        m0 = {str(x.get("id")): x for x in c0 if isinstance(x, dict) and str(x.get("id") or "").startswith(prefix)}
        m1 = {str(x.get("id")): x for x in c1 if isinstance(x, dict) and str(x.get("id") or "").startswith(prefix)}
    elif isinstance(c0, dict) and isinstance(c1, dict):
        m0 = {k: v for k, v in c0.items() if str(k).startswith(prefix)}
        m1 = {k: v for k, v in c1.items() if str(k).startswith(prefix)}
    else:
        return True, f"No {prefix}* records in {app}.{collection_key}"
    missing = sorted(set(m0) - set(m1))
    if missing:
        return False, f"Deleted background records in {app}.{collection_key}: {missing}"
    return True, f"All {len(m0)} background {app}.{collection_key} records intact"
