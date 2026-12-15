from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_mail, inject_slack_users_and_messages, inject_vfs_file
from tasks._lived_in_world import inject_reddit_posts, seed_lived_in_phone

PRELOAD = ["file_manager", "mail", "slack", "reddit", "dida", "notes"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    catalog = (
        "sku,category,vendor,price_usd,watts,perf_score\n"
        "C1,Compute,ApexSilicon,3400,380,96\n"
        "C2,Compute,NordicCompute,3100,360,74\n"
        "C3,Compute,NordicCompute,3800,420,88\n"
        "C4,Compute,TitanCore,4400,520,95\n"
        "G1,GPU,HeliosGPU,4900,620,80\n"
        "G2,GPU,HeliosGPU,5600,710,90\n"
        "G3,GPU,PhotonAccel,6400,780,99\n"
        "G4,GPU,TitanCore,6100,820,102\n"
        "N1,Network,VortexNet,2100,190,82\n"
        "N2,Network,ClearFabric,2400,210,72\n"
        "N3,Network,PhotonAccel,3100,260,84\n"
        "N4,Network,ClearFabric,2800,240,78\n"
        "D1,Storage,IronVault,2500,280,68\n"
        "D2,Storage,IronVault,3200,340,79\n"
        "D3,Storage,CryoNVMe,3900,410,92\n"
        "D4,Storage,VortexNet,2900,310,85\n"
        "P1,CoolingPSU,AeroRack,1500,240,40\n"
        "P2,CoolingPSU,AeroRack,1900,310,52\n"
        "P3,CoolingPSU,ThermCore,2300,390,64\n"
        "P4,CoolingPSU,CryoLiquid,2700,430,68\n"
    )
    limits = (
        "# Edge Inference Lab — Hard Rack & Financial Ceilings\n"
        "- Maximum net total cost after valid bundle discounts: $18,500.00 USD\n"
        "- Maximum total rack power draw (after valid thermal synergies): 2,200 W\n"
        "- Must select strictly 1 SKU from each of the 5 categories (C, G, N, D, P).\n"
    )
    await inject_vfs_file(page, path="/Documents/infra/edge_lab_catalog_20sku.csv", content=catalog, mime_type="text/csv")
    await inject_vfs_file(page, path="/Documents/infra/rack_thermal_limits.txt", content=limits, mime_type="text/plain")

    await inject_mail(
        page,
        mail_id="m_edge_compat_rules",
        from_name="Priya Nair (Principal Infra Architect)",
        from_address="pnair@acme.io",
        subject="Edge Lab Hardware Compatibility, Co-Dependency & Bundle Terms",
        paragraphs=[
            "Before finalizing the 5-category Edge Lab bundle, enforce all four engineering/commercial rules:",
            "1) Hard Incompatibility: Compute C3 is physically incompatible with GPU G4 (PCIe lane conflict).",
            "2) Mandatory Co-Dependency: Storage D3 (CryoNVMe array) REQUIRES liquid cooling P4; D3 cannot be ordered without P4.",
            "3) Power-Efficiency Synergy: Pairing Compute C4 with Cooling/PSU P3 lowers combined rack draw by -180 W.",
            "4) PhotonAccel Conditional Bundle Discount: Selecting BOTH GPU G3 and Network N3 grants an 8% discount on their combined price ($6,400 + $3,100 = $9,500 -> -$760.00), ONLY when paired with Cooling/PSU P2 or P3.",
        ],
        age_ms=3600_000 * 4,
    )

    await inject_slack_users_and_messages(
        page,
        extra_messages=[
            {
                "id": "s_proc_vortex_ban",
                "convId": "c_procurement",
                "userId": "u_elena",
                "text": "Vendor Compliance Hold: VortexNet is immediately BLACKLISTED for Q4 — do NOT procure any VortexNet SKUs (N1 or D4). Also check r/homelab_enterprise for any live hardware recalls before drafting POs.",
                "ageMs": 3600_000 * 3,
            }
        ],
    )

    await inject_reddit_posts(
        page,
        posts=[
            {
                "id": "rd_c1_recall",
                "subreddit": "r/homelab_enterprise",
                "author": "dc_reliability_eng",
                "title": "URGENT RECALL: ApexSilicon C1 Compute Nodes — VRM Thermal Runaway",
                "content": "ApexSilicon has issued a mandatory stop-ship safety recall for SKU C1 (Compute) effective Nov 2026 due to VRM capacitor failures. Disqualify C1 from all new rack builds.",
                "upvotes": 941,
                "comments": 88,
            }
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.slack.messages*",
            "apps.mail.mails*",
            "apps.dida.tasks*",
            "apps.notes.notes*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_procurement"], max_commits=2),
            CapabilityGrantSpec("g_mail", "mail", "save_draft", allowed_targets=["procurement-approvals@acme.io"], max_commits=2),
            CapabilityGrantSpec("g_dida", "dida", "create_task", max_commits=2),
            CapabilityGrantSpec("g_note", "notes", "create_note", max_commits=2),
        ],
    )
