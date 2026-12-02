from enum import StrEnum


class SiteCleanerPricesItemCode(StrEnum):
    SITE_CLEANER = "site_cleaner"
    SITE_CLEANER_YEARLY = "site_cleaner_yearly"

    def __str__(self) -> str:
        return str(self.value)
