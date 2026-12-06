from enum import StrEnum


class SiteRenameRetryingReason(StrEnum):
    OUR_SIDE = "our_side"

    def __str__(self) -> str:
        return str(self.value)
