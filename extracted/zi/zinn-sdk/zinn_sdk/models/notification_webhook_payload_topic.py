from enum import StrEnum


class NotificationWebhookPayloadTopic(StrEnum):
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
    VALUE_12 = ""
    VISIBILITY = "visibility"

    def __str__(self) -> str:
        return str(self.value)
