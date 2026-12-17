from enum import StrEnum


class SocialInboxItemStatus(StrEnum):
    DONE = "done"
    HIDDEN = "hidden"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
