from enum import StrEnum


class AdminTrialGuardOrgEnvelopeDataHistoryFingerprintKindsItem(StrEnum):
    COMPANY = "company"
    DEVICE = "device"
    DOMAIN = "domain"
    EMAIL = "email"
    EMAIL_STEM = "email_stem"
    IP = "ip"
    NAME = "name"

    def __str__(self) -> str:
        return str(self.value)
