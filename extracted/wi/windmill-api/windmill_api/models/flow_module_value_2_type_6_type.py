from enum import Enum


class FlowModuleValue2Type6Type(str, Enum):
    TRYCATCH = "trycatch"

    def __str__(self) -> str:
        return str(self.value)
