from enum import StrEnum


class ListContainerRuntimesResponse200StacksItemStack(StrEnum):
    NODE = "node"
    PHP = "php"
    PYTHON = "python"

    def __str__(self) -> str:
        return str(self.value)
