from enum import StrEnum


class EmailMarketingColdImportCreateSource(StrEnum):
    GMAIL_ADDON = "gmail_addon"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
