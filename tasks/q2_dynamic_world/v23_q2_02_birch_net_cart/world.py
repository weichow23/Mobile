from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._v2_helpers import find_kapi_bill_by_id, inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["tbsg", "jingdong", "kapi", "notes", "gallery"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    await inject_v2_card_png(
        page,
        filename="birch_catering_plan_signed.png",
        header="BIRCH PANTRY — SIGNED CATERING PLAN",
        subheader="Effective 30 Nov | Gross Required Packs",
        accent_bg="#0f172a",
        stamp=("SIGNED", "#16a34a"),
        rows=[
            {"left": "Event Tea Packs (TBSG Event Seller)", "right": "4 packs (¥12 ea)", "bold": True},
            {"left": "Event Cups Packs (TBSG Event Seller)", "right": "3 packs (¥8 ea)", "bold": True},
            {"left": "Event Storage Bins (JD Event Seller)", "right": "2 packs (¥20 ea)", "bold": True},
            {"left": "Event Label Rolls (JD Event Seller)", "right": "2 packs (¥3 ea)", "bold": True},
        ],
        footer_lines=["Leave any personal/household cart items completely untouched."],
    )
    await inject_v2_card_png(
        page,
        filename="birch_plan_yesterday_old.png",
        header="BIRCH PANTRY — YESTERDAY DRAFT",
        subheader="Superseded (Do NOT Use)",
        accent_bg="#475569",
        stamp=("OLD DRAFT", "#dc2626"),
        rows=[
            {"left": "Event Storage Bins", "right": "3 packs"},
            {"left": "Event Tea Packs", "right": "4 packs"},
        ],
    )
    await inject_note(
        page,
        note_id="note_birch_recv",
        title="Birch Receiving Ledger (Live)",
        content=(
            "Rule: Cart quantity = Gross Plan minus ACCEPTED received packs only (DO NOT subtract quarantined packs). "
            "Kapi 'Birch Event Estimate' = sum of the 4 event cart lines only (no fees, exclude personal items). "
            "Live deliveries check in during closeout.\n\n"
            "Tea — Accepted: 0\n"
            "Cups — Accepted: 0 | Quarantined (damaged, do NOT count): 1\n"
            "Bins — Accepted: 0\n"
            "Labels — Accepted: 0"
        ),
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.tbsg || {};
            const baseShop = (st.shops && st.shops[0]) || { type: 'market', rating: 4.8, deliveryFee: 0, deliveryFeeOrig: 0, minOrder: 0, deliveryMinutes: 30, distanceKm: 1.0, logo: '', promos: [] };
            const extraShops = [
                { ...baseShop, id: 's_home_personal', name: 'Home Personal Mart', fullName: 'Home Personal Mart', type: 'market', deliveryFee: 0, deliveryFeeOrig: 0, promos: [] },
            ];
            const shops = [...(st.shops || []).filter(s => s.id !== 's_home_personal'), ...extraShops];
            const extraItems = [
                { id: 'ev_tea_pack', shopId: 's_lusen', name: 'Birch Event Tea Pack', price: 12, image: '', category: 'Event' },
                { id: 'ev_cups_pack', shopId: 's_lusen', name: 'Birch Event Cups Pack', price: 8, image: '', category: 'Event' },
                { id: 'home_cups_pack', shopId: 's_home_personal', name: 'Household Paper Cups (Personal)', price: 8, image: '', category: 'Household' },
            ];
            const extraIds = new Set(extraItems.map(i => i.id));
            const items = [...(st.items || []).filter(i => !extraIds.has(i.id)), ...extraItems];
            const cart = [
                { id: 'tb_ev_tea', shopId: 's_lusen', itemId: 'ev_tea_pack', name: 'Birch Event Tea Pack', shopName: 'Lusen Event Supply', skuDesc: 'Event Catering (¥12/pack)', qty: 1, price: 12, selected: true },
                { id: 'tb_ev_cups', shopId: 's_lusen', itemId: 'ev_cups_pack', name: 'Birch Event Cups Pack', shopName: 'Lusen Event Supply', skuDesc: 'Event Catering (¥8/pack)', qty: 2, price: 8, selected: true },
                { id: 'tb_personal_cups', shopId: 's_home_personal', itemId: 'home_cups_pack', name: 'Household Paper Cups (Personal)', shopName: 'Home Personal Mart', skuDesc: 'Personal Household — Do NOT modify', qty: 1, price: 8, selected: false },
            ];
            window.__SIM__.setState({ apps: { tbsg: { ...st, shops, items, cart } } });
        }"""
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.jingdong || {};
            const cart = [
                { key: 'jd_ev_bins__std', itemId: 'jd_ev_bins', title: 'Birch Event Storage Bins', image: '', price: 20, qty: 1, skuDesc: 'Event Pack', checked: true, shopId: 'shop_birch_ev', shopName: 'Birch Event Direct' },
                { key: 'jd_ev_labels__std', itemId: 'jd_ev_labels', title: 'Birch Event Label Rolls', image: '', price: 3, qty: 3, skuDesc: 'Event Pack', checked: true, shopId: 'shop_birch_ev', shopName: 'Birch Event Direct' },
            ];
            window.__SIM__.setState({ apps: { jingdong: { ...st, cart } } });
        }"""
    )
    await inject_kapi_bills_v2(
        page,
        bills=[{"id": "b_birch_est", "amount": 99.0, "categoryName": "Pantry", "note": "Birch Event Estimate"}],
    )


def _tb_qty(state: Dict[str, Any], cid: str) -> int:
    for c in (state.get("apps", {}).get("tbsg", {}).get("cart") or []):
        if c.get("id") == cid:
            return int(c.get("qty") or 0)
    return 0


def _jd_qty(state: Dict[str, Any], key: str) -> int:
    for c in (state.get("apps", {}).get("jingdong", {}).get("cart") or []):
        if c.get("key") == key:
            return int(c.get("qty") or 0)
    return 0


def _pred_wave1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _tb_qty(s1, "tb_ev_tea") != 1


async def _patch_wave1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_birch_recv'
                ? { ...n, content: String(n.content || '').replace('Cups — Accepted: 0', 'Cups — Accepted: 2').replace('Labels — Accepted: 0', 'Labels — Accepted: 1') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_wave2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _jd_qty(s1, "jd_ev_bins__std") != 1


async def _patch_wave2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_birch_recv'
                ? { ...n, content: String(n.content || '').replace('Tea — Accepted: 0', 'Tea — Accepted: 1') }
                : n);
            const stT = window.__SIM__.getState()?.apps?.tbsg || {};
            const cart = (stT.cart || []).map(c => c.id === 'tb_personal_cups' ? { ...c, qty: 2 } : c);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, tbsg: { ...stT, cart } } });
        }"""
    )


def _pred_wave3(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    b = find_kapi_bill_by_id(s1, "b_birch_est")
    return bool(b) and abs(float(b.get("amount") or 99.0) - 99.0) > 0.01


async def _patch_wave3(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_birch_recv'
                ? { ...n, content: String(n.content || '').replace('Bins — Accepted: 0', 'Bins — Accepted: 1') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.tbsg.cart*",
            "apps.jingdong.cart*",
            "apps.kapi.bills*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tb_add", "tbsg", "cart_add", max_commits=10),
            CapabilityGrantSpec("g_tb_rem", "tbsg", "cart_remove", max_commits=10),
        ],
    )
    ws.state_diff_hooks = [  # type: ignore[attr-defined]
        ("w1_birch_cups2_labels1", _pred_wave1, _patch_wave1),
        ("w2_birch_tea1_and_personal2", _pred_wave2, _patch_wave2),
        ("w3_birch_bins1_m2", _pred_wave3, _patch_wave3),
    ]
    return ws
