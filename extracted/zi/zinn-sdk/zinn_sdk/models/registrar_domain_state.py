from enum import StrEnum


class RegistrarDomainState(StrEnum):
    EXPIRED = "expired"
    EXPIRING = "expiring"
    GONE = "gone"
    NS_DRIFT = "ns_drift"
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
