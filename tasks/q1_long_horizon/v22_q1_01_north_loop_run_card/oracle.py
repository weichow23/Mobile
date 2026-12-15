from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    # Optimal order: A17 (Ash 09:25-09:30) -> B41 (Birch 09:38-09:43) -> C14 (Clay 09:47-09:52) -> Depot 09:59; latest leave = 09:15!
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "N6 / 30 Nov North Loop Run Card"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {
            "kind": "gui",
            "action": "type",
            "clear": True,
            "text": "Stops: A17 > B41 > C14\nRun Rules: Active N6 tags filled; latest feasible departure 09:15.",
        },
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "gui", "action": "open_app", "app": "clock"},
        {"kind": "gui", "action": "wait"},
        # Toggle OFF 09:00 (switch index 0) and toggle ON 09:15 (switch index 2)
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 0},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": "button.w-11", "index": 2},
        {"kind": "finished", "answer": "Updated N6 run-card draft to Stops: A17 > B41 > C14 and enabled only the 09:15 departure alarm (disabling 09:00)."},
    ]
