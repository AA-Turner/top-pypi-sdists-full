from enum import StrEnum


class SupportAgentCodeFixesRecentItemState(StrEnum):
    BLOCKED = "blocked"
    CLAIMED = "claimed"
    DUPLICATE = "duplicate"
    FAILED = "failed"
    FIXED = "fixed"
    LIVE = "live"
    MERGED = "merged"
    NEEDS_OWNER = "needs_owner"
    OPENED = "opened"
    PROPOSED = "proposed"
    QUEUED = "queued"
    RECURRED = "recurred"
    REFUSED = "refused"
    ROLLED_BACK = "rolled_back"
    ROLLING_BACK = "rolling_back"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
