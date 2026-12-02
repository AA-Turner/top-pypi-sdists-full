from enum import StrEnum


class AdsNextCountryReadingType1State(StrEnum):
    JUDGED = "judged"
    NOFIRSTPARTY = "noFirstParty"
    NOTHINGNEW = "nothingNew"

    def __str__(self) -> str:
        return str(self.value)
