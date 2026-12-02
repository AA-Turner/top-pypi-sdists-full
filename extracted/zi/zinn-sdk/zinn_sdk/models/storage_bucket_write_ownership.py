from enum import StrEnum


class StorageBucketWriteOwnership(StrEnum):
    CUSTOMER = "customer"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
