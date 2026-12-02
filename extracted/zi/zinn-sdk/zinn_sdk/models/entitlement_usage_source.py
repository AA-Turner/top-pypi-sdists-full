from enum import StrEnum


class EntitlementUsageSource(StrEnum):
    NONE = "none"
    STAFF = "staff"
    SUBSCRIPTION = "subscription"

    def __str__(self) -> str:
        return str(self.value)
