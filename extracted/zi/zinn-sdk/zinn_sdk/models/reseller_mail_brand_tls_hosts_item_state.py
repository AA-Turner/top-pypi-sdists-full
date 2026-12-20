from enum import StrEnum


class ResellerMailBrandTlsHostsItemState(StrEnum):
    CHECKING = "checking"
    ERROR = "error"
    LIVE = "live"
    REQUESTED = "requested"
    WAITING_DNS = "waiting_dns"

    def __str__(self) -> str:
        return str(self.value)
