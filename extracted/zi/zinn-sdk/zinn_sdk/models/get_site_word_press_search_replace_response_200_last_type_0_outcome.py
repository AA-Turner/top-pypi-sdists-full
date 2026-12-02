from enum import StrEnum


class GetSiteWordPressSearchReplaceResponse200LastType0Outcome(StrEnum):
    FAILED = "failed"
    REPLACED = "replaced"

    def __str__(self) -> str:
        return str(self.value)
