from enum import StrEnum


class AgencyBoardVisibility(StrEnum):
    CLIENT = "client"
    INTERNAL = "internal"

    def __str__(self) -> str:
        return str(self.value)
