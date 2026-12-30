from enum import StrEnum


class ContainerShowcaseBlocked(StrEnum):
    PREVIEW = "preview"
    TRIAL = "trial"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
