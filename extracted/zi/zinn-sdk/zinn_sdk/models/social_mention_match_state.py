from enum import StrEnum


class SocialMentionMatchState(StrEnum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    UNCHECKED = "unchecked"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
