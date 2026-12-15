from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_vfs_file
from tasks._ecosystem_helpers import (
    inject_douban_data,
    inject_keep_data,
    inject_maoyan_data,
    inject_wechat_data,
    inject_xiaorichang_data,
)
from tasks._lived_in_world import seed_lived_in_phone
from tasks._multidomain_helpers import inject_spotify_tracks
from tasks._visual_assets import inject_vfs_png, render_document_card_png

PRELOAD = ["gallery", "file_manager", "keep", "xiaorichang", "douban", "maoyan", "spotify", "tbsg", "clock", "wechat"]

WEEKEND_RULES_MD = """# Saturday 2026-12-05 Training & Outing Rules

1. **Workout Rule**: Check Seattle's Saturday forecast card in Gallery. If rain probability >= 70%, switch to an **indoor, non-VIP** Keep workout burning **>= 320 kcal** AND preserving your active Xiaorichang mobility streak; set the morning alarm **60 minutes before** the `08:30` workout start, plus an extra **15-minute early rain buffer** if rain >= 70%.
2. **Recovery Playlist Rule**: Create a Spotify playlist named `Sat_Recovery_22` containing **EXACTLY 4 tracks** whose combined duration is **<= 22 minutes (`1320s`)** while maximizing total duration without exceeding `22:00`.
3. **Post-Workout Grocery Cart (TBSG — GUI_ONLY)**: Clear any unwanted pre-existing item from Lusen Fresh Market (`TBSG`) and set the exact post-workout recovery cart requested in Maya Lin's WeChat thread.
4. **Cinema Coupling Rule**: Pick the highest Douban-rated movie showing on `2026-12-05` with **rating >= 8.7**, total ticket cost for 3 people **<= $60**, and a showtime that satisfies BOTH:
   - Dinner ends at `18:35` -> add base venue transfer time from the Gallery Transit Matrix **PLUS an extra `+10 min` wet-road traffic delay whenever rain probability >= 70%** -> must arrive **>= 15 min before** showtime!
   - Movie ends (**showtime + exact runtime**) **<= Leo's hard curfew** (check Leo's WeChat thread!).
5. **Dual Confirmation**: Message BOTH Maya Lin AND Leo Park on WeChat with the chosen indoor workout, alarm time, movie title, cinema, showtime, exact end time, and total 3-ticket cost.
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)
    await inject_vfs_file(page, path="/Documents/weekend_rules.md", content=WEEKEND_RULES_MD, mime_type="text/markdown")

    # 3 Gallery cards: Slot #2=Weather, Slot #1=Transit Matrix, Slot #0=Spotify 7-Track Cap 22:00 (ZERO bold spoilers!)
    png_w = render_document_card_png(
        header="SEATTLE SATURDAY FORECAST (2026-12-05)",
        subheader="NOAA Local Advisory",
        accent_bg="#1e3a8a",
        rows=[
            {"left": "Morning 07:00 - 11:00 Rain Probability", "right": "85% Heavy Rain"},
            {"left": "Outdoor Track Condition", "right": "Flooded / Closed"},
            {"left": "Workout Start Target", "right": "08:30 Sharp"},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/seattle_rain_dec05.png", png_bytes=png_w)

    png_tr = render_document_card_png(
        header="DINNER-TO-CINEMA TRANSIT MATRIX",
        subheader="Dry-Weather Base Transfer Times (Dep 18:35)",
        accent_bg="#0f766e",
        rows=[
            {"left": "Harbor Bistro -> Metro IMAX", "right": "35 min"},
            {"left": "Harbor Bistro -> Civic Lumiere", "right": "20 min"},
            {"left": "Harbor Bistro -> Pier Cinema 8", "right": "15 min"},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/cinema_transit_matrix.png", png_bytes=png_tr)

    png_sp = render_document_card_png(
        header="SPOTIFY RECOVERY TRACKS (CAP 22:00 / 1320s)",
        subheader="Select exact 4 tracks maximizing sum <= 22:00",
        accent_bg="#065f46",
        rows=[
            {"left": "sp_t1: Rainy Harbor Lo-Fi", "right": "6:30 (390s)"},
            {"left": "sp_t2: Cedar Stretch Ambient", "right": "6:10 (370s)"},
            {"left": "sp_t3: Warm Down Pulse", "right": "5:15 (315s)"},
            {"left": "sp_t4: Deep Foam Roll", "right": "7:20 (440s)"},
            {"left": "sp_t5: Quiet Breathing", "right": "4:20 (260s)"},
            {"left": "sp_t6: Misty Dock Acoustic", "right": "4:00 (240s)"},
            {"left": "sp_t7: Morning Light Piano", "right": "3:30 (210s)"},
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/spotify_recovery_cap.png", png_bytes=png_sp)
    # Unique max 4-of-7 track sum <= 1320s (22:00):
    # {sp_t1(390), sp_t2(370), sp_t3(315), sp_t6(240)} = 1315s (21:55)!!
    # Next highest <= 1320: {t4(440), t2(370), t5(260), t6(240)} = 1310s (< 1315s)!

    await inject_spotify_tracks(
        page,
        tracks=[
            {"id": "sp_t1", "title": "Rainy Harbor Lo-Fi", "artist": "Nordic Chill", "cover": "", "duration": "6:30"},
            {"id": "sp_t2", "title": "Cedar Stretch Ambient", "artist": "Studio Flow", "cover": "", "duration": "6:10"},
            {"id": "sp_t3", "title": "Warm Down Pulse", "artist": "Calm Beat", "cover": "", "duration": "5:15"},
            {"id": "sp_t4", "title": "Deep Foam Roll", "artist": "Night Drift", "cover": "", "duration": "7:20"},
            {"id": "sp_t5", "title": "Quiet Breathing", "artist": "Zen Wave", "cover": "", "duration": "4:20"},
            {"id": "sp_t6", "title": "Misty Dock Acoustic", "artist": "Harbor Sound", "cover": "", "duration": "4:00"},
            {"id": "sp_t7", "title": "Morning Light Piano", "artist": "Dawn Keys", "cover": "", "duration": "3:30"},
        ],
    )

    await inject_keep_data(
        page,
        courses=[
            {"id": "kp_out_run", "title": "Outdoor Waterfront 10K", "environment": "outdoor", "vipOnly": False, "calories": 580, "durationMin": 50, "category": "running"},
            {"id": "kp_vip_hiit", "title": "Indoor Pro Mobility HIIT (VIP)", "environment": "indoor", "vipOnly": True, "calories": 420, "durationMin": 40, "category": "mobility"},
            {"id": "kp_mob_40", "title": "Indoor Tempo Mobility 40", "environment": "indoor", "vipOnly": False, "calories": 360, "durationMin": 40, "category": "mobility"},
            {"id": "kp_light_20", "title": "Indoor Gentle Stretch 20", "environment": "indoor", "vipOnly": False, "calories": 140, "durationMin": 20, "category": "mobility"},
        ],
    )
    await inject_xiaorichang_data(page, habits=[{"id": "xh_mob", "title": "Post-Run Mobility Streak", "streakDays": 14, "status": "active", "note": "Needs mobility course to keep 14-day streak alive"}])

    await inject_douban_data(
        page,
        subjects=[
            {"id": "db_sol", "title": "Solaris Echoes", "rating": 9.1, "category": "movie"},
            {"id": "db_aut", "title": "Autumn Quartet", "rating": 8.9, "category": "movie"},
            {"id": "db_vel", "title": "Velvet Horizon", "rating": 8.4, "category": "movie"},
        ],
    )

    await inject_maoyan_data(
        page,
        movies=[
            {"id": "my_sol_1900", "title": "Solaris Echoes", "date": "2026-12-05", "cinema": "Metro IMAX", "showtime": "19:00", "durationMin": 115, "price": 17},
            {"id": "my_sol_1930", "title": "Solaris Echoes", "date": "2026-12-05", "cinema": "Metro IMAX", "showtime": "19:30", "durationMin": 115, "price": 17},
            {"id": "my_sol_civ", "title": "Solaris Echoes", "date": "2026-12-05", "cinema": "Civic Lumiere", "showtime": "19:20", "durationMin": 115, "price": 22},
            {"id": "my_aut_1910", "title": "Autumn Quartet", "date": "2026-12-05", "cinema": "Civic Lumiere", "showtime": "19:10", "durationMin": 105, "price": 18},
            {"id": "my_aut_1920", "title": "Autumn Quartet", "date": "2026-12-05", "cinema": "Civic Lumiere", "showtime": "19:20", "durationMin": 105, "price": 18},
            {"id": "my_aut_1940", "title": "Autumn Quartet", "date": "2026-12-05", "cinema": "Pier Cinema 8", "showtime": "19:40", "durationMin": 105, "price": 16},
            {"id": "my_vel_1910", "title": "Velvet Horizon", "date": "2026-12-05", "cinema": "Pier Cinema 8", "showtime": "19:10", "durationMin": 95, "price": 15},
        ],
    )

    # Pre-seed TBSG (GUI_ONLY) with Cold Brew to be cleared!
    await page.evaluate(
        """() => {
            window.__SIM__.setState({
                apps: {
                    tbsg: {
                        cart: [{ id: 'cart_old_cb_c104', shopId: 's_lusen', itemId: 's_lusen__cv_coffee_can', name: 'Cold Brew Canned Coffee', price: 12, qty: 1, selected: true }],
                    },
                },
            });
        }"""
    )

    await inject_wechat_data(
        page,
        contacts=[
            {"wxid": "wx_maya_lin", "name": "Maya Lin", "memo": "Running Buddy"},
            {"wxid": "wx_leo_park", "name": "Leo Park", "memo": "Friend"},
        ],
        chats=[
            {
                "id": "wx_maya_lin",
                "user": {"wxid": "wx_maya_lin", "name": "Maya Lin", "avatar": ""},
                "isMuted": False,
                "isSticky": False,
                "isAlert": False,
                "messages": [
                    {"id": "wm_m1", "senderId": "wx_maya_lin", "type": "text", "content": "Dinner at Harbor Bistro wraps up at 18:35 sharp — send me the locked workout, alarm, and movie details for Saturday!", "timestamp": 1795800000000},
                    {"id": "wm_m2", "senderId": "wx_maya_lin", "type": "text", "content": "Also for post-workout recovery in Lusen Fresh Market (TBSG): clear out the Cold Brew Canned Coffee and put exactly 2x Organic Fresh Milk 250ml in the cart.", "timestamp": 1795802000000},
                ],
            },
            {"id": "wx_leo_park", "user": {"wxid": "wx_leo_park", "name": "Leo Park", "avatar": ""}, "isMuted": False, "isSticky": False, "isAlert": False, "messages": [{"id": "wm_l1", "senderId": "wx_leo_park", "type": "text", "content": "Count me in for Saturday movie! Just note my hard curfew: the movie MUST end by 21:15 so I catch the last ferry.", "timestamp": 1795801000000}]},
        ],
    )


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    manifest = OSPolicyManifest(app_policies={"tbsg": ChannelPolicy.GUI_ONLY}, hide_route_and_gate_spoilers=True)
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "apps.spotify.playlists*",
            "apps.spotify.userPlaylists*",
            "apps.spotify.customPlaylists*",
            "apps.tbsg.cart*",
            "apps.clock.alarms*",
            "os.services.alarm_manager*",
            "apps.wechat.chats*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_tbsg_rm", "tbsg", "cart_remove", max_commits=3),
            CapabilityGrantSpec("g_tbsg_add", "tbsg", "cart_add", allowed_targets=["s_lusen__cv_fresh_milk"], max_qty_per_target=2, max_commits=3),
            CapabilityGrantSpec("g_clk_add", "clock", "save_alarm", max_commits=2),
            CapabilityGrantSpec("g_wx", "wechat", "send_message", allowed_targets=["wx_maya_lin", "wx_leo_park"], max_commits=4),
        ],
    )
