from enum import StrEnum


class ListingSyncWriteResultBuy(StrEnum):
    LINK_OUT = "link_out"

    def __str__(self) -> str:
        return str(self.value)
