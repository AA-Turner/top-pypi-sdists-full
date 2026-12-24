from enum import StrEnum


class EmailMarketingColdMailDomainCreateSource(StrEnum):
    BOUGHT = "bought"
    EXTERNAL = "external"
    ZINN_REGISTERED = "zinn_registered"

    def __str__(self) -> str:
        return str(self.value)
