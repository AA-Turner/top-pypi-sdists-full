from enum import StrEnum


class MapSiteWordPressNetworkSiteDomainResponse202DnsStatus(StrEnum):
    CUSTOMER = "customer"
    EXISTS = "exists"
    WRITTEN = "written"

    def __str__(self) -> str:
        return str(self.value)
