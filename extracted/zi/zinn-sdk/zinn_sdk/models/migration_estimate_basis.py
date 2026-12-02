from enum import StrEnum


class MigrationEstimateBasis(StrEnum):
    ESTATE = "estate"
    SIZE = "size"

    def __str__(self) -> str:
        return str(self.value)
