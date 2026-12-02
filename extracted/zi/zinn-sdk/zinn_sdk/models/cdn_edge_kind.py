from enum import StrEnum


class CdnEdgeKind(StrEnum):
    INCLUDED = "included"
    NONE = "none"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
