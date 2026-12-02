from enum import StrEnum


class RefundPolicyClass(StrEnum):
    INELIGIBLE = "ineligible"
    MONEY_BACK = "money_back"
    PRO_RATA = "pro_rata"

    def __str__(self) -> str:
        return str(self.value)
