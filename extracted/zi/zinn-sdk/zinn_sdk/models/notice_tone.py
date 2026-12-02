from enum import StrEnum


class NoticeTone(StrEnum):
    CRITICAL = "critical"
    INFO = "info"
    PROMO = "promo"
    SUCCESS = "success"
    WARNING = "warning"

    def __str__(self) -> str:
        return str(self.value)
