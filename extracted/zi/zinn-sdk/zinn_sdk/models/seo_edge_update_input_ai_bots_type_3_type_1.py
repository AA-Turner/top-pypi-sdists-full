from enum import StrEnum


class SeoEdgeUpdateInputAiBotsType3Type1(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"

    def __str__(self) -> str:
        return str(self.value)
