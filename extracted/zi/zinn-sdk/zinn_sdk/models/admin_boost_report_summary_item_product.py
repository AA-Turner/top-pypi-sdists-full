from enum import StrEnum


class AdminBoostReportSummaryItemProduct(StrEnum):
    ACCOUNT = "account"
    PBN = "pbn"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
