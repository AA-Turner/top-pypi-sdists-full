from enum import StrEnum


class PromotionPreviewItemConditionsItem(StrEnum):
    MIGRATION = "migration"
    MONTHLY = "monthly"
    STORE_SITE = "store_site"

    def __str__(self) -> str:
        return str(self.value)
