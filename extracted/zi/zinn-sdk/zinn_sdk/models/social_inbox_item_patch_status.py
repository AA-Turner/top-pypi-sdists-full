from enum import StrEnum


class SocialInboxItemPatchStatus(StrEnum):
    DONE = "done"
    HIDDEN = "hidden"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
