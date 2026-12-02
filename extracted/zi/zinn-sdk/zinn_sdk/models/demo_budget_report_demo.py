from enum import StrEnum


class DemoBudgetReportDemo(StrEnum):
    CHAT = "chat"
    PBS = "pbs"
    SEO = "seo"
    TRANZLY = "tranzly"

    def __str__(self) -> str:
        return str(self.value)
