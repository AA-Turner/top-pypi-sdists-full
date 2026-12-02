from enum import StrEnum


class VendorAccountMachinesVerdict(StrEnum):
    GROWTH = "growth"
    RUNAWAY = "runaway"

    def __str__(self) -> str:
        return str(self.value)
