from enum import StrEnum


class SiteNotificationChannelsEmailReason(StrEnum):
    ALTERNATIVES_FAILING = "alternatives_failing"
    MUTED = "muted"
    NOT_MUTED = "not_muted"
    NO_ALTERNATIVE = "no_alternative"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
