from enum import StrEnum


class SiteProvisioningRetryRefusal(StrEnum):
    IN_FLIGHT = "in_flight"

    def __str__(self) -> str:
        return str(self.value)
