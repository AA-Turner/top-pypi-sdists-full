from enum import StrEnum


class AdminAbuseMatchKindsItem(StrEnum):
    CARD = "card"
    DEVICE = "device"
    DOMAIN = "domain"
    EMAIL = "email"
    IP = "ip"
    PAYMENT = "payment"

    def __str__(self) -> str:
        return str(self.value)
