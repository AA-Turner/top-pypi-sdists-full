from enum import StrEnum


class CreateEmailMarketingWhatsappTemplateBodyCategory(StrEnum):
    MARKETING = "MARKETING"
    UTILITY = "UTILITY"

    def __str__(self) -> str:
        return str(self.value)
