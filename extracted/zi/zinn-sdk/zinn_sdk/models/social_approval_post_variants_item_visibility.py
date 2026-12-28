from enum import StrEnum


class SocialApprovalPostVariantsItemVisibility(StrEnum):
    PRIVATE = "private"
    PUBLIC = "public"
    UNLISTED = "unlisted"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
