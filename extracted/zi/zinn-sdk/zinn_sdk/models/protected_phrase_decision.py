from enum import StrEnum


class ProtectedPhraseDecision(StrEnum):
    MARK_PLUS_PROSE = "mark_plus_prose"
    PROSE = "prose"
    VERBATIM = "verbatim"

    def __str__(self) -> str:
        return str(self.value)
