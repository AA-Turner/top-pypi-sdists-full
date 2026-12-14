from enum import StrEnum


class PostLeadStoreShareLookupProject(StrEnum):
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)
