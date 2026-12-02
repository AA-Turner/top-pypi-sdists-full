"""Stable, non-LLM recovery guidance for external runtime failures."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class RecoveryGuidance:
    category: str
    action: str
    retryable: bool = False
    failover_eligible: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


_GUIDANCE = {
    "auth_required": RecoveryGuidance("authentication", "reconnect_account"),
    "subscription_not_verified": RecoveryGuidance("authentication", "verify_subscription"),
    "quota_exhausted": RecoveryGuidance("quota", "wait_or_switch", failover_eligible=True),
    "rate_limited": RecoveryGuidance("quota", "retry_later", retryable=True, failover_eligible=True),
    "provider_outage": RecoveryGuidance("provider", "retry_or_switch", retryable=True, failover_eligible=True),
    "transport_lost": RecoveryGuidance("transport", "resume_or_switch", retryable=True),
    "startup_orphaned": RecoveryGuidance("transport", "resume_or_switch", retryable=True),
    "host_offline": RecoveryGuidance("host", "reconnect_host", retryable=True),
    "policy_denied": RecoveryGuidance("policy", "review_contract"),
    "protocol_incompatible": RecoveryGuidance("compatibility", "update_runtime"),
    "isolation_not_qualified": RecoveryGuidance("isolation", "use_qualified_target"),
    "user_cancelled": RecoveryGuidance("cancelled", "none"),
}


def recovery_for_reason(reason_code: str) -> RecoveryGuidance:
    reason = reason_code.strip().lower()
    # Runtime account observations retain these more specific codes in the audit.
    equivalent = {
        "auth_expired": "auth_required",
        "provider_unavailable": "provider_outage",
        "runtime_incompatible": "protocol_incompatible",
    }
    return _GUIDANCE.get(
        equivalent.get(reason, reason),
        RecoveryGuidance("unknown", "inspect_details"),
    )
