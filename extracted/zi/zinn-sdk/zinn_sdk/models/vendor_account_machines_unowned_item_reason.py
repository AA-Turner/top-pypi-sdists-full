from enum import StrEnum


class VendorAccountMachinesUnownedItemReason(StrEnum):
    CANCELLED = "cancelled"
    NOT_PAYING = "not_paying"
    NO_RECORD = "no_record"
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
