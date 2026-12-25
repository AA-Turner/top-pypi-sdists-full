from enum import Enum


class FlowModuleValue2Type9Type(str, Enum):
    AIAGENT = "aiagent"

    def __str__(self) -> str:
        return str(self.value)
