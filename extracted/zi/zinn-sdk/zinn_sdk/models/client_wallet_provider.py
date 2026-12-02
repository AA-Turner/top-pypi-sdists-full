from enum import StrEnum


class ClientWalletProvider(StrEnum):
    RESELLER = "reseller"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
