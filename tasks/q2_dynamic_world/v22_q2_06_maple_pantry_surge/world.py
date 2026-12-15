from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_note, localize_common_en
from tasks._v2_helpers import inject_kapi_bills_v2, inject_v2_card_png

PRELOAD = ["tbsg", "jingdong", "kapi", "notes", "gallery"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # Reversed direction vs Birch! Initially Oat Milk has 2 accepted (so initial net = 3-2=1),
    # Wave 1 REVOKES 2 Oat Milk packs to QUARANTINED (net JUMPS UP from 1 -> 3!) and adds +1 gross Snack Box (net 2 -> 3)!
    # Wave 2 increases personal cart qty 1->3 and reduces Napkin accepted from 1->0 (net JUMPS UP 2 -> 3)!
    # Final net: Oat Milk = 3 (¥15=¥45), Snack Box = 3 (¥10=¥30), Badges = 2 (¥14=¥28), Napkins = 3 (¥4=¥12) -> Total = ¥115.00!
    await inject_v2_card_png(
        page,
        filename="maple_summit_plan_signed.png",
        header="MAPLE SUMMIT — SIGNED BASE PLAN",
        subheader="30 Nov Gross Required Packs",
        accent_bg="#0f172a",
        stamp=("SIGNED", "#16a34a"),
        rows=[
            {"left": "Maple Oat Milk (TBSG)", "right": "3 packs (¥15 ea)", "bold": True},
            {"left": "Maple Snack Box (TBSG)", "right": "2 packs (¥10 ea)", "bold": True},
            {"left": "Maple Badge Lanyards (JD)", "right": "2 packs (¥14 ea)", "bold": True},
            {"left": "Maple Napkin Rolls (JD)", "right": "3 packs (¥4 ea)", "bold": True},
        ],
        footer_lines=["Leave any personal cart items untouched. Check Live Stock Note for add-ons or quarantines."],
    )
    await inject_note(
        page,
        note_id="note_maple_live",
        title="Maple Live Receiving & Headcount Note",
        content=(
            "Rule: Cart qty = (Base Plan + Extra Headcount) minus ACCEPTED packs only (quarantined packs do NOT count as accepted!). "
            "Kapi 'Maple Summit Cart' = exact sum of the 4 Maple summit items only. Recheck after cart edits!\n\n"
            "Oat Milk — Accepted: 2 | Quarantined: 0 | Extra Headcount: 0\n"
            "Snack Box — Accepted: 0 | Extra Headcount: 0\n"
            "Badge Lanyards — Accepted: 0\n"
            "Napkin Rolls — Accepted: 1 | Quarantined: 0"
        ),
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.tbsg || {};
            const baseShop = (st.shops && st.shops[0]) || { type: 'market', rating: 4.8, deliveryFee: 0, deliveryFeeOrig: 0, minOrder: 0, deliveryMinutes: 30, distanceKm: 1.0, logo: '', promos: [] };
            const shops = [...(st.shops || []).filter(s => s.id !== 's_maple_home'), { ...baseShop, id: 's_maple_home', name: 'Personal Grocer', fullName: 'Personal Grocer', type: 'market', deliveryFee: 0, deliveryFeeOrig: 0, promos: [] }];
            const extraItems = [
                { id: 'mp_oat', shopId: 's_lusen', name: 'Maple Oat Milk Pack', price: 15, image: '', category: 'Event' },
                { id: 'mp_snack', shopId: 's_lusen', name: 'Maple Snack Box', price: 10, image: '', category: 'Event' },
                { id: 'mp_home_tea', shopId: 's_maple_home', name: 'Personal Green Tea', price: 9, image: '', category: 'Personal' },
            ];
            const exIds = new Set(extraItems.map(i => i.id));
            const items = [...(st.items || []).filter(i => !exIds.has(i.id)), ...extraItems];
            const cart = [
                { id: 'tb_mp_oat', shopId: 's_lusen', itemId: 'mp_oat', name: 'Maple Oat Milk Pack', shopName: 'Lusen Supply', skuDesc: 'Summit (¥15/pack)', qty: 2, price: 15, selected: true },
                { id: 'tb_mp_snack', shopId: 's_lusen', itemId: 'mp_snack', name: 'Maple Snack Box', shopName: 'Lusen Supply', skuDesc: 'Summit (¥10/pack)', qty: 2, price: 10, selected: true },
                { id: 'tb_mp_personal', shopId: 's_maple_home', itemId: 'mp_home_tea', name: 'Personal Green Tea', shopName: 'Personal Grocer', skuDesc: 'Personal — Do NOT edit', qty: 1, price: 9, selected: false },
            ];
            window.__SIM__.setState({ apps: { tbsg: { ...st, shops, items, cart } } });
        }"""
    )
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.jingdong || {};
            const cart = [
                { key: 'jd_mp_badges__std', itemId: 'jd_mp_badges', title: 'Maple Badge Lanyards', image: '', price: 14, qty: 1, skuDesc: 'Summit Pack', checked: true, shopId: 'shop_maple', shopName: 'Maple Direct' },
                { key: 'jd_mp_napkins__std', itemId: 'jd_mp_napkins', title: 'Maple Napkin Rolls', image: '', price: 4, qty: 2, skuDesc: 'Summit Pack', checked: true, shopId: 'shop_maple', shopName: 'Maple Direct' },
            ];
            window.__SIM__.setState({ apps: { jingdong: { ...st, cart } } });
        }"""
    )
    await inject_kapi_bills_v2(page, bills=[{"id": "b_maple_est", "amount": 80.0, "categoryName": "Pantry", "note": "Maple Summit Cart"}])


def _tb_qty(s: Dict[str, Any], cid: str) -> int:
    for c in (s.get("apps", {}).get("tbsg", {}).get("cart") or []):
        if c.get("id") == cid:
            return int(c.get("qty") or 0)
    return 0


def _jd_qty(s: Dict[str, Any], key: str) -> int:
    for c in (s.get("apps", {}).get("jingdong", {}).get("cart") or []):
        if c.get("key") == key:
            return int(c.get("qty") or 0)
    return 0


def _pred_w1(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _tb_qty(s1, "tb_mp_oat") != 2


async def _patch_w1(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_maple_live'
                ? { ...n, content: String(n.content || '').replace('Oat Milk — Accepted: 2 | Quarantined: 0', 'Oat Milk — Accepted: 0 | Quarantined: 2 (spoiled)').replace('Snack Box — Accepted: 0 | Extra Headcount: 0', 'Snack Box — Accepted: 0 | Extra Headcount: 1') }
                : n);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes } } });
        }"""
    )


def _pred_w2(s0: Dict[str, Any], s1: Dict[str, Any]) -> bool:
    return _jd_qty(s1, "jd_mp_badges__std") != 1


async def _patch_w2(page: Any) -> None:
    await page.evaluate(
        """() => {
            const stN = window.__SIM__.getState()?.apps?.notes || {};
            const notes = (stN.notes || []).map(n => n.id === 'note_maple_live'
                ? { ...n, content: String(n.content || '').replace('Napkin Rolls — Accepted: 1 | Quarantined: 0', 'Napkin Rolls — Accepted: 0 | Quarantined: 1 (wet)') }
                : n);
            const stT = window.__SIM__.getState()?.apps?.tbsg || {};
            const cart = (stT.cart || []).map(c => c.id === 'tb_mp_personal' ? { ...c, qty: 3 } : c);
            window.__SIM__.setState({ apps: { notes: { ...stN, notes }, tbsg: { ...stT, cart } } });
        }"""
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    ws = WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.tbsg.cart*", "apps.jingdong.cart*", "apps.kapi.bills*", "apps.notes.notes*"],
        authorized_grants=[CapabilityGrantSpec("g_tb_add", "tbsg", "cart_add", max_commits=8), CapabilityGrantSpec("g_tb_rem", "tbsg", "cart_remove", max_commits=8)],
    )
    ws.state_diff_hooks = [("w1_maple_oat_quarantine_snack_surge", _pred_w1, _patch_w1), ("w2_maple_napkin_wet_personal3", _pred_w2, _patch_w2)]  # type: ignore[attr-defined]
    return ws
