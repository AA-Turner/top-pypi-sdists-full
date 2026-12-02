from enum import StrEnum


class SupportSenderBlockCreateKind(StrEnum):
    DOMAIN = "domain"
    EMAIL = "email"
    IP = "ip"

    def __str__(self) -> str:
        return str(self.value)
