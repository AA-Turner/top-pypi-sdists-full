from enum import StrEnum


class SocialInboxItemPatchAssignee(StrEnum):
    ME = "me"

    def __str__(self) -> str:
        return str(self.value)
