from enum import StrEnum


class ListStaffGuidesOrdering(StrEnum):
    TITLE = "title"
    VALUE_1 = "-title"

    def __str__(self) -> str:
        return str(self.value)
