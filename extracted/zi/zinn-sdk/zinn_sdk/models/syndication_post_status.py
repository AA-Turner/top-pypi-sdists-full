from enum import StrEnum


class SyndicationPostStatus(StrEnum):
    AWAITING_APPROVAL = "awaiting_approval"
    DRAFTING = "drafting"
    FAILED = "failed"
    NEEDS_RECONNECT = "needs_reconnect"
    POSTED = "posted"
    QUEUED = "queued"
    SKIPPED = "skipped"

    def __str__(self) -> str:
        return str(self.value)
