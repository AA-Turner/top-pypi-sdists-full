from enum import StrEnum


class ZinnCampaignsRegistrationAdminStatus(StrEnum):
    APPROVED = "approved"
    LAPSED = "lapsed"
    PENDING = "pending"
    REJECTED = "rejected"
    SUBMITTING = "submitting"

    def __str__(self) -> str:
        return str(self.value)
