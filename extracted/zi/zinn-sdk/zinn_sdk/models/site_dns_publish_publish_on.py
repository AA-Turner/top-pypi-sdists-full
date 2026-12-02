from enum import StrEnum


class SiteDnsPublishPublishOn(StrEnum):
    OWN = "own"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
