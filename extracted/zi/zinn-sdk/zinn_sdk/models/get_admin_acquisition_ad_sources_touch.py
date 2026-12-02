from enum import StrEnum


class GetAdminAcquisitionAdSourcesTouch(StrEnum):
    FIRST = "first"
    LAST = "last"

    def __str__(self) -> str:
        return str(self.value)
