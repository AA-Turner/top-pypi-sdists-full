from enum import StrEnum


class PanelLicenceTargetKind(StrEnum):
    CUSTOMER = "customer"
    OURS = "ours"

    def __str__(self) -> str:
        return str(self.value)
