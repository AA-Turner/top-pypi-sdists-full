from enum import StrEnum


class ListDnsRecordsNotHosted(StrEnum):
    EMPTY = "empty"

    def __str__(self) -> str:
        return str(self.value)
