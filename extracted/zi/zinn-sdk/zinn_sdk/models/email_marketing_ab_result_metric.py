from enum import StrEnum


class EmailMarketingAbResultMetric(StrEnum):
    CLICKS = "clicks"
    OPENS = "opens"

    def __str__(self) -> str:
        return str(self.value)
