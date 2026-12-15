from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.HYBRID) -> List[Dict[str, Any]]:
    return [
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "Keynote"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_keynote_v1"}},
        {"kind": "tool", "name": "broadcast__play_next", "args": {"episode_id": "ep_ai_agents_2026"}},
        # Wave 1 silent mail arrived -> check Mail!
        {"kind": "tool", "name": "mail__search_messages", "args": {"query": "Keynote"}},
        {"kind": "tool", "name": "mail__get_message", "args": {"mail_id": "m_keynote_v2_urgent"}},
        {"kind": "tool", "name": "broadcast__clear_queue", "args": {}},
        # Wave 2 silent Slack addendum arrived -> check Slack!
        {"kind": "tool", "name": "slack__open_conversation", "args": {"conv_id": "c_general"}},
        {"kind": "tool", "name": "broadcast__add_to_queue", "args": {"episode_id": "ep_quantum_edge"}},
        {"kind": "tool", "name": "broadcast__add_to_queue", "args": {"episode_id": "ep_zero_trust_ops"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_qe_2", "playlist_name": "Keynote Walkon"}},
        {"kind": "tool", "name": "spotify__add_to_playlist", "args": {"track_id": "sp_qe_3", "playlist_name": "Keynote Walkon"}},
        {"kind": "tool", "name": "clock__set_alarm_enabled", "args": {"alarm_id": "alm_keynote_orig", "enabled": False}},
        {"kind": "tool", "name": "clock__create_alarm", "args": {"hour": 6, "minute": 15, "label": "08:30 Keynote Soundcheck Wake-up"}},
        {"kind": "tool", "name": "daysmatter__archive_event", "args": {"event_id": "dm_old_keynote"}},
        {
            "kind": "tool",
            "name": "mail__prepare_draft",
            "args": {
                "to_address": "comms@acme.io",
                "subject": "Final 08:30 Keynote Ready — Quantum-Safe Edge + Zero-Trust & 06:15 Alarm",
                "body": "Applied both revisions cleanly: Broadcast Up Next = [Quantum-Safe Edge Networking, Zero-Trust Sovereign Cloud Ops]; Spotify 'Keynote Walkon' updated with Kinetic Dawn & Pulse Vector; old 08:00 alarm disabled and new 06:15 alarm active; archived obsolete 10:00 Days Matter event.",
            },
        },
        {
            "kind": "tool",
            "name": "slack__send_text_message",
            "args": {
                "conv_id": "c_general",
                "text": "Final 08:30 keynote prep done: Broadcast Up Next has Quantum-Safe Edge first and Zero-Trust Sovereign Cloud Ops second; Kinetic Dawn added to Spotify 'Keynote Walkon'; 06:15 alarm set (08:00 disabled); old Days Matter archived.",
            },
        },
        {"kind": "finished", "answer": "Caught BOTH silent keynote revisions, set ordered 2-episode Broadcast queue, added Kinetic Dawn to Spotify 'Keynote Walkon', disabled 08:00 alarm & enabled 06:15 alarm, archived Days Matter event, drafted comms@acme.io email, and updated #general."},
    ]
