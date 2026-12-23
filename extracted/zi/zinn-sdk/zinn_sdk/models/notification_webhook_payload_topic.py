from enum import StrEnum


class NotificationWebhookPayloadTopic(StrEnum):
    AFFILIATE = "affiliate"
    BILLING = "billing"
    CLIENTS = "clients"
    DOMAINS = "domains"
    MAIL = "mail"
    MARKETING = "marketing"
    PRODUCT = "product"
    PROJECTS = "projects"
    SELLING = "selling"
    SITES = "sites"
    SUPPORT = "support"
    UPTIME = "uptime"
    VALUE_13 = ""
    VISIBILITY = "visibility"

    def __str__(self) -> str:
        return str(self.value)
