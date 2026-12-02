from enum import StrEnum


class ClientReportNarrativeNoteType3Type1(StrEnum):
    FAILED = "failed"
    NOCREDIT = "noCredit"
    NOSITE = "noSite"
    NOTALLOWED = "notAllowed"
    WRITTEN = "written"

    def __str__(self) -> str:
        return str(self.value)
