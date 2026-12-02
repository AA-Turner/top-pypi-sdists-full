from enum import StrEnum


class SiteServingOperationPolicy(StrEnum):
    ABUSE = "abuse"
    MALWARE = "malware"
    NONPAYMENT = "nonpayment"
    RESELLER = "reseller"

    def __str__(self) -> str:
        return str(self.value)
