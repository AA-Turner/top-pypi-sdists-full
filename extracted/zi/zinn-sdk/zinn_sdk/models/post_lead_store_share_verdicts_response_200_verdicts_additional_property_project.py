from enum import StrEnum


class PostLeadStoreShareVerdictsResponse200VerdictsAdditionalPropertyProject(StrEnum):
    LAUNCH = "launch"
    V1 = "v1"
    V2 = "v2"
    ZH = "zh"

    def __str__(self) -> str:
        return str(self.value)
