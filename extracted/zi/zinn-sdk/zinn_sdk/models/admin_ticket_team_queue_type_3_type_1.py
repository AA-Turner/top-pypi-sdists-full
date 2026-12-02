from enum import StrEnum


class AdminTicketTeamQueueType3Type1(StrEnum):
    ABUSE = "abuse"
    LEGAL = "legal"

    def __str__(self) -> str:
        return str(self.value)
