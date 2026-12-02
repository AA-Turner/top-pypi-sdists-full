from enum import StrEnum


class GetAdsImportedAccountResponse200DataState(StrEnum):
    FAILED = "failed"
    NOTREAD = "notRead"
    OK = "ok"

    def __str__(self) -> str:
        return str(self.value)
