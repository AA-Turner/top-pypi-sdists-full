from enum import Enum


class FlowModuleValue2Type8Type(str, Enum):
    IDENTITY = "identity"

    def __str__(self) -> str:
        return str(self.value)
