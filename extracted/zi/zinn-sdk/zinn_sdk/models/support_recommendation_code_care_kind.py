from enum import StrEnum


class SupportRecommendationCodeCareKind(StrEnum):
    BUG_FIX = "bug_fix"
    ERROR = "error"
    PLUGIN = "plugin"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
