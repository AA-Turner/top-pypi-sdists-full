from enum import StrEnum


class CdnTargetKind(StrEnum):
    OWN = "own"
    PASSTHROUGH = "passthrough"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
