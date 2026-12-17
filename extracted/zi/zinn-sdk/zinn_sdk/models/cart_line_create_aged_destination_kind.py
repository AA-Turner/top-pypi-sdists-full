from enum import StrEnum


class CartLineCreateAgedDestinationKind(StrEnum):
    CODE = "code"
    MANAGED = "managed"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
