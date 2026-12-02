from enum import StrEnum


class TranslationStatus(StrEnum):
    FAILED = "failed"
    MISSING = "missing"
    STALE = "stale"
    TRANSLATING = "translating"
    UP_TO_DATE = "up_to_date"

    def __str__(self) -> str:
        return str(self.value)
