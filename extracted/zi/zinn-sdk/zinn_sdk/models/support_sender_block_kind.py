from enum import StrEnum


class SupportSenderBlockKind(StrEnum):
    DOMAIN = "domain"
    EMAIL = "email"
    IP = "ip"

    def __str__(self) -> str:
        return str(self.value)
