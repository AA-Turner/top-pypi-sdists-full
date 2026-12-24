from enum import StrEnum


class ConnectedServerWholeMoveAccountsItemState(StrEnum):
    DONE = "done"
    HELD = "held"
    MOVING = "moving"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
