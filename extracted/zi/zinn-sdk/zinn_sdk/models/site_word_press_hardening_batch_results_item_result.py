from enum import StrEnum


class SiteWordPressHardeningBatchResultsItemResult(StrEnum):
    ALREADY = "already"
    APPLIED = "applied"
    FAILED = "failed"

    def __str__(self) -> str:
        return str(self.value)
