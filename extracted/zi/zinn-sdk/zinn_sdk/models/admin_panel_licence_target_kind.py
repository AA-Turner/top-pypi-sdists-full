from enum import StrEnum


class AdminPanelLicenceTargetKind(StrEnum):
    CUSTOMER = "customer"
    OURS = "ours"

    def __str__(self) -> str:
        return str(self.value)
