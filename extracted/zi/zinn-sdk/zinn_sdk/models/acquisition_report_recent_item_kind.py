from enum import StrEnum


class AcquisitionReportRecentItemKind(StrEnum):
    PAYMENT = "payment"
    SIGNUP = "signup"

    def __str__(self) -> str:
        return str(self.value)
