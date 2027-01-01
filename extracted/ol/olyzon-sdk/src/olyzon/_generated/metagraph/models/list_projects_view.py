from enum import StrEnum


class ListProjectsView(StrEnum):
    SHARED = "shared"

    def __str__(self) -> str:
        return str(self.value)
