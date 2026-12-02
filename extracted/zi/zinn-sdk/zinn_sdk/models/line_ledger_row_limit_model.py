from enum import StrEnum


class LineLedgerRowLimitModel(StrEnum):
    PACKAGE = "package"
    PER_SITE = "per_site"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
