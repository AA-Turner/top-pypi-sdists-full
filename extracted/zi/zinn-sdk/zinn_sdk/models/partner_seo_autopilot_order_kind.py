from enum import StrEnum


class PartnerSeoAutopilotOrderKind(StrEnum):
    ADDON = "addon"
    SITE_AUDIT = "site_audit"

    def __str__(self) -> str:
        return str(self.value)
