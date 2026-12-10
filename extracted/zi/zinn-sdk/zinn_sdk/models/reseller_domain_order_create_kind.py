from enum import StrEnum


class ResellerDomainOrderCreateKind(StrEnum):
    REGISTER = "register"
    RENEW = "renew"
    TRANSFER = "transfer"

    def __str__(self) -> str:
        return str(self.value)
