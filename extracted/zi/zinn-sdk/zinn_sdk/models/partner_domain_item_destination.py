from enum import StrEnum


class PartnerDomainItemDestination(StrEnum):
    CODE = "code"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
