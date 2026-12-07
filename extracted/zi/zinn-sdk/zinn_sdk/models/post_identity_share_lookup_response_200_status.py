from enum import StrEnum


class PostIdentityShareLookupResponse200Status(StrEnum):
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
