from enum import StrEnum


class AdsNextCountryReadingType1CountriesItemRisksItem(StrEnum):
    ADSNOTINLOCALLANGUAGE = "adsNotInLocalLanguage"
    CPCABOVEACCOUNT = "cpcAboveAccount"
    NOSEARCHVOLUME = "noSearchVolume"
    NOVATRATEONFILE = "noVatRateOnFile"
    SIGNUPSONLY = "signupsOnly"
    THINEVIDENCE = "thinEvidence"

    def __str__(self) -> str:
        return str(self.value)
