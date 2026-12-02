from enum import StrEnum


class ComputeEligibilityBlockersItem(StrEnum):
    CARD_REQUIRED = "card_required"
    EMAIL_UNVERIFIED = "email_unverified"
    ID_CHECK_PENDING = "id_check_pending"
    ID_CHECK_REJECTED = "id_check_rejected"
    ID_CHECK_REQUIRED = "id_check_required"
    NO_OWNER = "no_owner"

    def __str__(self) -> str:
        return str(self.value)
