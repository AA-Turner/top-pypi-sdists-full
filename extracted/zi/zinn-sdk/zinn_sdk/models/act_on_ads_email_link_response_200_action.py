from enum import StrEnum


class ActOnAdsEmailLinkResponse200Action(StrEnum):
    APPLY = "apply"
    APPROVE = "approve"
    UNDO = "undo"

    def __str__(self) -> str:
        return str(self.value)
