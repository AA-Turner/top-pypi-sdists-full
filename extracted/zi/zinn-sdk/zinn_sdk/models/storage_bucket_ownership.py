from enum import StrEnum


class StorageBucketOwnership(StrEnum):
    CUSTOMER = "customer"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
