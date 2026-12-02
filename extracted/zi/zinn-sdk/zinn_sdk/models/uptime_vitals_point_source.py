from enum import StrEnum


class UptimeVitalsPointSource(StrEnum):
    FIELD = "field"
    LAB = "lab"

    def __str__(self) -> str:
        return str(self.value)
