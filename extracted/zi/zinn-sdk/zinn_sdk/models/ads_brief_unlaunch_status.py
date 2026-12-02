from enum import StrEnum


class AdsBriefUnlaunchStatus(StrEnum):
    DONE = "done"
    PAUSING = "pausing"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
