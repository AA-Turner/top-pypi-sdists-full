from enum import StrEnum


class AdminCustomerCreatedDataType(StrEnum):
    CUSTOMER = "customer"

    def __str__(self) -> str:
        return str(self.value)
