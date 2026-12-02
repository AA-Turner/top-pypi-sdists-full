from enum import StrEnum


class ListMarketplaceProjectsScope(StrEnum):
    BOARD = "board"
    MINE = "mine"

    def __str__(self) -> str:
        return str(self.value)
