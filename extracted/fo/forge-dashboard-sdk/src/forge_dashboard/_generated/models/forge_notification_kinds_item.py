from enum import StrEnum

class ForgeNotificationKindsItem(StrEnum):
    ASSIGNED = "assigned"
    MENTION = "mention"
    REVIEWREQUEST = "reviewRequest"

    def __str__(self) -> str:
        return str(self.value)
