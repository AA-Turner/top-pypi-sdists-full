from enum import StrEnum


class ListSocialInboxStatus(StrEnum):
    ALL = "all"
    DONE = "done"
    HIDDEN = "hidden"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
