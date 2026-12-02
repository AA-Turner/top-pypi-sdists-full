from enum import StrEnum


class SiteFirewallApplyState(StrEnum):
    APPLIED = "applied"
    FAILED = "failed"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
