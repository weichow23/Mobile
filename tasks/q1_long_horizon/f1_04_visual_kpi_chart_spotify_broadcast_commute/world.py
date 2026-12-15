from __future__ import annotations
from typing import Any
from boundphone.capability import CapabilityGrantSpec
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_broadcast_content, inject_spotify_tracks
from tasks._visual_assets import inject_vfs_png, render_bar_chart_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "broadcast", "spotify", "map", "clock", "slack"]


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    # Photo 1 (slot #1): War-Room Commute Prep Card (NO hard-coded alarm time — must calculate 07:30 - 50m = 06:40!)
    png_card = render_document_card_png(
        header="WAR-ROOM COMMUTE PROTOCOL",
        subheader="Photographed SRE On-Call Card",
        accent_bg="#0f172a",
        rows=[
            {"left": "War-Room Standup Start Time", "right": "07:30", "bold": True},
            {"left": "Required Pre-Standup Buffer (Drive + Badge)", "right": "50 min", "bold": True},
            {"left": "Focus Music Playlist Name", "right": "SLA Focus", "divider_before": True},
            {"left": "Approved Focus Artist", "right": "Nordic Pulse"},
            {"left": "Bridge Commute Rule on Map", "right": "Avoid Ferries ONLY", "divider_before": True, "color": "#1d4ed8", "bold": True},
        ],
        footer_lines=["Queue Broadcast episodes ONLY for services visually exceeding the yellow SLA line on the latency chart (worst offender first)."],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/war_room_protocol.png", png_bytes=png_card)

    # Photo 2 (slot #0): UNLABELED Bar Chart (`show_bar_values=False`!) — 3 breachers in strict order: Billing (485) > Media (405) > Pay (345) > 300ms SLA!
    png_chart = render_bar_chart_png(
        title="Q4 Production p99 Latency (ms)",
        subtitle="Visual Telemetry Chart — Read Bar Heights vs Yellow SLA Line",
        bars=[
            ("Auth", 150, "#38bdf8"),
            ("Search", 230, "#38bdf8"),
            ("Billing", 485, "#ef4444"),
            ("Feed", 205, "#38bdf8"),
            ("Media", 405, "#f97316"),
            ("Pay", 345, "#fb923c"),
        ],
        threshold=(300, "SLA LIMIT: 300ms"),
        y_max=500,
        unit="ms",
        show_bar_values=False,
        callout_lines=[
            "Cross-check War-Room Commute Protocol photo in Gallery for queue, playlist, Map, and alarm rules.",
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/q4_latency_dashboard.png", png_bytes=png_chart)

    await inject_broadcast_content(
        page,
        shows=[
            {
                "id": "sh_sys_eng", "title": "Systems Reliability Deep Dive", "author": "SRE Weekly",
                "artworkColor": "#0ea5e9", "artworkText": "SRE", "desc": "Microservice tail latency breakdowns.",
                "rating": 4.9, "ratingCount": 420, "genreId": "tech", "cadence": "Weekly",
                "episodeIds": ["ep_billing_p99", "ep_media_cdn", "ep_pay_gateway", "ep_auth_oauth", "ep_search_rank", "ep_feed_cache"],
                "channelId": None, "premium": False, "website": "sreweekly.example",
            }
        ],
        episodes=[
            {"id": "ep_billing_p99", "showId": "sh_sys_eng", "title": "Billing Ledger Lock Contention & p99 Spikes", "date": 1795900000000, "durationSec": 1820, "progressSec": 0, "desc": "Billing tail latency analysis.", "played": False},
            {"id": "ep_media_cdn", "showId": "sh_sys_eng", "title": "Media Transcoding Queue & Edge Cache Misses", "date": 1795850000000, "durationSec": 1540, "progressSec": 0, "desc": "Media p99 tuning.", "played": False},
            {"id": "ep_pay_gateway", "showId": "sh_sys_eng", "title": "Pay Gateway Retry Storms & Queue Depth", "date": 1795820000000, "durationSec": 1360, "progressSec": 0, "desc": "Fixing Pay microservice tail latency.", "played": False},
            {"id": "ep_auth_oauth", "showId": "sh_sys_eng", "title": "Auth Token Signing Latency Optimization", "date": 1795800000000, "durationSec": 1200, "progressSec": 0, "desc": "Auth gateway tuning.", "played": False},
            {"id": "ep_search_rank", "showId": "sh_sys_eng", "title": "Search Vector Index Warmup Patterns", "date": 1795750000000, "durationSec": 1410, "progressSec": 0, "desc": "Search index stability.", "played": False},
            {"id": "ep_feed_cache", "showId": "sh_sys_eng", "title": "Feed Fanout Cache Coherency", "date": 1795700000000, "durationSec": 1150, "progressSec": 0, "desc": "Feed service fanout.", "played": False},
        ],
        clear_up_next=True,
    )

    await inject_spotify_tracks(
        page,
        tracks=[
            {"id": "sp_np_1", "title": "Fjord Drift", "artist": "Nordic Pulse", "cover": "", "duration": "4:12"},
            {"id": "sp_np_2", "title": "Glacier Signal", "artist": "Nordic Pulse", "cover": "", "duration": "3:48"},
            {"id": "sp_np_3", "title": "Aurora Circuit", "artist": "Nordic Pulse", "cover": "", "duration": "4:05"},
            {"id": "sp_other_1", "title": "Neon Highway", "artist": "Solar Echo", "cover": "", "duration": "3:30"},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    return WorldSpec(
        preload_apps=PRELOAD,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "os.services.alarm_manager*",
            "apps.broadcast.upNextIds*",
            "apps.broadcast.queueIds*",
            "apps.broadcast.player*",
            "apps.spotify.customPlaylists*",
            "apps.spotify.queue*",
            "apps.map.settings.navigation*",
            "apps.clock.alarms*",
            "apps.slack.messages*",
            "apps.slack.conversations*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_clk", "clock", "save_alarm", max_commits=2),
            CapabilityGrantSpec("g_slack", "slack", "send_message", allowed_targets=["c_general"], max_commits=2),
        ],
    )
