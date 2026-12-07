from enum import StrEnum


class PostIdentityShareLookupResponse200Method(StrEnum):
    STRIPE_IDENTITY = "stripe_identity"

    def __str__(self) -> str:
        return str(self.value)
