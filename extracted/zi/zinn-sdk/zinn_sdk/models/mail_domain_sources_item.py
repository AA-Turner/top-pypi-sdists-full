from enum import StrEnum


class MailDomainSourcesItem(StrEnum):
    DOMAIN = "domain"
    MAIL = "mail"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
