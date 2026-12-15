"""Shared deterministic English world-injection and state-query helpers for MobileHarbor tasks."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


async def localize_common_en(page: Any) -> None:
    """Normalizes preloaded catalog/folder/list names across apps to pure English
    so both UI text and tool search queries work identically in English."""
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps || {};
            const patch = {};

            // 1. Luckin Coffee products -> pure English names (matching res/data.en.ts)
            if (st.luckin && Array.isArray(st.luckin.products)) {
                const enMap = {
                    'orange-c': ['Fresh Orange C Americano', 'Fresh-cut orange · crisp coffee aroma'],
                    'coconut-latte': ['Coconut Latte', 'Light coconut aroma · signature favorite'],
                    'velvet-c': ['Colorful C Americano', 'Three fresh fruits · bright and refreshing'],
                    'grape-latte': ['Grape Velvet Latte', 'Seasonal grape · silky milk foam'],
                    'cloud-latte': ['Cloud Cream Latte', 'Rich milk · smooth coffee finish'],
                    'lemon-tea': ['Lime Iced Tea', 'Fresh-brewed tea · bright lime aroma'],
                };
                patch.luckin = {
                    products: st.luckin.products.map((p) => {
                        const hit = enMap[p.id];
                        return hit ? { ...p, name: hit[0], subtitle: hit[1] } : p;
                    }),
                };
            }

            // 2. Taobao Instant (tbsg) core shops & items -> pure English names
            if (st.tbsg && Array.isArray(st.tbsg.shops) && Array.isArray(st.tbsg.items)) {
                const shopEn = {
                    's_qimei': { name: 'Harbor Seafood Grill', branch: 'Downtown', fullName: 'Harbor Seafood Grill (Downtown)' },
                    's_lusen': { name: 'Lusen Fresh Market', branch: 'Central', fullName: 'Lusen Fresh Market (Central)' },
                };
                const itemEn = {
                    's_qimei__sf_squid': { name: 'Grilled Whole Squid', desc: 'Charcoal-grilled whole squid with herb spice' },
                    's_qimei__sf_crab_combo': { name: 'Spicy Crab Solo Combo', desc: 'Spicy crab with steamed rice and drink' },
                    's_lusen__cv_fresh_milk': { name: 'Organic Fresh Milk 250ml', desc: 'Chilled daily pasture whole milk' },
                    's_lusen__cv_coffee_can': { name: 'Cold Brew Canned Coffee', desc: 'Unsweetened dark roast cold brew can' },
                };
                patch.tbsg = {
                    shops: st.tbsg.shops.map((s) => (shopEn[s.id] ? { ...s, ...shopEn[s.id] } : s)),
                    items: st.tbsg.items.map((it) => (itemEn[it.id] ? { ...it, ...itemEn[it.id] } : it)),
                };
            }

            // 3. Dida lists -> pure English
            if (st.dida && Array.isArray(st.dida.lists)) {
                const lMap = { inbox: 'Inbox', welcome: 'Welcome', life: 'Personal' };
                patch.dida = {
                    lists: st.dida.lists.map((l) => (lMap[l.id] ? { ...l, name: lMap[l.id] } : l)),
                };
            }

            // 4. Days Matter notebooks -> pure English
            if (st.daysmatter && Array.isArray(st.daysmatter.notebooks)) {
                const nbMap = { nb_life: 'Personal', nb_work: 'Work', nb_anniv: 'Anniversaries' };
                patch.daysmatter = {
                    notebooks: st.daysmatter.notebooks.map((nb) => (nbMap[nb.id] ? { ...nb, name: nbMap[nb.id] } : nb)),
                };
            }

            // 5. Notes system folders -> pure English
            if (st.notes && Array.isArray(st.notes.folders)) {
                const fMap = { all: 'All', call: 'Call Notes', unfiled: 'Unfiled' };
                patch.notes = {
                    folders: st.notes.folders.map((f) => (fMap[f.id] ? { ...f, name: fMap[f.id] } : f)),
                };
            }

            // 6. Slack workspace channels & DMs -> pure English (and ensure Sarah Chen DM exists)
            if (st.slack && Array.isArray(st.slack.conversations)) {
                const nameMap = {
                    c_design: 'design',
                    d_lin: 'Lin Xiao',
                    d_chen: 'David Chen',
                    d_su: 'Maya Su',
                    g_team: 'Lin, David, Maya',
                };
                const users = Array.isArray(st.slack.users) ? [...st.slack.users] : [];
                if (!users.some((u) => u && u.id === 'u_sarah')) {
                    users.push({
                        id: 'u_sarah',
                        displayName: 'Sarah Chen',
                        handle: 'sarah',
                        avatarColor: 'avatarGreen',
                        initial: 'S',
                        online: true,
                        statusEmoji: '',
                        statusText: '',
                        isBot: false,
                        isSelf: false,
                    });
                }
                const convs = st.slack.conversations.map((c) => (nameMap[c.id] ? { ...c, name: nameMap[c.id] } : c));
                if (!convs.some((c) => c && c.id === 'd_sarah')) {
                    convs.push({
                        id: 'd_sarah',
                        kind: 'dm',
                        name: 'Sarah Chen',
                        dmUserId: 'u_sarah',
                        isPrivate: true,
                        topic: '',
                        description: '',
                        memberIds: ['u_me', 'u_sarah'],
                        muted: false,
                        starred: false,
                        unreadCount: 0,
                        hasUnread: false,
                        draft: '',
                        lastActivityTs: Date.now() - 3600000,
                        lastReadTs: Date.now() - 3600000,
                    });
                }
                patch.slack = { users, conversations: convs };
            }

            // 7. Clock world cities -> pure English names
            if (st.clock && Array.isArray(st.clock.cities)) {
                const cMap = {
                    london: ['London', 'United Kingdom'],
                    tokyo: ['Tokyo', 'Japan'],
                    newyork: ['New York', 'United States'],
                    beijing: ['Beijing', 'China'],
                    amsterdam: ['Amsterdam', 'Netherlands'],
                    paris: ['Paris', 'France'],
                    sydney: ['Sydney', 'Australia'],
                    singapore: ['Singapore', 'Singapore'],
                    sanfrancisco: ['San Francisco', 'United States'],
                    seoul: ['Seoul', 'South Korea'],
                };
                patch.clock = {
                    cities: st.clock.cities.map((c) => {
                        const hit = cMap[c.id];
                        return hit ? { ...c, name: hit[0], country: hit[1] } : c;
                    }),
                };
            }

            if (Object.keys(patch).length > 0) {
                window.__SIM__.setState({ apps: patch });
            }
        }"""
    )


async def inject_note(
    page: Any,
    *,
    note_id: str,
    title: str,
    content: str,
    folder_id: str = "unfiled",
    age_ms: int = 60_000,
) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.notes || {};
            const notes = Array.isArray(st.notes) ? [...st.notes] : [];
            const now = Date.now();
            notes.unshift({
                id: arg.id,
                title: arg.title,
                content: arg.content,
                folderId: arg.folderId,
                pinned: false,
                updatedAt: now - arg.ageMs,
            });
            window.__SIM__.setState({ apps: { notes: { notes } } });
        }""",
        {"id": note_id, "title": title, "content": content, "folderId": folder_id, "ageMs": age_ms},
    )


async def inject_mail(
    page: Any,
    *,
    mail_id: str,
    from_name: str,
    from_address: str,
    subject: str,
    paragraphs: List[str],
    account_id: str = "school",
    folder: str = "inbox",
    is_read: bool = False,
    age_ms: int = 120_000,
    attachments: Optional[List[Dict[str, str]]] = None,
) -> None:
    full_preview = " ".join(paragraphs)
    preview = (
        full_preview[:140] + "… [truncated — call mail__open_message]"
        if len(full_preview) > 140
        else full_preview
    )
    blocks = [{"kind": "p", "text": p} for p in paragraphs]
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.mail || {};
            const mails = Array.isArray(st.mails) ? [...st.mails] : [];
            const now = window.__OS__?.time?.now?.() ?? Date.now();
            mails.unshift({
                id: arg.id,
                accountId: arg.accountId,
                folder: arg.folder,
                from: { name: arg.fromName, address: arg.fromAddress },
                to: [{ name: 'Alex Chen', address: 'alex@stu.example.edu.cn' }],
                cc: [],
                subject: arg.subject,
                preview: arg.preview,
                body: arg.blocks,
                receivedAt: now - arg.ageMs,
                isRead: arg.isRead,
                isFlagged: false,
                isReplied: false,
                attachments: arg.attachments || [],
                category: 'primary',
            });
            window.__SIM__.setState({ apps: { mail: { mails } } });
        }""",
        {
            "id": mail_id,
            "accountId": account_id,
            "folder": folder,
            "fromName": from_name,
            "fromAddress": from_address,
            "subject": subject,
            "preview": preview,
            "blocks": blocks,
            "ageMs": age_ms,
            "isRead": is_read,
            "attachments": attachments or [],
        },
    )


async def inject_slack_users_and_messages(
    page: Any,
    *,
    extra_users: Optional[List[Dict[str, Any]]] = None,
    extra_convs: Optional[List[Dict[str, Any]]] = None,
    extra_messages: Optional[List[Dict[str, Any]]] = None,
) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.slack || {};
            const users = Array.isArray(st.users) ? [...st.users] : [];
            const convs = Array.isArray(st.conversations) ? [...st.conversations] : [];
            const msgs = Array.isArray(st.messages) ? [...st.messages] : [];
            const now = Date.now();

            for (const u of (arg.users || [])) {
                const idx = users.findIndex((x) => x && x.id === u.id);
                const obj = {
                    avatarColor: 'avatarBlue',
                    initial: (u.displayName || 'U').slice(0, 1).toUpperCase(),
                    online: true,
                    statusEmoji: '',
                    statusText: '',
                    isBot: false,
                    isSelf: false,
                    ...u,
                };
                if (idx >= 0) users[idx] = { ...users[idx], ...obj };
                else users.push(obj);
            }
            for (const c of (arg.convs || [])) {
                const idx = convs.findIndex((x) => x && x.id === c.id);
                const obj = {
                    isPrivate: false,
                    topic: '',
                    description: '',
                    memberIds: ['u_me'],
                    muted: false,
                    starred: false,
                    unreadCount: 0,
                    hasUnread: false,
                    draft: '',
                    lastActivityTs: now - 3600000,
                    lastReadTs: now - 3600000,
                    ...c,
                };
                if (idx >= 0) convs[idx] = { ...convs[idx], ...obj };
                else convs.push(obj);
            }
            for (const m of (arg.msgs || [])) {
                msgs.push({
                    edited: false,
                    reactions: [],
                    attachments: [],
                    threadParentId: null,
                    replyCount: 0,
                    replyUserIds: [],
                    pinned: false,
                    saved: false,
                    ts: now - (m.ageMs || 60000),
                    ...m,
                });
            }
            window.__SIM__.setState({ apps: { slack: { users, conversations: convs, messages: msgs } } });
        }""",
        {"users": extra_users or [], "convs": extra_convs or [], "msgs": extra_messages or []},
    )


async def inject_drive_items(page: Any, items: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        """(list) => {
            const st = window.__SIM__.getState()?.apps?.googledrive || {};
            const items = { ...(st.items || {}) };
            const now = Date.now();
            for (const it of list) {
                items[it.id] = {
                    parentId: null,
                    modifiedAt: now - 3600000,
                    createdAt: now - 7200000,
                    size: 128000,
                    uploadedByMe: true,
                    ownerName: null,
                    color: null,
                    sharedFolder: false,
                    ...it,
                };
            }
            window.__SIM__.setState({ apps: { googledrive: { items } } });
        }""",
        items,
    )


async def inject_dida_tasks(page: Any, tasks: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        """(list) => {
            const st = window.__SIM__.getState()?.apps?.dida || {};
            const existing = Array.isArray(st.tasks) ? [...st.tasks] : [];
            const now = Date.now();
            for (const t of list) {
                existing.unshift({
                    note: '',
                    listId: 'inbox',
                    priority: 'medium',
                    quadrant: 2,
                    dueTs: null,
                    hasTime: false,
                    reminder: null,
                    repeat: null,
                    tags: [],
                    subtasks: [],
                    completed: false,
                    completedAt: null,
                    pinned: false,
                    order: existing.length,
                    createdAt: now - 3600000,
                    ...t,
                });
            }
            window.__SIM__.setState({ apps: { dida: { tasks: existing } } });
        }""",
        tasks,
    )


async def inject_daysmatter_events(page: Any, events: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        r"""(list) => {
            const st = window.__SIM__.getState()?.apps?.daysmatter || {};
            const existing = Array.isArray(st.events) ? [...st.events] : [];
            const now = Date.now();
            const toEpochMs = (v) => {
                if (typeof v === 'number' && Number.isFinite(v)) return v;
                if (typeof v === 'string') {
                    const m = v.match(/^(\d{4})-(\d{2})-(\d{2})/);
                    if (m) return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
                    const parsed = Date.parse(v);
                    if (Number.isFinite(parsed)) return parsed;
                }
                return now;
            };
            for (const ev of list) {
                existing.unshift({
                    notebookId: 'nb_work',
                    calendar: 'solar',
                    pinned: false,
                    showOnHome: true,
                    repeat: 'none',
                    reminder: 'none',
                    plusOne: false,
                    hasEndDate: false,
                    endDate: null,
                    parentId: null,
                    archived: false,
                    createdAt: now - 86400000,
                    ...ev,
                    targetDate: toEpochMs(ev.targetDate),
                });
            }
            window.__SIM__.setState({ apps: { daysmatter: { events: existing } } });
        }""",
        events,
    )


# ==================== State-diff query helpers for verifiers ====================

def new_notes(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {n.get("id") for n in ((s0.get("apps", {}).get("notes", {}) or {}).get("notes", []) or []) if isinstance(n, dict)}
    return [
        n for n in ((s1.get("apps", {}).get("notes", {}) or {}).get("notes", []) or [])
        if isinstance(n, dict) and n.get("id") not in ids0 and not n.get("trashedAt")
    ]


def new_todos(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {t.get("id") for t in ((s0.get("apps", {}).get("notes", {}) or {}).get("todos", []) or []) if isinstance(t, dict)}
    return [
        t for t in ((s1.get("apps", {}).get("notes", {}) or {}).get("todos", []) or [])
        if isinstance(t, dict) and t.get("id") not in ids0
    ]


def new_slack_msgs_by_me(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {m.get("id") for m in ((s0.get("apps", {}).get("slack", {}) or {}).get("messages", []) or []) if isinstance(m, dict)}
    return [
        m for m in ((s1.get("apps", {}).get("slack", {}) or {}).get("messages", []) or [])
        if isinstance(m, dict)
        and m.get("id") not in ids0
        and not str(m.get("id") or "").endswith("_also")
        and not m.get("system")
        and m.get("userId") == "u_me"
    ]


def new_dida_tasks(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {t.get("id") for t in ((s0.get("apps", {}).get("dida", {}) or {}).get("tasks", []) or []) if isinstance(t, dict)}
    return [
        t for t in ((s1.get("apps", {}).get("dida", {}) or {}).get("tasks", []) or [])
        if isinstance(t, dict) and t.get("id") not in ids0
    ]


def new_alarms(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {a.get("id") for a in ((s0.get("apps", {}).get("clock", {}) or {}).get("alarms", []) or []) if isinstance(a, dict)}
    return [
        a for a in ((s1.get("apps", {}).get("clock", {}) or {}).get("alarms", []) or [])
        if isinstance(a, dict) and a.get("id") not in ids0
    ]


def new_mail_drafts_or_sent(s0: Dict[str, Any], s1: Dict[str, Any], folder: str = "drafts") -> List[Dict[str, Any]]:
    ids0 = {m.get("id") for m in ((s0.get("apps", {}).get("mail", {}) or {}).get("mails", []) or []) if isinstance(m, dict)}
    return [
        m for m in ((s1.get("apps", {}).get("mail", {}) or {}).get("mails", []) or [])
        if isinstance(m, dict) and m.get("id") not in ids0 and m.get("folder") == folder
    ]


def tbsg_cart_deltas(s0: Dict[str, Any], s1: Dict[str, Any]) -> Dict[str, int]:
    def _cnt(st: Dict[str, Any]) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for l in ((st.get("apps", {}).get("tbsg", {}) or {}).get("cart", []) or []):
            if isinstance(l, dict):
                iid = str(l.get("itemId") or "")
                out[iid] = out.get(iid, 0) + int(l.get("qty") or 0)
        return out
    m0, m1 = _cnt(s0), _cnt(s1)
    return {k: m1.get(k, 0) - m0.get(k, 0) for k in set(m0) | set(m1) if m1.get(k, 0) != m0.get(k, 0)}


def luckin_cart_deltas(s0: Dict[str, Any], s1: Dict[str, Any]) -> Dict[str, int]:
    def _cnt(st: Dict[str, Any]) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for l in ((st.get("apps", {}).get("luckin", {}) or {}).get("cart", []) or []):
            if isinstance(l, dict):
                pid = str(l.get("productId") or "")
                out[pid] = out.get(pid, 0) + int(l.get("quantity") or 0)
        return out
    m0, m1 = _cnt(s0), _cnt(s1)
    return {k: m1.get(k, 0) - m0.get(k, 0) for k in set(m0) | set(m1) if m1.get(k, 0) != m0.get(k, 0)}


def gui_slack_send_steps(conv_id: str, text: str) -> List[Dict[str, Any]]:
    is_dm = conv_id.startswith("d_") or conv_id.startswith("g_")
    input_sel = '[data-action="slack.dm.compose.input"], [data-action="slack.channel.compose.input"]'
    send_sel = '[data-action="slack.dm.send.submit"], [data-action="slack.channel.send.submit"]'
    return [
        {"kind": "__GUI_OPEN_ROUTE__", "app": "slack", "route": f"/{'dm' if is_dm else 'channel'}/{conv_id}"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": input_sel},
        {"kind": "gui", "action": "type", "text": text, "clear": True},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": send_sel},
    ]


def gui_luckin_add_steps(product_id: str, taps: int = 1) -> List[Dict[str, Any]]:
    steps: List[Dict[str, Any]] = [
        {"kind": "__GUI_OPEN_ROUTE__", "app": "luckin", "route": f"/product/{product_id}"}
    ]
    for _ in range(taps):
        steps.append({"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="product.cart.add"]'})
    return steps


def gui_tbsg_add_steps(shop_id: str, item_id: str) -> List[Dict[str, Any]]:
    route = f"/retail/{shop_id}" if shop_id == "s_lusen" else f"/shop/{shop_id}"
    return [
        {"kind": "__GUI_OPEN_ROUTE__", "app": "tbsg", "route": route},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="retail.item.add"]'},
    ]


# ==================== v2.1 Extra World Injection Helpers ====================

async def inject_vfs_file(
    page: Any,
    *,
    path: str,
    content: str,
    mime_type: str = "text/plain",
) -> None:
    clean = path.strip().replace("\\", "/").lstrip("/")
    if clean == "Downloads" or clean.startswith("Downloads/"):
        clean = "Download" + clean[len("Downloads"):]
    if clean and not (clean == "sdcard" or clean.startswith("sdcard/")):
        clean = f"sdcard/{clean}"
    canonical = f"/{clean}" if clean else "/sdcard"
    await page.evaluate(
        """async (arg) => {
            if (!window.__SIM_FS__?.write) throw new Error('window.__SIM_FS__.write unavailable');
            await window.__SIM_FS__.write(arg.path, arg.content, { mimeType: arg.mimeType });
            await window.__SIM_FS__.refresh?.();
        }""",
        {"path": canonical, "content": content, "mimeType": mime_type},
    )


async def inject_calendar_events(page: Any, events: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        r"""(list) => {
            const st = window.__SIM__.getState()?.apps?.calendar || {};
            const existing = Array.isArray(st.events) ? [...st.events] : [];
            const toMs = (v) => {
                if (typeof v === 'number' && Number.isFinite(v)) return v;
                if (typeof v === 'string') {
                    // Parse YYYY-MM-DD HH:MM in local simulator timezone
                    const m = v.match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/);
                    if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), 0, 0).getTime();
                    const p = Date.parse(v);
                    if (Number.isFinite(p)) return p;
                }
                return Date.now();
            };
            for (const ev of list) {
                existing.push({
                    type: 'event',
                    description: '',
                    location: '',
                    allDay: false,
                    reminderMinutesBefore: 15,
                    alarmEnabled: false,
                    calendarAccount: 'default',
                    color: '#3B82F6',
                    ...ev,
                    startTs: toMs(ev.startTs ?? ev.start),
                    endTs: toMs(ev.endTs ?? ev.end),
                });
            }
            window.__SIM__.setState({ apps: { calendar: { events: existing } } });
        }""",
        events,
    )


async def inject_notes_todos(page: Any, todos: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        """(list) => {
            const st = window.__SIM__.getState()?.apps?.notes || {};
            const existing = Array.isArray(st.todos) ? [...st.todos] : [];
            const now = Date.now();
            for (const t of list) {
                existing.unshift({
                    completed: false,
                    createdAt: now - 3600000,
                    ...t,
                });
            }
            window.__SIM__.setState({ apps: { notes: { todos: existing } } });
        }""",
        todos,
    )


def vfs_paths(state: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    nodes = ((state.get("os", {}).get("fileSystem", {}) or {}).get("nodes", []) or [])
    return {str(n.get("path") or ""): n for n in nodes if isinstance(n, dict) and n.get("path")}


def new_slack_channels(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {c.get("id") for c in ((s0.get("apps", {}).get("slack", {}) or {}).get("conversations", []) or []) if isinstance(c, dict)}
    return [
        c for c in ((s1.get("apps", {}).get("slack", {}) or {}).get("conversations", []) or [])
        if isinstance(c, dict) and c.get("id") not in ids0
    ]


def starred_drive_ids(state: Dict[str, Any]) -> set[str]:
    return {str(x) for x in ((state.get("apps", {}).get("googledrive", {}) or {}).get("starredIds", []) or [])}


def world_city_ids(state: Dict[str, Any]) -> set[str]:
    clk = state.get("apps", {}).get("clock", {}) or {}
    ids = set(str(x) for x in (clk.get("selectedCityIds", []) or []))
    for c in (clk.get("selectedCities", []) or []):
        if isinstance(c, dict) and c.get("id"):
            ids.add(str(c["id"]))
        elif isinstance(c, str):
            ids.add(c)
    return ids


def new_calendar_events(s0: Dict[str, Any], s1: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids0 = {e.get("id") for e in ((s0.get("apps", {}).get("calendar", {}) or {}).get("events", []) or []) if isinstance(e, dict)}
    return [
        e for e in ((s1.get("apps", {}).get("calendar", {}) or {}).get("events", []) or [])
        if isinstance(e, dict) and e.get("id") not in ids0
    ]


def has_persisted_calendar_event(
    s0: Dict[str, Any],
    s1: Dict[str, Any],
    *,
    date_ymd: str,
    start_hm: Tuple[int, int],
    end_hm: Optional[Tuple[int, int]] = None,
) -> bool:
    """Strictly verifies a NEW persisted calendar event in `s1` at the exact date and start/end time.

    Supports both MobileGym++ epoch-ms `startTs`/`endTs` (evaluated in local TZ and UTC+8/UTC
    so offline re-grading works across machines) and ISO string `start`/`end` formats.
    """
    from datetime import datetime, timedelta, timezone

    sh, sm = start_hm
    start_str = f"{sh:02d}:{sm:02d}"
    end_str = f"{end_hm[0]:02d}:{end_hm[1]:02d}" if end_hm is not None else None
    tz_candidates = [None, timezone(timedelta(hours=8)), timezone.utc]

    for ev in new_calendar_events(s0, s1):
        st_ts = ev.get("startTs")
        en_ts = ev.get("endTs")
        if isinstance(st_ts, (int, float)) and st_ts > 1_000_000_000_000:
            for tz in tz_candidates:
                dt_s = datetime.fromtimestamp(st_ts / 1000.0) if tz is None else datetime.fromtimestamp(st_ts / 1000.0, tz=tz)
                if dt_s.strftime("%Y-%m-%d") == date_ymd and (dt_s.hour, dt_s.minute) == (sh, sm):
                    if end_hm is None:
                        return True
                    if isinstance(en_ts, (int, float)) and en_ts > st_ts:
                        dt_e = datetime.fromtimestamp(en_ts / 1000.0) if tz is None else datetime.fromtimestamp(en_ts / 1000.0, tz=tz)
                        if dt_e.strftime("%Y-%m-%d") == date_ymd and (dt_e.hour, dt_e.minute) == end_hm:
                            return True
        # Fallback for string-formatted start/end fields (never matches missing/empty events)
        s_raw = str(ev.get("start") or ev.get("startTime") or "")
        e_raw = str(ev.get("end") or ev.get("endTime") or "")
        d_raw = str(ev.get("date") or "")
        if (date_ymd in s_raw or d_raw == date_ymd) and start_str in s_raw:
            if end_str is None or end_str in e_raw:
                return True
    return False
