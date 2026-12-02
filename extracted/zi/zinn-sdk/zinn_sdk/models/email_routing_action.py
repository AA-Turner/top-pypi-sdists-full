from enum import StrEnum


class EmailRoutingAction(StrEnum):
    DROP = "drop"
    FORWARD = "forward"

    def __str__(self) -> str:
        return str(self.value)
