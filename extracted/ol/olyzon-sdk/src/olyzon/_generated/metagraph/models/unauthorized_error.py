from enum import StrEnum


class UnauthorizedError(StrEnum):
    INVALID_DPOP_PROOF = "invalid_dpop_proof"
    INVALID_TOKEN = "invalid_token"

    def __str__(self) -> str:
        return str(self.value)
