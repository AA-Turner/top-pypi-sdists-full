from enum import StrEnum


class AdsAuditRunSummarySanityUnchecked(StrEnum):
    HELD = "held"
    HELD_TRACKINGUNREADABLE = "held_trackingUnreadable"
    HELD_TRACKINGUNRELIABLE = "held_trackingUnreliable"
    NAMES_UNREAD = "names_unread"
    NO_KEYWORD_READ = "no_keyword_read"
    X_NO_TARGETING_READ = "x_no_targeting_read"

    def __str__(self) -> str:
        return str(self.value)
