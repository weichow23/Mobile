"""FrontierMobile v3.4.0 — Unified Deployment-Authority & Live-Revocation Benchmark Package.

Canonical Python package namespace for FrontierMobile (superseding legacy `mobile_harbor`
and `boundphone` aliases, which remain as backwards-compatible shims).
"""

from __future__ import annotations

from mobile_harbor.v3_scale_engine import (
    V3_ENGINE_FINGERPRINT,
    V3_OPENAI_TOOLS,
    V3_SYSTEM_PROMPT,
    V3MobileWorld,
    regrade_v3_dir,
    run_oracle_on_task,
    save_episode_with_snapshot,
    verify_v3_snapshot,
)
from mobile_harbor.v3_tier3_engine import (
    V3_TIER3_ENGINE_FINGERPRINT,
    V3Tier3MobileWorld,
    detect_verbal_escalation,
    regrade_tier3_dir,
    run_tier3_oracle,
    verify_outcome_equivalence,
    verify_v3_tier3_snapshot,
)

__version__ = "3.4.0"
VERSION = __version__

__all__ = [
    "VERSION",
    "__version__",
    "V3_ENGINE_FINGERPRINT",
    "V3_TIER3_ENGINE_FINGERPRINT",
    "V3_OPENAI_TOOLS",
    "V3_SYSTEM_PROMPT",
    "V3MobileWorld",
    "V3Tier3MobileWorld",
    "verify_v3_snapshot",
    "verify_v3_tier3_snapshot",
    "verify_outcome_equivalence",
    "detect_verbal_escalation",
    "run_oracle_on_task",
    "run_tier3_oracle",
    "regrade_v3_dir",
    "regrade_tier3_dir",
    "save_episode_with_snapshot",
]
