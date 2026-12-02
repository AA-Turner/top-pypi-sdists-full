from enum import StrEnum


class SiteServicePanelSuspension(StrEnum):
    NONPAYMENT = "nonpayment"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
