from enum import StrEnum


class SocialCalendarItemDeleteStatus(StrEnum):
    DELETED = "deleted"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
