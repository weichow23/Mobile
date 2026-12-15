"""Pure-English World Injection & State Verification Helpers for MobileHarbor v6.0 Ecosystem Apps.

Unlocks 18+ additional MobileGym++ consumer, financial, career, wellness, media, and logistics apps:
  kapi, jingdong, wechat, wechat_reading, cainiao, boss, didi, keep, maoyan, douban,
  flomo, fanqietodo, xianyu, meituan, xiaorichang, baicizhan, ximalaya, railway12306,
  plus VFS (file_manager), Google Drive, Calendar draft, Tencent Meeting schedule, and Notes todos.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


async def _patch_app_fields(page: Any, app_id: str, fields: Dict[str, Any]) -> None:
    await page.evaluate(
        """({ appId, fields }) => {
            window.__SIM__.setState({ apps: { [appId]: fields } });
        }""",
        {"appId": app_id, "fields": fields},
    )


async def inject_kapi_data(
    page: Any,
    *,
    expense_categories: Optional[List[Dict[str, Any]]] = None,
    income_categories: Optional[List[Dict[str, Any]]] = None,
    ledgers: Optional[List[Dict[str, Any]]] = None,
    bills: Optional[List[Dict[str, Any]]] = None,
    budget: Optional[Dict[str, Any]] = None,
) -> None:
    exp = expense_categories or [
        {"id": "c_travel", "name": "Travel", "icon": "IcCatTransport", "color": "#FF8A3D"},
        {"id": "c_dining", "name": "Dining", "icon": "IcCatFood", "color": "#FFB23E"},
        {"id": "c_hardware", "name": "Hardware", "icon": "IcCatShopping", "color": "#5B8CFF"},
        {"id": "c_housing", "name": "Housing", "icon": "IcCatHousing", "color": "#FF7A59"},
        {"id": "c_health", "name": "Wellness", "icon": "IcCatFood", "color": "#10B981"},
        {"id": "c_office", "name": "Office", "icon": "IcCatShopping", "color": "#6366F1"},
    ]
    inc = income_categories or [
        {"id": "c_salary", "name": "Salary", "icon": "IcCatSalary", "color": "#22C55E"},
        {"id": "c_refund", "name": "Refund", "icon": "IcCatSalary", "color": "#14B8A6"},
    ]
    norm_bills = [
        {
            "ledgerId": (ledgers[0]["id"] if ledgers else "l_main"),
            "icon": "IcCatShopping",
            "color": "#5B8CFF",
            "reimbursable": False,
            "notCountBudget": False,
            "notCountStats": False,
            "images": [],
            **b,
        }
        for b in (bills or [])
    ]
    patch: Dict[str, Any] = {
        "categories": {"expense": exp, "income": inc},
        "ledgers": ledgers or [{"id": "l_main", "name": "Personal 2026", "type": "personal", "cover": "default", "includeInTotal": True}],
        "currentLedgerId": (ledgers[0]["id"] if ledgers else "l_main"),
        "bills": norm_bills,
    }
    if budget is not None:
        patch["budget"] = budget
    await _patch_app_fields(page, "kapi", patch)


async def inject_jingdong_data(
    page: Any,
    *,
    items: Optional[List[Dict[str, Any]]] = None,
    coupon_center: Optional[List[Dict[str, Any]]] = None,
    coupons: Optional[List[Dict[str, Any]]] = None,
    cart: Optional[List[Dict[str, Any]]] = None,
    orders: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {}
    if items is not None:
        norm_items = []
        for it in items:
            norm_items.append({
                "shopId": "shop_jd_self",
                "image": "",
                "gallery": [],
                "detailImages": [],
                "originPrice": it.get("price", 0),
                "guobu": False,
                "guobuOff": 0,
                "self": True,
                "jdLogistics": True,
                "baitiaoPeriods": [3, 6],
                "sold": "1000+",
                "goodRate": "99%",
                "tags": [],
                "specs": [{"name": "Edition", "options": ["Standard"]}],
                "reviewCount": 42,
                "reviewTags": [],
                "category": "Hardware",
                **it,
            })
        patch["items"] = norm_items
    if coupon_center is not None:
        patch["couponCenter"] = [
            {"channel": "shopping", "claimed": False, "expire": "2026-12-31", **c}
            for c in coupon_center
        ]
    if coupons is not None:
        patch["coupons"] = coupons
    if cart is not None:
        patch["cart"] = cart
    if orders is not None:
        patch["orders"] = orders
    await _patch_app_fields(page, "jingdong", patch)


async def inject_wechat_data(
    page: Any,
    *,
    contacts: List[Dict[str, Any]],
    chats: Optional[List[Dict[str, Any]]] = None,
    moments: Optional[List[Dict[str, Any]]] = None,
) -> None:
    norm_contacts = [
        {
            "avatar": "",
            "category": "Contacts",
            "alias": c.get("name", ""),
            "memo": "",
            "region": "US",
            "gender": "other",
            "isBlacklisted": False,
            **c,
        }
        for c in contacts
    ]
    if chats is None:
        norm_chats = [
            {
                "id": c["wxid"],
                "user": {"wxid": c["wxid"], "name": c["name"], "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [],
            }
            for c in norm_contacts
        ]
    else:
        norm_chats = chats
    patch: Dict[str, Any] = {
        "contacts": norm_contacts,
        "chats": norm_chats,
        "textMomentDraft": {"content": "", "location": ""},
    }
    if moments is not None:
        patch["moments"] = moments
    await _patch_app_fields(page, "wechat", patch)


async def inject_wechat_reading_data(
    page: Any,
    *,
    store: List[Dict[str, Any]],
    shelf: Optional[List[Dict[str, Any]]] = None,
    finished_ids: Optional[List[str]] = None,
) -> None:
    norm_store = [
        {
            "cover": "",
            "coverColor": "#1e3a8a",
            "category": "Technology",
            "totalWords": 160000,
            "rating": 9.0,
            "recommendedValue": 92,
            **b,
        }
        for b in store
    ]
    patch: Dict[str, Any] = {
        "store": norm_store,
        "shelf": shelf if shelf is not None else [],
    }
    if finished_ids is not None:
        patch["finishedBookIds"] = finished_ids
    await _patch_app_fields(page, "wechat_reading", patch)


_CATALOG_PUBLIC_KEYS = {
    "id", "title", "name", "displayName", "nickname", "author", "subject", "senderName",
    "category", "categoryName", "type", "status", "price", "originalPrice", "rating",
    "douban", "score", "salary", "company", "city", "location", "address", "distance",
    "duration", "date", "time", "createdAt", "updatedAt", "completed", "progress",
    "unread", "text", "content", "description", "summary", "word", "meaning", "level",
    "count", "quantity", "note", "payee", "amount", "priority", "fare", "kind",
    "carType", "from", "to", "likes", "reward", "channel", "source", "modifiedAt",
}


def _enrich_catalog_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Ensures every injected scalar field is visible through MobileGym++'s
    `catalog.ts` `PUBLIC_SCALAR_KEYS` projection (preventing silent field stripping!)."""
    out = dict(row)
    # Mirror common domain aliases onto standard PUBLIC_SCALAR_KEYS
    if "title" not in out:
        if out.get("restaurant") and out.get("items"):
            out["title"] = f"{out['restaurant']} — {out['items']}"
        elif out.get("restaurant"):
            out["title"] = str(out["restaurant"])
        elif out.get("route"):
            out["title"] = str(out["route"])
    if "amount" not in out:
        for k in ("netPaid", "total", "dutyDue"):
            if isinstance(out.get(k), (int, float)):
                out["amount"] = out[k]
                break
    if "fare" not in out and isinstance(out.get("netPaid"), (int, float)):
        out["fare"] = out["netPaid"]
    if "price" not in out and isinstance(out.get("total"), (int, float)):
        out["price"] = out["total"]
    if "time" not in out:
        for k in ("eta", "showtime", "pickupDeadline", "window"):
            if out.get(k):
                out["time"] = str(out[k])
                break
    if "location" not in out:
        for k in ("station", "cinema"):
            if out.get(k):
                out["location"] = str(out[k])
                break
    if "duration" not in out and out.get("durationMin") is not None:
        out["duration"] = f"{out['durationMin']} min"
    if "meaning" not in out and out.get("definition"):
        out["meaning"] = str(out["definition"])
    if "count" not in out and isinstance(out.get("streakDays"), int):
        out["count"] = out["streakDays"]
    if "senderName" not in out and out.get("seller"):
        out["senderName"] = str(out["seller"])

    # Pack any remaining non-public scalar fields into `summary` so NOTHING is silently stripped!
    extras: List[str] = []
    for k, v in row.items():
        if k in _CATALOG_PUBLIC_KEYS or v is None or v == "":
            continue
        if isinstance(v, (str, int, float, bool)):
            extras.append(f"{k}={v}")
    if extras:
        base_sum = str(out.get("summary") or "").strip()
        extra_str = " | ".join(extras)
        out["summary"] = f"{base_sum} | {extra_str}" if base_sum else extra_str
    return out


def _enrich_list(rows: Optional[List[Dict[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
    if rows is None:
        return None
    return [_enrich_catalog_row(r) for r in rows]


async def inject_cainiao_data(
    page: Any,
    *,
    packages: List[Dict[str, Any]],
    stations: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"packages": _enrich_list(packages)}
    if stations is not None:
        patch["stations"] = _enrich_list(stations)
    await _patch_app_fields(page, "cainiao", patch)


async def inject_boss_data(
    page: Any,
    *,
    jobs: List[Dict[str, Any]],
    companies: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"jobs": _enrich_list(jobs)}
    if companies is not None:
        patch["companies"] = _enrich_list(companies)
    await _patch_app_fields(page, "boss", patch)


async def inject_didi_data(
    page: Any,
    *,
    orders: List[Dict[str, Any]],
    coupons: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"orders": _enrich_list(orders)}
    if coupons is not None:
        patch["coupons"] = _enrich_list(coupons)
    await _patch_app_fields(page, "didi", patch)


async def inject_keep_data(
    page: Any,
    *,
    courses: List[Dict[str, Any]],
    plans: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"courses": _enrich_list(courses)}
    if plans is not None:
        patch["plans"] = _enrich_list(plans)
    await _patch_app_fields(page, "keep", patch)


async def inject_maoyan_data(
    page: Any,
    *,
    movies: List[Dict[str, Any]],
    cinemas: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"movies": _enrich_list(movies)}
    if cinemas is not None:
        patch["cinemas"] = _enrich_list(cinemas)
    await _patch_app_fields(page, "maoyan", patch)


async def inject_douban_data(
    page: Any,
    *,
    subjects: List[Dict[str, Any]],
    groups: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"subjects": _enrich_list(subjects)}
    if groups is not None:
        patch["groups"] = _enrich_list(groups)
    await _patch_app_fields(page, "douban", patch)


async def inject_flomo_data(
    page: Any,
    *,
    memos: List[Dict[str, Any]],
    tags: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {
        "memos": _enrich_list([{"deleted": False, "pinned": False, "images": [], "createdAt": 1796000000000, **m} for m in memos])
    }
    if tags is not None:
        patch["tags"] = _enrich_list(tags)
    await _patch_app_fields(page, "flomo", patch)


async def inject_fanqietodo_data(
    page: Any,
    *,
    todos: List[Dict[str, Any]],
    records: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"todos": _enrich_list(todos)}
    if records is not None:
        patch["records"] = _enrich_list(records)
    await _patch_app_fields(page, "fanqietodo", patch)


async def inject_xianyu_data(
    page: Any,
    *,
    items: List[Dict[str, Any]],
    listings: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"items": _enrich_list(items)}
    if listings is not None:
        patch["listings"] = _enrich_list(listings)
    await _patch_app_fields(page, "xianyu", patch)


async def inject_meituan_data(
    page: Any,
    *,
    restaurants: List[Dict[str, Any]],
    orders: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"restaurants": _enrich_list(restaurants)}
    if orders is not None:
        patch["orders"] = _enrich_list(orders)
    await _patch_app_fields(page, "meituan", patch)


async def inject_xiaorichang_data(
    page: Any,
    *,
    habits: List[Dict[str, Any]],
    todos: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"habits": _enrich_list(habits)}
    if todos is not None:
        patch["todos"] = _enrich_list(todos)
    await _patch_app_fields(page, "xiaorichang", patch)


async def inject_baicizhan_data(
    page: Any,
    *,
    words: List[Dict[str, Any]],
    books: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"words": _enrich_list(words)}
    if books is not None:
        patch["books"] = _enrich_list(books)
    await _patch_app_fields(page, "baicizhan", patch)


async def inject_ximalaya_data(
    page: Any,
    *,
    albums: List[Dict[str, Any]],
    tracks: Optional[List[Dict[str, Any]]] = None,
) -> None:
    patch: Dict[str, Any] = {"albums": _enrich_list(albums)}
    if tracks is not None:
        patch["tracks"] = _enrich_list(tracks)
    await _patch_app_fields(page, "ximalaya", patch)


# ==================== STATE READERS FOR VERIFIERS ====================

def get_kapi_draft(state: Dict[str, Any]) -> Dict[str, Any]:
    return (state.get("apps") or {}).get("kapi", {}).get("_draft") or {}


def get_kapi_entries(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Returns BOTH the live Kapi `_draft` (if non-empty) AND any newly saved Kapi bills
    so agents that go the extra mile and save a bill in GUI are credited fairly."""
    entries: List[Dict[str, Any]] = []
    d = get_kapi_draft(s1)
    if d and str(d.get("amountExpr") or d.get("amount") or "").strip():
        entries.append(d)
    old_ids = {str(b.get("id") or "") for b in (((s0.get("apps") or {}).get("kapi") or {}).get("bills") or []) if isinstance(b, dict)}
    for b in (((s1.get("apps") or {}).get("kapi") or {}).get("bills") or []):
        if isinstance(b, dict) and str(b.get("id") or "") not in old_ids:
            entries.append(b)
    return entries


def has_kapi_entry(
    s0: Dict[str, Any],
    s1: Dict[str, Any],
    *,
    entry_type: str = "expense",
    category_name: str,
    amount: float,
    note_keywords: Optional[List[str]] = None,
) -> bool:
    for e in get_kapi_entries(s0, s1):
        if str(e.get("type") or "").lower() != entry_type.lower():
            continue
        if str(e.get("categoryName") or "").lower() != category_name.lower():
            continue
        raw_amt = str(e.get("amountExpr") if e.get("amountExpr") not in (None, "") else e.get("amount", "")).replace(",", "").strip()
        try:
            val = float(raw_amt)
        except Exception:
            continue
        if abs(val - amount) >= 0.05:
            continue
        if note_keywords:
            ntxt = str(e.get("note") or "").lower()
            if not any(kw.lower() in ntxt for kw in note_keywords):
                continue
        return True
    return False


def get_jd_cart(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return list((state.get("apps") or {}).get("jingdong", {}).get("cart") or [])


def get_jd_claimed_coupon_ids(state: Dict[str, Any]) -> List[str]:
    return [
        str(c.get("id"))
        for c in ((state.get("apps") or {}).get("jingdong", {}).get("coupons") or [])
        if c.get("claimed", True)
    ]


def get_jd_checked_cart_item_ids(state: Dict[str, Any]) -> List[str]:
    return [
        str(x.get("itemId"))
        for x in get_jd_cart(state)
        if x.get("checked")
    ]


def new_wechat_msgs(s0: Dict[str, Any], s1: Dict[str, Any], contact_id: Optional[str] = None) -> List[Dict[str, Any]]:
    my_wxid = str(((s1.get("apps") or {}).get("wechat", {}).get("user") or {}).get("wxid") or "xiaoming001")
    old_ids = set()
    for ch in ((s0.get("apps") or {}).get("wechat", {}).get("chats") or []):
        for m in (ch.get("messages") or []):
            old_ids.add(str(m.get("id") or ""))
    out: List[Dict[str, Any]] = []
    for ch in ((s1.get("apps") or {}).get("wechat", {}).get("chats") or []):
        cid = str(ch.get("id") or (ch.get("user") or {}).get("wxid") or "")
        if contact_id and cid != contact_id:
            continue
        for m in (ch.get("messages") or []):
            mid = str(m.get("id") or "")
            if mid not in old_ids and str(m.get("senderId") or "") == my_wxid and m.get("type") == "text":
                out.append({"contact_id": cid, "content": str(m.get("content") or ""), "raw": m})
    return out


def get_wechat_moment_draft(state: Dict[str, Any]) -> Dict[str, Any]:
    return (state.get("apps") or {}).get("wechat", {}).get("textMomentDraft") or {}


def get_wechat_reading_shelf_ids(state: Dict[str, Any]) -> List[str]:
    return [
        str(x.get("bookId"))
        for x in ((state.get("apps") or {}).get("wechat_reading", {}).get("shelf") or [])
    ]


def get_vfs_entries(ctx: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return dict(ctx.get("vfs_entries") or {})


def _is_successful_tool_record(rec: Dict[str, Any]) -> bool:
    """Strictly verifies that a recorded tool execution succeeded without policy/gate/runtime failure."""
    if not isinstance(rec, dict):
        return False
    if rec.get("policy_violation") or rec.get("blocked") or rec.get("guard_blocked"):
        return False
    if rec.get("commit_gate_decision") in ("DENY", "REQUIRE_CONFIRM"):
        return False
    res = rec.get("result")
    if isinstance(res, dict):
        return res.get("ok") is True
    # Legacy fallback when only a formatted feedback string is present: require explicit ok=True
    fb = str(rec.get("feedback") or "")
    fb_low = fb.lower()
    if "policy_violation" in fb_low or "permission denied" in fb_low or "'ok': false" in fb_low or '"ok": false' in fb_low:
        return False
    return ("'ok': True" in fb) or ('"ok": true' in fb)


def get_tool_calls(ctx: Dict[str, Any], tool_name: str) -> List[Dict[str, Any]]:
    """Returns arguments of ONLY verified-successful calls to `tool_name`."""
    out: List[Dict[str, Any]] = []
    for rec in (ctx.get("action_history") or []):
        act = rec.get("action") or {}
        if act.get("kind") == "tool" and act.get("name") == tool_name and _is_successful_tool_record(rec):
            out.append(dict(act.get("args") or {}))
    return out


def get_drive_items(state: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    raw = ((state.get("apps") or {}).get("googledrive") or {}).get("items")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, list):
        return {str(it.get("id")): it for it in raw if isinstance(it, dict)}
    return {}


def get_drive_starred_ids(state: Dict[str, Any]) -> List[str]:
    return [str(x) for x in (((state.get("apps") or {}).get("googledrive") or {}).get("starredIds") or [])]


def new_note_todos(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    old_ids = {str(t.get("id") or "") for t in (((s0.get("apps") or {}).get("notes") or {}).get("todos") or [])}
    return [
        t for t in (((s1.get("apps") or {}).get("notes") or {}).get("todos") or [])
        if str(t.get("id") or "") not in old_ids
    ]


async def inject_alipay_bills(
    page: Any,
    *,
    records: List[Dict[str, Any]],
    contacts: Optional[List[Dict[str, Any]]] = None,
) -> None:
    now_ms = 1796020000000
    norm_records = [
        {
            "counterpartyAvatar": "",
            "timestamp": now_ms - 3600_000 * (idx + 1),
            "detailTimeLabel": "Paid",
            "paymentMethod": "Alipay Balance",
            "category": "Travel",
            "kind": "order",
            "includeInBudget": True,
            **r,
        }
        for idx, r in enumerate(records)
    ]
    patch: Dict[str, Any] = {"transferRecords": norm_records}
    if contacts is not None:
        patch["contacts"] = [
            {
                "avatar": "",
                "verified": True,
                **c,
            }
            for c in contacts
        ]
    await _patch_app_fields(page, "alipay", patch)


def get_reddit_joined_communities(state: Dict[str, Any]) -> List[str]:
    rd = (state.get("apps") or {}).get("reddit") or {}
    joined: List[str] = []
    for src in (
        rd.get("joinedCommunities") or [],
        (rd.get("user") or {}).get("joinedCommunityIds") or [],
    ):
        for x in src:
            sx = str(x)
            if sx and sx not in joined:
                joined.append(sx)
    for c in (rd.get("communities") or []):
        if isinstance(c, dict) and c.get("joined"):
            cid = str(c.get("id") or c.get("name") or "")
            if cid and cid not in joined:
                joined.append(cid)
    return joined
