from enum import StrEnum


class ListAdminTicketsTeamQueue(StrEnum):
    ABUSE = "abuse"
    LEGAL = "legal"

    def __str__(self) -> str:
        return str(self.value)
