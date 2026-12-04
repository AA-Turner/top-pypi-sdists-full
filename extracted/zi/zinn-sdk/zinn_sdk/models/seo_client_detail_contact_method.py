from enum import StrEnum


class SeoClientDetailContactMethod(StrEnum):
    EMAIL = "email"
    TELEGRAM = "telegram"
    VALUE_2 = ""

    def __str__(self) -> str:
        return str(self.value)
