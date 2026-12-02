from enum import StrEnum


class TicketTriageSuggestedCategory(StrEnum):
    ACCOUNT = "account"
    BILLING = "billing"
    DNS_DOMAINS = "dns_domains"
    EMAIL = "email"
    HOW_TO = "how_to"
    OTHER = "other"
    PERFORMANCE = "performance"
    SECURITY = "security"
    SITE_DOWN = "site_down"
    VALUE_0 = ""
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
