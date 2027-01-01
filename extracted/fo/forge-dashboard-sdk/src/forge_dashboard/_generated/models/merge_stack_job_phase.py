from enum import StrEnum

class MergeStackJobPhase(StrEnum):
    MERGING = "merging"
    RETARGETING = "retargeting"

    def __str__(self) -> str:
        return str(self.value)
