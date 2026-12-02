from enum import StrEnum


class IncidentStepStep(StrEnum):
    ACTION = "action"
    DECISION = "decision"
    EVIDENCE = "evidence"
    HANDOVER = "handover"
    PAGE = "page"
    REPORT = "report"
    RESOLVE = "resolve"
    VERIFY = "verify"

    def __str__(self) -> str:
        return str(self.value)
