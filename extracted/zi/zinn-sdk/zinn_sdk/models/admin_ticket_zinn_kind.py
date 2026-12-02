from enum import StrEnum


class AdminTicketZinnKind(StrEnum):
    HANDED = "handed"
    VALUE_0 = ""
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
