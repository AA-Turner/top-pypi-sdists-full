from enum import StrEnum


class TicketServerCareMode(StrEnum):
    ZINN_MANAGED = "zinn_managed"
    ZINN_MANAGED_PAUSED = "zinn_managed_paused"

    def __str__(self) -> str:
        return str(self.value)
