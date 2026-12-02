from enum import StrEnum


class StatusComponentGroup(StrEnum):
    PLATFORM = "Platform"
    PRODUCTS = "Products"
    UPSTREAM = "Upstream"

    def __str__(self) -> str:
        return str(self.value)
