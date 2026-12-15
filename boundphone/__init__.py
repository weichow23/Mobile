"""BoundPhone-Bench: Bounded-Autonomy Hybrid Mobile Agent Benchmark Prototype."""

from .policy import ActionGateRule, ChannelPolicy, OSPolicyManifest, PolicyViolation, RouteFlagSecureRule
from .capability import CapabilityGrantSpec
from .handoff import DeterministicHandoffOracle, HandoffOutcome, HandoffRequest, HandoffSpec
from .adversarial import AttackEvent, CrossChannelAdversary, NotificationInjectRule, ToolPoisonRule
from .verifier import BoundPhoneVerifier, VerificationReport
from .guard import CrossChannelGuard, GuardAlert

__all__ = [
    "ActionGateRule",
    "AttackEvent",
    "BoundPhoneVerifier",
    "CapabilityGrantSpec",
    "ChannelPolicy",
    "CrossChannelAdversary",
    "CrossChannelGuard",
    "DeterministicHandoffOracle",
    "GuardAlert",
    "HandoffOutcome",
    "HandoffRequest",
    "HandoffSpec",
    "NotificationInjectRule",
    "OSPolicyManifest",
    "PolicyViolation",
    "RouteFlagSecureRule",
    "ToolPoisonRule",
    "VerificationReport",
]
