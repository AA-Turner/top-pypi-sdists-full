from enum import StrEnum


class SiteOwnDomainProgressStepsItemState(StrEnum):
    CURRENT = "current"
    DONE = "done"
    TODO = "todo"

    def __str__(self) -> str:
        return str(self.value)
