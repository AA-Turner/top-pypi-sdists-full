from enum import StrEnum

class ForgeFailureFault(StrEnum):
    DNS = "dns"
    REFUSED = "refused"
    RESET = "reset"
    RESOURCES = "resources"
    TIMEOUT = "timeout"
    TLS = "tls"

    def __str__(self) -> str:
        return str(self.value)
