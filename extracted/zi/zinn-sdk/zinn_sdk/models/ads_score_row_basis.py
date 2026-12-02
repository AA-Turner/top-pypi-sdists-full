from enum import StrEnum


class AdsScoreRowBasis(StrEnum):
    FIRST_PARTY = "first_party"
    GOOGLE = "google"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
