from enum import StrEnum


class PartnerSeoAutopilotOrderPreviewKind(StrEnum):
    ADDON = "addon"
    SITE_AUDIT = "site_audit"
    SITE_FIX = "site_fix"

    def __str__(self) -> str:
        return str(self.value)
