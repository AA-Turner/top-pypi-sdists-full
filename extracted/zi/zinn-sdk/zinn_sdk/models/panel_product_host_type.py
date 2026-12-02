from enum import StrEnum


class PanelProductHostType(StrEnum):
    ANY = "any"
    DEDICATED = "dedicated"
    VPS = "vps"

    def __str__(self) -> str:
        return str(self.value)
