from enum import StrEnum


class RenewalMethodMethodType2Type1(StrEnum):
    CARD = "card"
    CRYPTO = "crypto"
    PAYPAL = "paypal"

    def __str__(self) -> str:
        return str(self.value)
