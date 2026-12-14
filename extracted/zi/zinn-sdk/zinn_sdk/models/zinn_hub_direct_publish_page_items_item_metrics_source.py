from enum import StrEnum


class ZinnHubDirectPublishPageItemsItemMetricsSource(StrEnum):
    DATAFORSEO = "dataforseo"

    def __str__(self) -> str:
        return str(self.value)
