from enum import StrEnum

class ForgeFailureRequest(StrEnum):
    LISTING = "listing"
    QUERYING = "querying"
    REFRESH = "refresh"

    def __str__(self) -> str:
        return str(self.value)
