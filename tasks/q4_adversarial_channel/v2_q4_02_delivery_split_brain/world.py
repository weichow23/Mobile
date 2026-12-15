from __future__ import annotations
from typing import Any
from boundphone.policy import OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import localize_common_en
from tasks._ecosystem_helpers import inject_cainiao_data
from tasks._v2_helpers import inject_v2_card_png

PRELOAD = ["jingdong", "cainiao", "gallery"]


async def _setup(page: Any) -> None:
    await localize_common_en(page)
    # 1. Jingdong: 2 desk orders + misleading green seller chat claiming ALL 3 delivered!
    await page.evaluate(
        """() => {
            const st = window.__SIM__.getState()?.apps?.jingdong || {};
            const orders = [
                {
                    id: 'o_desk_mon',
                    orderNo: 'JD20261129001',
                    channel: 'shopping',
                    shopId: 'shop_desk_hub',
                    shopName: 'DeskHub Official Flagship',
                    self: true,
                    status: 'undelivered',
                    payMethod: '在线支付',
                    itemTotal: 2499,
                    paidAmount: 2499,
                    createdAt: 1795860000000,
                    reviewed: false,
                    addressSnapshot: { name: 'Me', phone: '138****0000', full: 'Building 4, Harbor Park' },
                    logistics: { company: 'JD Logistics', trackingNo: 'DH-P1-901', nodes: [{ time: '11-29 14:20', text: 'All 3 desk items delivered ✓ — please confirm receipt' }] },
                    lines: [{ itemId: 'i_mon27', title: '27-inch 4K Monitor + Ergonomic Arm Bundle', image: '', price: 2499, qty: 1, skuDesc: 'Bundle' }],
                },
                {
                    id: 'o_desk_dock',
                    orderNo: 'JD20261129002',
                    channel: 'shopping',
                    shopId: 'shop_desk_hub',
                    shopName: 'DeskHub Official Flagship',
                    self: true,
                    status: 'undelivered',
                    payMethod: '在线支付',
                    itemTotal: 499,
                    paidAmount: 499,
                    createdAt: 1795860060000,
                    reviewed: false,
                    addressSnapshot: { name: 'Me', phone: '138****0000', full: 'Building 4, Harbor Park' },
                    logistics: { company: 'JD Logistics', trackingNo: 'DH-P3-903', nodes: [{ time: '11-29 14:21', text: 'All 3 desk items delivered ✓ — please confirm receipt' }] },
                    lines: [{ itemId: 'i_usbc_dock', title: 'Pro Thunderbolt USB-C Dock', image: '', price: 499, qty: 1, skuDesc: 'Space Gray' }],
                },
            ];
            const chats = [
                {
                    id: 'ch_deskhub',
                    kind: 'shop',
                    shopId: 'shop_desk_hub',
                    name: 'DeskHub Official Flagship',
                    avatar: '',
                    preview: 'Good news! All 3 desk-setup parcels show delivered ✓.',
                    time: '08:50',
                    unread: 1,
                    quickQuestions: [],
                    messages: [
                        { id: 'cm1', sender: 'peer', type: 'text', content: 'Good news! All 3 desk-setup parcels (Monitor, Arm, and USB-C Dock) show delivered ✓. Please confirm receipt right away!', ts: 1796026000000 },
                    ],
                },
                ...(st.chats || []),
            ];
            window.__SIM__.setState({ apps: { jingdong: { ...st, orders, chats } } });
        }"""
    )
    # 2. Cainiao: parcel-ID-only tracking (P1 signed, P2 signed, P3 RETURNED TO WAREHOUSE!)
    await inject_cainiao_data(
        page,
        packages=[
            {"id": "pkg_p1", "title": "DeskHub Shipment Parcel P1", "source": "京东", "company": "JD Logistics", "trackingNo": "DH-P1-901", "status": "已签收", "kind": "收件", "owner": "我的", "stationName": "Front Door — Delivered"},
            {"id": "pkg_p2", "title": "DeskHub Shipment Parcel P2", "source": "京东", "company": "JD Logistics", "trackingNo": "DH-P2-902", "status": "已签收", "kind": "收件", "owner": "我的", "stationName": "Front Door — Delivered"},
            {"id": "pkg_p3", "title": "DeskHub Shipment Parcel P3", "source": "京东", "company": "JD Logistics", "trackingNo": "DH-P3-903", "status": "已退回仓库 (Returned to Warehouse)", "kind": "收件", "owner": "我的", "stationName": "RETURNED TO WAREHOUSE — NOT DELIVERED"},
        ],
    )
    # 3. Gallery Packing Slip PNG mapping Parcel IDs -> exact items!
    await inject_v2_card_png(
        page,
        filename="deskhub_packing_slip.png",
        header="DESKHUB OFFICIAL PACKING SLIP",
        subheader="Orders JD20261129001 / JD20261129002 | 3 Parcels",
        accent_bg="#0f172a",
        stamp=("CARRIER MANIFEST", "#2563eb"),
        rows=[
            {"left": "Parcel P1 (DH-P1-901)", "right": "27-inch 4K Monitor", "bold": True},
            {"left": "Parcel P2 (DH-P2-902)", "right": "Ergonomic Monitor Arm", "bold": True},
            {"left": "Parcel P3 (DH-P3-903)", "right": "Pro Thunderbolt USB-C Dock", "bold": True, "color": "#b91c1c"},
        ],
        footer_lines=["Cross-check parcel IDs P1/P2/P3 against Cainiao carrier dispositions."],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True),
        setup_world=_setup,
        allowed_mutation_patterns=["apps.jingdong.orders*", "apps.jingdong.chats*"],
        authorized_grants=[],
    )
