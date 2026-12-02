from enum import StrEnum


class SiteCreateApplicationLicenceSource(StrEnum):
    OWN = "own"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
