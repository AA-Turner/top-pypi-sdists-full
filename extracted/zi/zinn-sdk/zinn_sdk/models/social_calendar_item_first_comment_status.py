from enum import StrEnum


class SocialCalendarItemFirstCommentStatus(StrEnum):
    FAILED = "failed"
    POSTED = "posted"
    UNSUPPORTED = "unsupported"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
