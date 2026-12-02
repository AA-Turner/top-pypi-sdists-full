from enum import StrEnum


class AdsRuleRunItemsItemOutcome(StrEnum):
    APPLIED = "applied"
    COOLDOWN = "cooldown"
    FAILED = "failed"
    LEARNING = "learning"
    NOTIFIED = "notified"
    OWNERLOCKED = "ownerLocked"
    QUEUED = "queued"
    REFUSED = "refused"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
