from enum import StrEnum


class ExtraScopeType1(StrEnum):
    ACCOUNT = "account"
    DOMAIN = "domain"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
