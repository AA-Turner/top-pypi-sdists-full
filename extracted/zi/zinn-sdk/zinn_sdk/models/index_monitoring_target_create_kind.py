from enum import StrEnum


class IndexMonitoringTargetCreateKind(StrEnum):
    EXTERNAL_SITE = "external_site"
    SECTION = "section"

    def __str__(self) -> str:
        return str(self.value)
