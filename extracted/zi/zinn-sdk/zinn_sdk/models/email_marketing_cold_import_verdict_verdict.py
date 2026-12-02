from enum import StrEnum


class EmailMarketingColdImportVerdictVerdict(StrEnum):
    COUNTRYREFUSED = "countryRefused"
    DUPLICATE = "duplicate"
    INVALID = "invalid"
    NOTBUSINESSADDRESS = "notBusinessAddress"
    OVERALLOWANCE = "overAllowance"
    SUPPRESSED = "suppressed"

    def __str__(self) -> str:
        return str(self.value)
