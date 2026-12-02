from enum import StrEnum


class DomainTakeoverPlanRefusal(StrEnum):
    ALREADYTAKEN = "alreadyTaken"
    CUSTOMERACCOUNT = "customerAccount"
    DOMAININUSE = "domainInUse"
    NOTCLAIMED = "notClaimed"
    PLATFORMDOMAIN = "platformDomain"
    PROTECTEDORG = "protectedOrg"
    SITEATTACHED = "siteAttached"
    TERMNOTENDED = "termNotEnded"
    UNSUPPORTEDREGISTRAR = "unsupportedRegistrar"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
