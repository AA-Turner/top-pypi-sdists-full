from enum import StrEnum


class EmailMarketingGalleryTemplateCategory(StrEnum):
    ANNOUNCEMENT = "announcement"
    EVENT = "event"
    NEWSLETTER = "newsletter"
    PROMOTION = "promotion"
    WELCOME = "welcome"

    def __str__(self) -> str:
        return str(self.value)
