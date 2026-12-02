from enum import StrEnum


class SiteSeoSummarySeoState(StrEnum):
    MEASURED = "measured"
    NEVER_FETCHED = "never_fetched"
    NOT_ENTITLED = "not_entitled"
    NOT_IN_INDEX = "not_in_index"

    def __str__(self) -> str:
        return str(self.value)
