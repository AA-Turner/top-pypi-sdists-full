from enum import StrEnum


class AdsAcquisitionQualityBasisItem(StrEnum):
    CHARGEBACK = "chargeback"
    EARLY_CANCEL = "early_cancel"
    REFUND = "refund"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
