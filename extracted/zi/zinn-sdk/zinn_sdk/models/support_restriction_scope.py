from enum import StrEnum


class SupportRestrictionScope(StrEnum):
    ALL = "all"
    NEW_TICKETS = "new_tickets"

    def __str__(self) -> str:
        return str(self.value)
