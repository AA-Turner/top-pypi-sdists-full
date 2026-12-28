from enum import StrEnum


class SocialApprovalPostVariantsItemVisibilityReason(StrEnum):
    APP_IN_REVIEW = "app_in_review"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
