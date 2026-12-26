from enum import StrEnum


class TransferCandidateTransferTermType2Type1(StrEnum):
    EXTENDS = "extends"
    RESTARTS = "restarts"
    UNCHANGED = "unchanged"

    def __str__(self) -> str:
        return str(self.value)
