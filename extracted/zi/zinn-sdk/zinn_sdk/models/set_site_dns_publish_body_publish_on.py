from enum import StrEnum


class SetSiteDnsPublishBodyPublishOn(StrEnum):
    OWN = "own"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
