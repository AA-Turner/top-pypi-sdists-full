from enum import StrEnum


class AiProviderFundingCredentialState(StrEnum):
    BROKEN = "broken"
    UNTESTED = "untested"
    VALUE_0 = ""
    WORKING = "working"

    def __str__(self) -> str:
        return str(self.value)
