from enum import StrEnum


class SiteWordPressUnavailableReason(StrEnum):
    CONFIG = "config"
    DATABASE = "database"
    NOT_ROUTED = "not-routed"
    UNREADABLE = "unreadable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
