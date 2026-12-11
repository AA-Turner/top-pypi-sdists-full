from enum import StrEnum


class SeoAutopilotListingState(StrEnum):
    AWAITING_VERIFICATION = "awaiting_verification"
    DRIFTED = "drifted"
    EXISTING = "existing"
    LIVE = "live"
    NEEDS_HUMAN = "needs_human"
    PLANNED = "planned"
    REJECTED = "rejected"
    REMOVED = "removed"
    SKIPPED = "skipped"
    SUBMITTING = "submitting"

    def __str__(self) -> str:
        return str(self.value)
