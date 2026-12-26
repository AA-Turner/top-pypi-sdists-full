from enum import StrEnum


class TransferCandidateTransferMethod(StrEnum):
    AUTH_CODE = "auth_code"
    OWNER_APPROVAL = "owner_approval"
    REGISTRAR_TAG = "registrar_tag"

    def __str__(self) -> str:
        return str(self.value)
