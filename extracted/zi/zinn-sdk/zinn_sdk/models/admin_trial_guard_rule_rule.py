from enum import StrEnum


class AdminTrialGuardRuleRule(StrEnum):
    COMPANY = "company"
    DEVICE = "device"
    DOMAIN = "domain"
    EMAIL = "email"
    EMAIL_STEM = "email_stem"
    IP = "ip"
    IP_REPEAT = "ip_repeat"
    NAME = "name"
    ORG_HAD_TRIAL = "org_had_trial"
    ORG_PAID = "org_paid"

    def __str__(self) -> str:
        return str(self.value)
