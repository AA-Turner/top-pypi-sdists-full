from enum import StrEnum


class AdsMarketLanguageCode(StrEnum):
    LANGUAGENOTONSITE = "languageNotOnSite"
    LANGUAGENOTTARGETABLE = "languageNotTargetable"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
