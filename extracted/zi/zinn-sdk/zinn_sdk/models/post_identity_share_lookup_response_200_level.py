from enum import StrEnum


class PostIdentityShareLookupResponse200Level(StrEnum):
    DOCUMENT_SELFIE = "document_selfie"

    def __str__(self) -> str:
        return str(self.value)
