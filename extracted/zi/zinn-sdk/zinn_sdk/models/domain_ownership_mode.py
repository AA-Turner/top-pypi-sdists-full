from enum import StrEnum


class DomainOwnershipMode(StrEnum):
    CONNECTED = "connected"
    REGISTERED = "registered"
    TRANSFERRING_IN = "transferring_in"

    def __str__(self) -> str:
        return str(self.value)
