from enum import StrEnum


class ListPanelProductsHostType(StrEnum):
    DEDICATED = "dedicated"
    VPS = "vps"

    def __str__(self) -> str:
        return str(self.value)
