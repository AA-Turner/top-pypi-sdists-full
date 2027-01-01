from enum import StrEnum


class UseDpopNonceError(StrEnum):
    USE_DPOP_NONCE = "use_dpop_nonce"

    def __str__(self) -> str:
        return str(self.value)
