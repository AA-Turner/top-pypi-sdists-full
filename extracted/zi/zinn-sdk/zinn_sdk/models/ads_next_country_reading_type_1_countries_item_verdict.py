from enum import StrEnum


class AdsNextCountryReadingType1CountriesItemVerdict(StrEnum):
    EXCLUDED = "excluded"
    FEWSIGNALS = "fewSignals"
    NOCOREKEYWORDS = "noCoreKeywords"
    NOSEARCHVOLUME = "noSearchVolume"
    NOTBUYING = "notBuying"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
