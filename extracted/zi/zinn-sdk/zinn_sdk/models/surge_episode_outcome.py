from enum import StrEnum


class SurgeEpisodeOutcome(StrEnum):
    BOOSTED = "boosted"
    OUTGROWN = "outgrown"
    WOULD_HAVE_BENEFITED = "would_have_benefited"

    def __str__(self) -> str:
        return str(self.value)
