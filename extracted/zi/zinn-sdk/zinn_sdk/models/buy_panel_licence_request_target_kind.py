from enum import StrEnum


class BuyPanelLicenceRequestTargetKind(StrEnum):
    CUSTOMER = "customer"
    OURS = "ours"

    def __str__(self) -> str:
        return str(self.value)
