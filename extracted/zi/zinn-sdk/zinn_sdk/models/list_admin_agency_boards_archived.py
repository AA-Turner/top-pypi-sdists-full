from enum import StrEnum


class ListAdminAgencyBoardsArchived(StrEnum):
    ALL = "all"
    ONLY = "only"

    def __str__(self) -> str:
        return str(self.value)
