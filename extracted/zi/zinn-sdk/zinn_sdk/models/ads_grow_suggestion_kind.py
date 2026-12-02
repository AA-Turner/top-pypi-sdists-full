from enum import StrEnum


class AdsGrowSuggestionKind(StrEnum):
    COMPETITOR = "competitor"
    COUNTRY = "country"
    EXPERIMENT = "experiment"
    SCALE_TEST = "scale_test"

    def __str__(self) -> str:
        return str(self.value)
