from enum import StrEnum


class RevealOffsiteDestinationKeyResponse200Algorithm(StrEnum):
    AES_256_CTR = "aes-256-ctr"

    def __str__(self) -> str:
        return str(self.value)
