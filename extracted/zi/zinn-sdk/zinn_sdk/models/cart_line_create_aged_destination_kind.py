from enum import StrEnum


class CartLineCreateAgedDestinationKind(StrEnum):
    REGISTRAR = "registrar"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
