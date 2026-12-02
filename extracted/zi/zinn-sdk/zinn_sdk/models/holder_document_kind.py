from enum import StrEnum


class HolderDocumentKind(StrEnum):
    COMPANY_REGISTER_EXTRACT = "company_register_extract"
    IDENTITY = "identity"
    PROOF_OF_ADDRESS = "proof_of_address"

    def __str__(self) -> str:
        return str(self.value)
