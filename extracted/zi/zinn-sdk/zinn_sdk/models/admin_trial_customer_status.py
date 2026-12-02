from enum import StrEnum


class AdminTrialCustomerStatus(StrEnum):
    ACTIVE = "active"
    CANCELED = "canceled"
    CONVERTED = "converted"
    EXPIRED = "expired"
    SWITCHED = "switched"

    def __str__(self) -> str:
        return str(self.value)
