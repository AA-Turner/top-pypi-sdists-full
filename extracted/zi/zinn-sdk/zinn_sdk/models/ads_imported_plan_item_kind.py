from enum import StrEnum


class AdsImportedPlanItemKind(StrEnum):
    BIDFORCONVERSIONS = "bidForConversions"
    COUNTRYEXCLUDE = "countryExclude"
    KEYWORDPAUSE = "keywordPause"
    NOCONVERSIONACTION = "noConversionAction"
    SEARCHNEGATIVE = "searchNegative"
    SHAREDBUDGET = "sharedBudget"

    def __str__(self) -> str:
        return str(self.value)
