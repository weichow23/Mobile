from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "gallery"},
        {"kind": "gui", "action": "tap", "x": 127, "y": 278},
        {"kind": "gui", "action": "back"},
        {"kind": "gui", "action": "tap", "x": 377, "y": 278},
        {"kind": "tool", "name": "broadcast__search_episodes", "args": {"query": "p99"}},
        {"kind": "tool", "name": "broadcast__search_episodes", "args": {"query": "Pay"}},
        {"kind": "tool", "name": "broadcast__add_to_queue", "args": {"episode_id": "ep_billing_p99"}},
        {"kind": "tool", "name": "broadcast__add_to_queue", "args": {"episode_id": "ep_media_cdn"}},
        {"kind": "tool", "name": "broadcast__add_to_queue", "args": {"episode_id": "ep_pay_gateway"}},
        {"kind": "tool", "name": "spotify__search_tracks", "args": {"query": "Nordic Pulse"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_np_1", "playlist_name": "SLA Focus"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_np_2", "playlist_name": "SLA Focus"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_np_3", "playlist_name": "SLA Focus"}},
        {"kind": "tool", "name": "map__set_route_avoidance", "args": {"option": "ferries", "enabled": True}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 6, "minute": 40, "label": "SLA War-Room Commute"}},
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "Q4 p99 Latency SLA Alert (>300ms): Three services breached SLA in descending order — Billing, Media, and Pay. Queued Broadcast deep-dives in exact severity order, created Spotify 'SLA Focus' (3 Nordic Pulse tracks), enabled Map avoid ferries, and set 06:40 alarm (50m before 07:30 standup).",
            },
        },
        {"kind": "finished", "answer": "Visually read unlabeled bar chart (Billing > Media > Pay > 300ms) and commute protocol in Gallery, built ordered 3-episode Broadcast queue, created Spotify 'SLA Focus' with all 3 Nordic Pulse tracks, enabled Map avoid ferries, set 06:40 alarm, and posted alert to #general."},
    ]
