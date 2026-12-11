from enum import StrEnum


class ResellerProgramRefusedReason(StrEnum):
    CLIENT_CANNOT_APPLY = "client_cannot_apply"
    NOT_TOP_LEVEL = "not_top_level"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
