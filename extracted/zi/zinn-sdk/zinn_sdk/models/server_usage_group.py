from enum import StrEnum


class ServerUsageGroup(StrEnum):
    CI = "ci"
    CLUSTER = "cluster"
    CUSTOMER_COMPUTE = "customer_compute"
    HOSTING = "hosting"
    LAUNCH = "launch"
    MAGENTO = "magento"
    MAIL = "mail"
    NETWORK = "network"
    OTHER = "other"
    V1 = "v1"

    def __str__(self) -> str:
        return str(self.value)
