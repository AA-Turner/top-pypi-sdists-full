from enum import StrEnum


class LeadsPurchaseCreateOwnKeyVendor(StrEnum):
    ICYPEAS = "icypeas"
    LEADMAGIC = "leadmagic"

    def __str__(self) -> str:
        return str(self.value)
