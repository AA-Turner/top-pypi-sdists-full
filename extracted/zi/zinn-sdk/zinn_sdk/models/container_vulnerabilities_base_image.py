from enum import StrEnum


class ContainerVulnerabilitiesBaseImage(StrEnum):
    CUSTOMER = "customer"
    PLATFORM = "platform"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
