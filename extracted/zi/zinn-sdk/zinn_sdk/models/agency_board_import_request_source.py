from enum import StrEnum


class AgencyBoardImportRequestSource(StrEnum):
    TRELLO = "trello"

    def __str__(self) -> str:
        return str(self.value)
