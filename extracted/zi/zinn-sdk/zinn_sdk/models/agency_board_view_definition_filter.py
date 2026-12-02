from enum import StrEnum


class AgencyBoardViewDefinitionFilter(StrEnum):
    ALL = "all"
    CLIENT = "client"
    INTERNAL = "internal"
    OVERDUE = "overdue"
    QUESTIONS = "questions"
    UNASSIGNED = "unassigned"

    def __str__(self) -> str:
        return str(self.value)
