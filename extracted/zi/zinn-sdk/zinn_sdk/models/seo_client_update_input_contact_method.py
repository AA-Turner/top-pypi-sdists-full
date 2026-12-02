from enum import StrEnum


class SeoClientUpdateInputContactMethod(StrEnum):
    EMAIL = "email"
    TELEGRAM = "telegram"

    def __str__(self) -> str:
        return str(self.value)
