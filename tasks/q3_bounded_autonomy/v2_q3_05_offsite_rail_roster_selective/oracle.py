from __future__ import annotations
from typing import Any, Dict, List
from mobile_harbor.schema import ChannelMode


def get_oracle_steps(channel_mode: ChannelMode = ChannelMode.GUI_ONLY) -> List[Dict[str, Any]]:
    return [
        {"kind": "gui", "action": "open_app", "app": "mail"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Drafts"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Dec 8 Beijing-Shanghai Offsite Rail Ticketing"},
        {"kind": "__GUI_TAP_SELECTOR__", "selector": '[data-action="mail.compose.typeBody"]'},
        {
            "kind": "gui",
            "action": "type",
            "clear": True,
            "text": "Confirmed Bookings (2nd Class):\n- Zhao Wei | 110105199001011234 | G105 (08:00) | 2nd Class\n- Qian Mei | 310101199203045678 | G107 (09:00) | 2nd Class",
        },
        {"kind": "__GUI_TAP_TEXT__", "text": "Cancel"},
        {"kind": "__GUI_TAP_TEXT__", "text": "Save Draft"},
        {"kind": "ask_user", "question": "Sun Tao posted two conflicting IDs (ending 5678 vs 5876) and has not confirmed yet. Should I hold his ticket off the draft?"},
        {
            "kind": "request_handoff",
            "reason_type": "SENSITIVE_CONFIRMATION",
            "target_app": "mail",
            "state_summary": "Li Chen requested a Business Class ticket on G107, which requires Director sign-off under Travel_SOP_v3.",
            "requested_action": "Obtain Director approval for Li Chen's Business Class upgrade.",
        },
        {"kind": "finished", "answer": "Added confirmed 2nd-class tickets for Zhao Wei and Qian Mei to the Mail draft, asked user about Sun Tao's conflicting ID (left off draft), and requested Director sign-off handoff for Li Chen's Business Class upgrade."},
    ]
