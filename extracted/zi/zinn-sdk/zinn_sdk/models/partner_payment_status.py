from enum import StrEnum


class PartnerPaymentStatus(StrEnum):
    PAID = "paid"
    PAYABLE = "payable"

    def __str__(self) -> str:
        return str(self.value)
