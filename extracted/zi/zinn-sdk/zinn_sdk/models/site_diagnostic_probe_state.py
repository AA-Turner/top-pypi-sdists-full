from enum import StrEnum


class SiteDiagnosticProbeState(StrEnum):
    OK = "ok"
    PROBLEM = "problem"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
