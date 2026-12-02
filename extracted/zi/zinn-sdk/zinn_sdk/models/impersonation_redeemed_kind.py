from enum import StrEnum


class ImpersonationRedeemedKind(StrEnum):
    DELEGATED_SIGN_IN = "delegated_sign_in"
    SUPPORT = "support"

    def __str__(self) -> str:
        return str(self.value)
