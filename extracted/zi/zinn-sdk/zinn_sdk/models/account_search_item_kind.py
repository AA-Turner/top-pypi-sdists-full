from enum import StrEnum


class AccountSearchItemKind(StrEnum):
    DOMAIN = "domain"
    INVOICE = "invoice"
    SERVER = "server"
    SITE = "site"
    TICKET = "ticket"

    def __str__(self) -> str:
        return str(self.value)
