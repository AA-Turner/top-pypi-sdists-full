from enum import StrEnum


class ComputeProviderSpecSource(StrEnum):
    CATALOGUE = "catalogue"
    VENDOR = "vendor"

    def __str__(self) -> str:
        return str(self.value)
