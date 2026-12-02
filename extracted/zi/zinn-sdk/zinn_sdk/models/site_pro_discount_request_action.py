from enum import StrEnum


class SiteProDiscountRequestAction(StrEnum):
    ISSUE = "issue"
    STATUS = "status"

    def __str__(self) -> str:
        return str(self.value)
