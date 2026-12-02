from enum import StrEnum


class MailRecipientCaseRule(StrEnum):
    MANUAL = "manual"
    MANY_SITES = "many_sites"
    NO_MX = "no_mx"
    SITE_FLOOD = "site_flood"

    def __str__(self) -> str:
        return str(self.value)
