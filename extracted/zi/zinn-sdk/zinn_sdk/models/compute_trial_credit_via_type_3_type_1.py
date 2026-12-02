from enum import StrEnum


class ComputeTrialCreditViaType3Type1(StrEnum):
    CARD = "card"
    CRYPTO = "crypto"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
