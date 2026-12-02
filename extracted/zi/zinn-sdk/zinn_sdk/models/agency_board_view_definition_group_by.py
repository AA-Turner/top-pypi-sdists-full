from enum import StrEnum


class AgencyBoardViewDefinitionGroupBy(StrEnum):
    ASSIGNEE = "assignee"
    LABEL = "label"
    NONE = "none"
    VISIBILITY = "visibility"

    def __str__(self) -> str:
        return str(self.value)
