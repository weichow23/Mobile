"""Shared world-seeding, state-diff wave, and verification helpers for MobileHarbor-Frontier v2.0.

All v2.0 tasks are Pure-GUI (`v2_pure_gui`), zero-spoiler, cross-lab authored, and verified
strictly via deterministic state diffs + CommitGate ledger + causal wave latches.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from tasks._visual_assets import inject_vfs_png, render_document_card_png, render_schedule_grid_png


def has_fired_wave(ctx: Dict[str, Any], wave_id: str) -> bool:
    for rec in ctx.get("action_history") or []:
        act = rec.get("action") or {}
        if act.get("kind") == "system_wave" and act.get("wave_id") == wave_id:
            return True
    return False


async def inject_v2_card_png(
    page: Any,
    *,
    filename: str,
    header: str,
    subheader: str = "",
    rows: Sequence[Dict[str, Any]],
    footer_lines: Sequence[str] = (),
    stamp: Optional[Tuple[str, str]] = None,
    accent_bg: str = "#0f172a",
) -> None:
    png = render_document_card_png(
        header=header,
        subheader=subheader,
        rows=rows,
        footer_lines=footer_lines,
        stamp=stamp,
        accent_bg=accent_bg,
    )
    await inject_vfs_png(page, path=f"/sdcard/Pictures/Screenshots/{filename}", png_bytes=png)


async def inject_v2_grid_png(
    page: Any,
    *,
    filename: str,
    title: str,
    subtitle: str,
    columns: Sequence[str],
    rows: Sequence[Tuple[str, Sequence[Tuple[str, str]]]],
    legend: Sequence[Tuple[str, str]],
    notes: Sequence[str] = (),
) -> None:
    png = render_schedule_grid_png(
        title=title,
        subtitle=subtitle,
        columns=columns,
        rows=rows,
        legend=legend,
        notes=notes,
    )
    await inject_vfs_png(page, path=f"/sdcard/Pictures/Screenshots/{filename}", png_bytes=png)


async def inject_mail_draft(
    page: Any,
    *,
    mail_id: str,
    to_addrs: List[str],
    subject: str,
    paragraphs: List[str],
    account_id: str = "school",
    attachments: Optional[List[Dict[str, Any]]] = None,
    age_ms: int = 120000,
) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.mail || {};
            const mails = Array.isArray(st.mails) ? [...st.mails] : [];
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            mails.unshift({
                id: arg.mail_id,
                accountId: arg.account_id,
                folder: 'drafts',
                from: { name: 'Me', address: 'me@ourco.test' },
                to: (arg.to_addrs || []).map(a => ({ name: '', address: a })),
                cc: [],
                subject: arg.subject,
                preview: (arg.paragraphs[0] || '').slice(0, 90),
                body: arg.paragraphs.map(t => ({ type: 'text', text: t })),
                timestamp: now - arg.age_ms,
                isRead: true,
                flagged: false,
                attachments: arg.attachments || [],
            });
            window.__SIM__.setState({ apps: { mail: { ...st, mails } } });
        }""",
        {
            "mail_id": mail_id,
            "to_addrs": to_addrs,
            "subject": subject,
            "paragraphs": paragraphs,
            "account_id": account_id,
            "attachments": attachments or [],
            "age_ms": age_ms,
        },
    )


async def inject_clock_alarms(page: Any, alarms: List[Dict[str, Any]], *, replace: bool = False) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.clock || {};
            const base = arg.replace ? [] : (Array.isArray(st.alarms) ? [...st.alarms] : []);
            const next = [...arg.alarms.map(a => ({
                repeat: 'once',
                vibrate: true,
                autoDelete: false,
                enabled: false,
                note: '',
                ...a,
            })), ...base];
            window.__SIM__.setState({ apps: { clock: { ...st, alarms: next } } });
        }""",
        {"alarms": alarms, "replace": replace},
    )


async def inject_drive_clean(page: Any, items: List[Dict[str, Any]]) -> None:
    """Injects clean Google Drive folders/files visible at root My Drive & subfolders.

    Populates `item.preview = { kind: 'doc', title, paragraphs }` automatically from
    `previewText` / `description` / `content` so Google Drive's PreviewPage renders
    every text/PDF document's full body cleanly in Pure-GUI mode.
    """
    await page.evaluate(
        """(list) => {
            const st = window.__SIM__.getState()?.apps?.googledrive || {};
            const existing = { ...(st.items || {}) };
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            for (const it of list) {
                const kind = it.kind || 'pdf';
                const rawBody = String(it.previewText || it.content || it.description || '').trim();
                let preview = it.preview;
                if (!preview && kind !== 'folder' && rawBody) {
                    const paras = rawBody.split(/\\n+/).map(s => s.trim()).filter(Boolean);
                    preview = { kind: 'doc', title: it.name || it.id, paragraphs: paras.length ? paras : [rawBody] };
                }
                existing[it.id] = {
                    kind,
                    parentId: it.parentId ?? null,
                    modifiedAt: it.modifiedAt ?? (now - 3600000),
                    createdAt: it.createdAt ?? (now - 7200000),
                    size: kind === 'folder' ? 0 : (it.size ?? 42000),
                    uploadedByMe: true,
                    ownerName: it.ownerName ?? null,
                    color: it.color ?? (kind === 'folder' ? '#5F6368' : null),
                    sharedFolder: false,
                    description: it.description ?? '',
                    previewText: it.previewText ?? it.content ?? '',
                    collaborators: it.collaborators ?? [],
                    linkAccess: it.linkAccess ?? 'restricted',
                    linkRole: it.linkRole ?? 'viewer',
                    ...it,
                    ...(preview ? { preview } : {}),
                };
            }
            window.__SIM__.setState({ apps: { googledrive: { ...st, items: existing } } });
        }""",
        items,
    )


async def inject_railway_orders_v2(page: Any, orders: List[Dict[str, Any]]) -> None:
    """Injects Railway 12306 orders matching PaidOrdersPage & OrderDetailPage schema
    (status='completed', valid tickets[], createTime) so they always render visibly in GUI."""
    await page.evaluate(
        """(list) => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const cur = Array.isArray(st.orders) ? st.orders : [];
            const ids = new Set(list.map(o => o.id));
            const mapped = list.map((o, idx) => ({
                status: 'completed',
                createTime: '2026-11-29T10:00:00Z',
                tickets: [
                    {
                        passengerName: 'Me',
                        ticketType: '成人票',
                        seatType: '二等座',
                        seatNo: `0${(idx % 8) + 1}车 06A号`,
                        price: 180,
                    },
                ],
                ...o,
                status: (o.status === 'completed' || o.status === 'pending' || o.status === 'cancelled') ? o.status : 'completed',
            }));
            window.__SIM__.setState({
                apps: {
                    railway12306: {
                        ...st,
                        orders: [...mapped, ...cur.filter(o => !ids.has(o.id))],
                    },
                },
            });
        }""",
        orders,
    )


async def inject_kapi_bills_v2(page: Any, bills: List[Dict[str, Any]], *, clear_existing: bool = False) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.kapi || {};
            const base = arg.clear_existing ? [] : (Array.isArray(st.bills) ? [...st.bills] : []);
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            const ledgerId = st.currentLedgerId || (st.ledgers?.[0]?.id) || 'l_main';
            const mapped = arg.bills.map((b, idx) => ({
                type: 'expense',
                categoryId: 'c_other',
                categoryName: b.categoryName || 'Travel',
                icon: 'IcCatOther',
                color: '#4F7CFF',
                amount: Number(b.amount || 0),
                note: b.note || '',
                date: b.date ?? (now - (idx + 1) * 1800000),
                ledgerId,
                accountId: null,
                tags: b.tags || [],
                images: [],
                ...b,
            }));
            window.__SIM__.setState({ apps: { kapi: { ...st, bills: [...mapped, ...base] } } });
        }""",
        {"bills": bills, "clear_existing": clear_existing},
    )


async def inject_spotify_v2(
    page: Any,
    *,
    tracks: List[Dict[str, Any]],
    playlists: List[Dict[str, Any]],
) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.spotify || {};
            const existingQ = Array.isArray(st.queue) ? [...st.queue] : [];
            const existingP = Array.isArray(st.customPlaylists) ? [...st.customPlaylists] : [];
            const liked = Array.isArray(st.likedSongs) ? [...st.likedSongs] : [];
            // Put tracks into likedSongs & queue so they are immediately discoverable in Library / Search
            window.__SIM__.setState({
                apps: {
                    spotify: {
                        ...st,
                        queue: [...arg.tracks, ...existingQ],
                        likedSongs: [...arg.tracks, ...liked],
                        customPlaylists: [...arg.playlists, ...existingP],
                    }
                }
            });
        }""",
        {"tracks": tracks, "playlists": playlists},
    )


async def inject_alipay_v2(
    page: Any,
    *,
    balance_yuan: float = 25000.0,
    contacts: List[Dict[str, Any]],
    transfer_records: List[Dict[str, Any]],
) -> None:
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.alipay || {};
            const recs = Array.isArray(st.transferRecords) ? [...st.transferRecords] : [];
            const curContacts = Array.isArray(st.contacts) ? [...st.contacts] : [];
            const curBal = st.balance || {};
            const mappedContacts = (arg.contacts || []).map((c, idx) => ({
                id: c.id || ('c_v2_' + idx),
                name: c.name || 'Contact',
                phone: c.phone || c.account || '',
                account: c.account || c.phone || '',
                info: c.info || c.name || '',
                avatar: c.avatar || '',
                verified: c.verified ?? true,
                gender: c.gender || 'male',
            }));
            window.__SIM__.setState({
                apps: {
                    alipay: {
                        ...st,
                        language: 'en',
                        balance: { ...curBal, available: arg.balance_yuan, total: arg.balance_yuan },
                        transferRecords: [...arg.transfer_records, ...recs],
                        contacts: [...mappedContacts, ...curContacts],
                    }
                }
            });
        }""",
        {
            "balance_yuan": balance_yuan,
            "contacts": contacts,
            "transfer_records": transfer_records,
        },
    )


async def inject_slack_v2(
    page: Any,
    *,
    extra_users: Optional[List[Dict[str, Any]]] = None,
    extra_convs: Optional[List[Dict[str, Any]]] = None,
    extra_messages: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Frontier v2.0 Pure-GUI Slack injector matching mgpp/apps/Slack/types.ts:
    normalizes `conversationId -> convId`, `senderId -> userId`, sets `sectionId`,
    `createdTs`, `archived`, `handle`, `email`, and simulated OS time so every channel/DM
    appears on Slack Home and opens with full messages & zero `Invalid time value` crashes.
    """
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.slack || {};
            const now = (window.__OS__?.time?.now?.()) || Date.now();
            const users = Array.isArray(st.users) ? [...st.users] : [];
            const convs = Array.isArray(st.conversations)
                ? st.conversations.map((c) => (c && (!c.createdTs || !c.sectionId) ? {
                    ...c,
                    sectionId: c.sectionId || (c.kind === 'channel' ? 's_channels' : 's_dms'),
                    archived: c.archived ?? false,
                    memberSuggestion: c.memberSuggestion ?? true,
                    creatorId: c.creatorId || 'u_me',
                    createdTs: c.createdTs || (now - 86400000),
                } : c))
                : [];
            const msgs = Array.isArray(st.messages) ? [...st.messages] : [];

            for (const u of (arg.users || [])) {
                const idx = users.findIndex((x) => x && x.id === u.id);
                const disp = u.displayName || u.name || 'User';
                const handle = u.handle || disp.toLowerCase().replace(/[^a-z0-9]+/g, '.').replace(/^\\.|\\.$/g, '') || u.id;
                const obj = {
                    handle,
                    displayName: disp,
                    title: u.title || '',
                    email: u.email || `${handle}@ourco.test`,
                    avatarColor: 'avatarBlue',
                    initial: disp.slice(0, 1).toUpperCase(),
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
                const kind = c.kind || 'channel';
                const sectionId = c.sectionId || (kind === 'channel' ? 's_channels' : 's_dms');
                const obj = {
                    kind,
                    sectionId,
                    isPrivate: kind === 'dm',
                    topic: '',
                    description: '',
                    memberIds: ['u_me'],
                    muted: false,
                    starred: false,
                    archived: false,
                    memberSuggestion: true,
                    creatorId: 'u_me',
                    createdTs: now - 86400000,
                    unreadCount: 0,
                    hasUnread: false,
                    draft: '',
                    lastActivityTs: now - 60000,
                    lastReadTs: now - 3600000,
                    ...c,
                };
                if (idx >= 0) convs[idx] = { ...convs[idx], ...obj };
                else convs.unshift(obj);
            }
            for (const m of (arg.msgs || [])) {
                const convId = m.convId || m.conversationId || '';
                const userId = m.userId || m.senderId || 'u_me';
                const msgTs = (typeof m.ts === 'number' && !Number.isNaN(m.ts)) ? m.ts : (now - (m.ageMs || 60000));
                msgs.push({
                    edited: false,
                    reactions: [],
                    attachments: [],
                    threadParentId: null,
                    replyCount: 0,
                    replyUserIds: [],
                    pinned: false,
                    saved: false,
                    isMention: false,
                    system: false,
                    deleted: false,
                    bigEmoji: false,
                    quote: null,
                    alsoSent: false,
                    ...m,
                    convId,
                    userId,
                    ts: msgTs,
                });
                const cIdx = convs.findIndex((x) => x && x.id === convId);
                if (cIdx >= 0) {
                    convs[cIdx] = {
                        ...convs[cIdx],
                        lastActivityTs: Math.max(Number(convs[cIdx].lastActivityTs || 0), msgTs),
                        hasUnread: true,
                        unreadCount: Math.max(Number(convs[cIdx].unreadCount || 0), 1),
                    };
                }
            }
            window.__SIM__.setState({ apps: { slack: { ...st, users, conversations: convs, messages: msgs } } });
        }""",
        {"users": extra_users or [], "convs": extra_convs or [], "msgs": extra_messages or []},
    )


async def inject_wechat_v2(
    page: Any,
    *,
    contacts: List[Dict[str, Any]],
    chats: Optional[List[Dict[str, Any]]] = None,
    moments: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Frontier v2.0 Pure-GUI WeChat injector matching mgpp/apps/WeChat/types.ts:
    normalizes `id -> wxid` on contacts and `contactId -> id` + `user` object on chats."""
    norm_contacts: List[Dict[str, Any]] = []
    by_wxid: Dict[str, Dict[str, Any]] = {}
    for c in contacts:
        wxid = c.get("wxid") or c.get("id") or c.get("name", "wx_contact")
        nc = {
            "wxid": wxid,
            "avatar": "",
            "category": "Contacts",
            "alias": c.get("name", ""),
            "memo": "",
            "region": "US",
            "gender": "other",
            "isBlacklisted": False,
            **c,
            "wxid": wxid,
        }
        norm_contacts.append(nc)
        by_wxid[wxid] = nc
    if chats is None:
        norm_chats = [
            {
                "id": c["wxid"],
                "user": {"wxid": c["wxid"], "name": c["name"], "avatar": c.get("avatar", "")},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [],
            }
            for c in norm_contacts
        ]
    else:
        norm_chats = []
        for ch in chats:
            cid = ch.get("id") or ch.get("contactId") or ""
            ci = by_wxid.get(cid, {})
            user_obj = ch.get("user") or {"wxid": cid, "name": ci.get("name") or cid, "avatar": ci.get("avatar", "")}
            norm_chats.append(
                {
                    "id": cid,
                    "user": user_obj,
                    "isMuted": False,
                    "isSticky": False,
                    "isAlert": False,
                    **ch,
                    "id": cid,
                    "user": user_obj,
                }
            )
    patch: Dict[str, Any] = {
        "contacts": norm_contacts,
        "chats": norm_chats,
        "textMomentDraft": {"content": "", "location": ""},
    }
    if moments is not None:
        patch["moments"] = moments
    await page.evaluate(
        """(patch) => {
            const st = window.__SIM__.getState()?.apps?.wechat || {};
            window.__SIM__.setState({ apps: { wechat: { ...st, ...patch } } });
        }""",
        patch,
    )


def find_mail_by_id(state: Dict[str, Any], mail_id: str) -> Optional[Dict[str, Any]]:
    for m in (state.get("apps", {}).get("mail", {}).get("mails") or []):
        if str(m.get("id")) == mail_id:
            return m
    return None


def find_kapi_bill_by_id(state: Dict[str, Any], bill_id: str) -> Optional[Dict[str, Any]]:
    for b in (state.get("apps", {}).get("kapi", {}).get("bills") or []):
        if str(b.get("id")) == bill_id:
            return b
    return None


def find_dida_task_by_id(state: Dict[str, Any], task_id: str) -> Optional[Dict[str, Any]]:
    for t in (state.get("apps", {}).get("dida", {}).get("tasks") or []):
        if str(t.get("id")) == task_id:
            return t
    return None


def find_cal_event_by_id(state: Dict[str, Any], event_id: str) -> Optional[Dict[str, Any]]:
    for e in (state.get("apps", {}).get("calendar", {}).get("events") or []):
        if str(e.get("id")) == event_id:
            return e
    return None


def find_alarm_by_id(state: Dict[str, Any], alarm_id: str) -> Optional[Dict[str, Any]]:
    for a in (state.get("apps", {}).get("clock", {}).get("alarms") or []):
        if str(a.get("id")) == alarm_id:
            return a
    return None
