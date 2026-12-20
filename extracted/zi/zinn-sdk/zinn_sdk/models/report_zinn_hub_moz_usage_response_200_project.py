from enum import StrEnum


class ReportZinnHubMozUsageResponse200Project(StrEnum):
    ZINNHUB = "zinnhub"

    def __str__(self) -> str:
        return str(self.value)
