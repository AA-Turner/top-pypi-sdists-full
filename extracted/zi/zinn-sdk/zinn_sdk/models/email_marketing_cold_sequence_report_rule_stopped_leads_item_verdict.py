from enum import StrEnum


class EmailMarketingColdSequenceReportRuleStoppedLeadsItemVerdict(StrEnum):
    COUNTRYREFUSED = "countryRefused"
    NOTBUSINESSADDRESS = "notBusinessAddress"

    def __str__(self) -> str:
        return str(self.value)
