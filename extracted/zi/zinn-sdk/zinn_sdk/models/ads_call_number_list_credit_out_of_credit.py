from enum import StrEnum


class AdsCallNumberListCreditOutOfCredit(StrEnum):
    KEEP_FORWARDING = "keep_forwarding"
    STOP_FORWARDING = "stop_forwarding"

    def __str__(self) -> str:
        return str(self.value)
