from enum import StrEnum


class MigrationDnsPlanAdvisoriesItem(StrEnum):
    CAA_RESTRICTS_CERTIFICATE_ISSUANCE = "caa_restricts_certificate_issuance"

    def __str__(self) -> str:
        return str(self.value)
