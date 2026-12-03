from enum import StrEnum


class RunProvider(StrEnum):
    DLTHUB = "dlthub"
    LOCAL = "local"
    MODAL = "modal"
    TOWER = "tower"

    def __str__(self) -> str:
        return str(self.value)
