from enum import StrEnum


class OrderAddonGroup(StrEnum):
    AI = "ai"
    BACKUPS_SECURITY = "backups_security"
    CAPACITY = "capacity"
    MARKETING = "marketing"
    OTHER = "other"
    PERFORMANCE = "performance"
    SEO = "seo"
    SUPPORT = "support"
    YOUR_SITE = "your_site"

    def __str__(self) -> str:
        return str(self.value)
