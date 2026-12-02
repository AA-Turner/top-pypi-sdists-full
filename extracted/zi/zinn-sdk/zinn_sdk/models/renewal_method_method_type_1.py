from enum import StrEnum


class RenewalMethodMethodType1(StrEnum):
    CARD = "card"
    CRYPTO = "crypto"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
