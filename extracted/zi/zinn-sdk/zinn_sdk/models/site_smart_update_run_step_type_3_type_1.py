from enum import StrEnum


class SiteSmartUpdateRunStepType3Type1(StrEnum):
    APPLY = "apply"
    BEFORE = "before"
    CHECK = "check"
    COPY = "copy"
    UPDATE = "update"
    WAIT = "wait"

    def __str__(self) -> str:
        return str(self.value)
