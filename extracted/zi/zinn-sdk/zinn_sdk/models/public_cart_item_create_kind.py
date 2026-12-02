from enum import StrEnum


class PublicCartItemCreateKind(StrEnum):
    DOMAIN_REGISTER = "domain_register"

    def __str__(self) -> str:
        return str(self.value)
