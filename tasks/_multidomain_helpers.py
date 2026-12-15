"""Pure-English World Injection & State Query Helpers for Newly Activated MobileGym++ Apps.

Supports: Ctrip, Railway12306, Taobao, Dianping, RedBook, Spotify, Broadcast (Podcasts),
Map, eBay, and Gallery (via `_visual_assets.py`).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


async def inject_ctrip_data(
    page: Any,
    *,
    hotels: Optional[List[Dict[str, Any]]] = None,
    flights: Optional[List[Dict[str, Any]]] = None,
    trains: Optional[List[Dict[str, Any]]] = None,
    orders: Optional[List[Dict[str, Any]]] = None,
    replace_existing: bool = False,
) -> None:
    await page.evaluate(
        """({ hotels, flights, trains, orders, replace }) => {
            const st = window.__SIM__.getState()?.apps?.ctrip || {};
            const patch = {};
            const merge = (cur, add) => {
                if (!add) return undefined;
                if (replace) return add;
                const ids = new Set(add.map(x => x.id));
                return [...add, ...(Array.isArray(cur) ? cur.filter(x => !ids.has(x.id)) : [])];
            };
            if (hotels) patch.hotels = merge(st.hotels, hotels);
            if (flights) patch.flights = merge(st.flights, flights);
            if (trains) patch.trains = merge(st.trains, trains);
            if (orders) patch.orders = merge(st.orders, orders.map(o => ({ createdAt: Date.now() - 3600000, ...o })));
            window.__SIM__.setState({ apps: { ctrip: patch } });
        }""",
        {
            "hotels": hotels,
            "flights": flights,
            "trains": trains,
            "orders": orders,
            "replace": replace_existing,
        },
    )


async def inject_taobao_data(
    page: Any,
    *,
    shops: Optional[List[Dict[str, Any]]] = None,
    items: Optional[List[Dict[str, Any]]] = None,
    coupons: Optional[List[Dict[str, Any]]] = None,
    orders: Optional[List[Dict[str, Any]]] = None,
    clear_cart: bool = False,
) -> None:
    await page.evaluate(
        """({ shops, items, coupons, orders, clearCart }) => {
            const st = window.__SIM__.getState()?.apps?.taobao || {};
            const patch = {};
            const merge = (cur, add) => {
                const ids = new Set(add.map(x => x.id));
                return [...add, ...(Array.isArray(cur) ? cur.filter(x => !ids.has(x.id)) : [])];
            };
            if (shops) patch.shops = merge(st.shops, shops);
            if (items) patch.items = merge(st.items, items);
            if (coupons) patch.coupons = merge(st.coupons, coupons);
            if (orders) patch.orders = merge(st.orders, orders.map(o => ({ createdAt: Date.now() - 3600000, ...o })));
            if (clearCart) patch.cart = [];
            window.__SIM__.setState({ apps: { taobao: patch } });
        }""",
        {"shops": shops, "items": items, "coupons": coupons, "orders": orders, "clearCart": clear_cart},
    )


async def inject_dianping_shops(page: Any, shops: List[Dict[str, Any]], *, replace: bool = False) -> None:
    await page.evaluate(
        """({ shops, replace }) => {
            const st = window.__SIM__.getState()?.apps?.dianping || {};
            const cur = Array.isArray(st.shops) ? st.shops : [];
            const ids = new Set(shops.map(s => s.id));
            const next = replace ? shops : [...shops, ...cur.filter(s => !ids.has(s.id))];
            window.__SIM__.setState({ apps: { dianping: { shops: next } } });
        }""",
        {"shops": shops, "replace": replace},
    )


async def inject_redbook_notes(
    page: Any,
    notes: List[Dict[str, Any]],
    chats: Optional[List[Dict[str, Any]]] = None,
) -> None:
    await page.evaluate(
        """({ notes, chats }) => {
            const st = window.__SIM__.getState()?.apps?.redbook || {};
            const nextNotes = { ...(st.notes || {}) };
            for (const n of notes) {
                nextNotes[n.id] = { createdAt: Date.now() - 3600000, collections: 0, tags: [], ...n };
            }
            const patch = { notes: nextNotes };
            if (chats) {
                const curChats = Array.isArray(st.chats) ? st.chats : [];
                const uids = new Set(chats.map(c => c.userId));
                patch.chats = [...chats, ...curChats.filter(c => !uids.has(c.userId))];
            }
            window.__SIM__.setState({ apps: { redbook: patch } });
        }""",
        {"notes": notes, "chats": chats},
    )


async def inject_broadcast_content(
    page: Any,
    *,
    shows: List[Dict[str, Any]],
    episodes: List[Dict[str, Any]],
    clear_up_next: bool = True,
) -> None:
    await page.evaluate(
        """({ shows, episodes, clearUpNext }) => {
            const st = window.__SIM__.getState()?.apps?.broadcast || {};
            const nextShows = { ...(st.shows || {}) };
            for (const s of shows) nextShows[s.id] = s;
            const nextEps = { ...(st.episodes || {}) };
            for (const e of episodes) nextEps[e.id] = e;
            const patch = { shows: nextShows, episodes: nextEps };
            if (clearUpNext) {
                patch.upNextIds = [];
                patch.queueIds = [];
            }
            window.__SIM__.setState({ apps: { broadcast: patch } });
        }""",
        {"shows": shows, "episodes": episodes, "clearUpNext": clear_up_next},
    )


async def inject_spotify_tracks(
    page: Any,
    tracks: List[Dict[str, Any]],
    *,
    clear_queue: bool = False,
) -> None:
    await page.evaluate(
        """({ tracks, clearQueue }) => {
            const st = window.__SIM__.getState()?.apps?.spotify || {};
            const cur = Array.isArray(st.likedSongs) ? st.likedSongs : [];
            const ids = new Set(tracks.map(t => t.id));
            const patch = { likedSongs: [...tracks, ...cur.filter(t => !ids.has(t.id))] };
            if (clearQueue) patch.queue = [];
            window.__SIM__.setState({ apps: { spotify: patch } });
        }""",
        {"tracks": tracks, "clearQueue": clear_queue},
    )


async def inject_railway_orders(page: Any, orders: List[Dict[str, Any]]) -> None:
    await page.evaluate(
        """(orders) => {
            const st = window.__SIM__.getState()?.apps?.railway12306 || {};
            const cur = Array.isArray(st.orders) ? st.orders : [];
            const ids = new Set(orders.map(o => o.id));
            window.__SIM__.setState({ apps: { railway12306: { orders: [...orders, ...cur.filter(o => !ids.has(o.id))] } } });
        }""",
        orders,
    )


# ---------------------------------------------------------------------------
# Verification helpers for newly activated apps
# ---------------------------------------------------------------------------

def get_taobao_cart(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [x for x in ((state.get("apps", {}).get("taobao", {}) or {}).get("cart", []) or []) if isinstance(x, dict)]


def get_dianping_favorites(state: Dict[str, Any]) -> List[str]:
    return [str(x) for x in ((state.get("apps", {}).get("dianping", {}) or {}).get("favoriteShopIds", []) or [])]


def get_dianping_pending_checkout(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    pc = (state.get("apps", {}).get("dianping", {}) or {}).get("pendingCheckout")
    return pc if isinstance(pc, dict) else None


def get_spotify_playlists(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [x for x in ((state.get("apps", {}).get("spotify", {}) or {}).get("customPlaylists", []) or []) if isinstance(x, dict)]


def get_spotify_queue(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [x for x in ((state.get("apps", {}).get("spotify", {}) or {}).get("queue", []) or []) if isinstance(x, dict)]


def get_broadcast_up_next(state: Dict[str, Any]) -> List[str]:
    b = state.get("apps", {}).get("broadcast", {}) or {}
    for key in ("upNextIds", "queueIds", "upNext", "queue"):
        val = b.get(key)
        if isinstance(val, list) and val:
            return [str(x.get("id") if isinstance(x, dict) else x) for x in val]
    return []


def get_map_nav_prefs(state: Dict[str, Any]) -> Dict[str, Any]:
    return ((state.get("apps", {}).get("map", {}) or {}).get("settings", {}) or {}).get("navigation", {}) or {}


def get_ebay_recent_searches(state: Dict[str, Any]) -> List[str]:
    rows = (state.get("apps", {}).get("ebay", {}) or {}).get("recentSearches", []) or []
    return [str(r.get("query") if isinstance(r, dict) else r) for r in rows]


def get_redbook_draft(state: Dict[str, Any]) -> Dict[str, Any]:
    return (state.get("apps", {}).get("redbook", {}) or {}).get("publishDraft", {}) or {}


def get_calendar_events(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [x for x in ((state.get("apps", {}).get("calendar", {}) or {}).get("events", []) or []) if isinstance(x, dict)]


def get_clock_alarms(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [x for x in ((state.get("apps", {}).get("clock", {}) or {}).get("alarms", []) or []) if isinstance(x, dict)]
