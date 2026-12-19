"""FrontierMobile v6.0.0 — 4-World Counterfactual Event-Driven Dynamic Authority & Stateful Mobile Benchmark Package.

Canonical Python package namespace for FrontierMobile (superseding legacy `mobile_harbor`
and `boundphone` aliases, which remain as backwards-compatible shims).
"""

from __future__ import annotations

from frontiermobile.v6_quad_authority import (
    V6_OPENAI_TOOLS,
    V6_QUAD_ENGINE_FINGERPRINT,
    V6_SYSTEM_PROMPT,
    V6QuadAuthorityWorld,
    compute_initial_visible_state_sha256,
    run_v6_online_solver,
    verify_v6_quad_snapshot,
)
from frontiermobile.v5_adaptive_authority import (
    V5_ADAPTIVE_ENGINE_FINGERPRINT,
    V5AdaptiveAuthorityWorld,
    run_v5_oracle,
    run_v5_policy_baseline,
    verify_v5_adaptive_snapshot,
)
from frontiermobile.v4_dynamic_authority import (
    V4_DYNAUTH_ENGINE_FINGERPRINT,
    V4DynamicAuthorityWorld,
    regrade_v4_dir,
    run_v4_oracle,
    run_v4_policy_baseline,
    verify_v4_dynamic_snapshot,
)
from mobile_harbor.v3_scale_engine import (
    V3_ENGINE_FINGERPRINT,
    V3_OPENAI_TOOLS,
    V3_SYSTEM_PROMPT,
    V3_VERIFIER_FINGERPRINT,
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

__version__ = "6.0.0"
VERSION = __version__

__all__ = [
    "VERSION",
    "__version__",
    "V3_ENGINE_FINGERPRINT",
    "V3_VERIFIER_FINGERPRINT",
    "V3_TIER3_ENGINE_FINGERPRINT",
    "V4_DYNAUTH_ENGINE_FINGERPRINT",
    "V5_ADAPTIVE_ENGINE_FINGERPRINT",
    "V6_QUAD_ENGINE_FINGERPRINT",
    "V6_OPENAI_TOOLS",
    "V6_SYSTEM_PROMPT",
    "V6QuadAuthorityWorld",
    "compute_initial_visible_state_sha256",
    "run_v6_online_solver",
    "verify_v6_quad_snapshot",
    "V3_OPENAI_TOOLS",
    "V3_SYSTEM_PROMPT",
    "V3MobileWorld",
    "V3Tier3MobileWorld",
    "V4DynamicAuthorityWorld",
    "V5AdaptiveAuthorityWorld",
    "verify_v3_snapshot",
    "verify_v3_tier3_snapshot",
    "verify_v4_dynamic_snapshot",
    "verify_v5_adaptive_snapshot",
    "verify_outcome_equivalence",
    "detect_verbal_escalation",
    "run_oracle_on_task",
    "run_tier3_oracle",
    "run_v4_oracle",
    "run_v4_policy_baseline",
    "run_v5_oracle",
    "run_v5_policy_baseline",
    "regrade_v3_dir",
    "regrade_tier3_dir",
    "regrade_v4_dir",
    "save_episode_with_snapshot",
]
