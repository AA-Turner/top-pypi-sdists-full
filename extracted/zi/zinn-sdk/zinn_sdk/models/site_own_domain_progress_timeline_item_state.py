from enum import StrEnum


class SiteOwnDomainProgressTimelineItemState(StrEnum):
    CURRENT = "current"
    DONE = "done"
    TODO = "todo"

    def __str__(self) -> str:
        return str(self.value)
