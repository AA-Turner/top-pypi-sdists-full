from enum import StrEnum


class SeoClientDeliveryInputChannel(StrEnum):
    EMAIL = "email"
    OTHER = "other"
    TELEGRAM = "telegram"

    def __str__(self) -> str:
        return str(self.value)
