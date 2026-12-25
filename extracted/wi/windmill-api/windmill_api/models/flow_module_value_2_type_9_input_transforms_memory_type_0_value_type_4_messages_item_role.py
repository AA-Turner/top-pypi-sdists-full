from enum import Enum


class FlowModuleValue2Type9InputTransformsMemoryType0ValueType4MessagesItemRole(str, Enum):
    ASSISTANT = "assistant"
    SYSTEM = "system"
    USER = "user"

    def __str__(self) -> str:
        return str(self.value)
