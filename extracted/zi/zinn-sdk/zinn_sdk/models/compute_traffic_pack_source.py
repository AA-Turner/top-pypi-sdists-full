from enum import StrEnum


class ComputeTrafficPackSource(StrEnum):
    AUTO_TOPUP = "auto_topup"
    CUSTOMER = "customer"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
