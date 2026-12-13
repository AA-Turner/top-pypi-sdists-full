from enum import StrEnum


class TokenValidationReasonType3Type1(StrEnum):
    CREDENTIAL_LACKS_PERMISSIONS = "credential_lacks_permissions"
    CREDENTIAL_REJECTED = "credential_rejected"
    CREDENTIAL_UNCONFIRMED = "credential_unconfirmed"
    MISSING_PERMISSIONS = "missing_permissions"
    NOT_A_TOKEN = "not_a_token"
    TOKEN_INACTIVE = "token_inactive"
    TOKEN_REJECTED = "token_rejected"

    def __str__(self) -> str:
        return str(self.value)
