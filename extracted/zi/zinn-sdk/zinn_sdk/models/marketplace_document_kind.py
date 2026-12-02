from enum import StrEnum


class MarketplaceDocumentKind(StrEnum):
    CERTIFICATE_OF_INCORPORATION = "certificate_of_incorporation"
    PAYOUT_DESTINATION_PROOF = "payout_destination_proof"
    PHOTO_ID = "photo_id"
    PROOF_OF_ADDRESS = "proof_of_address"
    PROOF_OF_REGISTERED_ADDRESS = "proof_of_registered_address"

    def __str__(self) -> str:
        return str(self.value)
